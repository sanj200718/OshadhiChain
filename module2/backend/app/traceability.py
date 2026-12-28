"""Core logic of Module 2: photo comparison, fraud flags, tamper-evident hash chain."""
import datetime as dt
import hashlib
import io
import json

import imagehash
import numpy as np
from fastapi import HTTPException, UploadFile
from PIL import Image
from sqlalchemy.orm import Session

from . import config
from .models import Batch, Handoff, User


# ---------- photos ----------
async def save_photo(file: UploadFile):
    """Validate + normalise the photo. Returns (jpeg_bytes, perceptual-hash, sha256)."""
    raw = await file.read()
    if len(raw) > config.MAX_PHOTO_MB * 1024 * 1024:
        raise HTTPException(413, f"Photo is larger than {config.MAX_PHOTO_MB} MB")
    try:
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        img.thumbnail((1600, 1600))
    except Exception:
        raise HTTPException(400, "Uploaded file is not a valid image")
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    data = buf.getvalue()
    return data, imagehash.phash(img), hashlib.sha256(data).hexdigest()


def color_signature(data: bytes) -> np.ndarray:
    """Normalised 4x4x4 RGB histogram - robust to angle changes, sensitive to different material."""
    img = Image.open(io.BytesIO(data)).convert("RGB").resize((128, 128))
    arr = np.asarray(img) // 64
    idx = arr[..., 0] * 16 + arr[..., 1] * 4 + arr[..., 2]
    hist = np.bincount(idx.ravel(), minlength=64).astype(float)
    return hist / hist.sum()


def color_similarity(a: bytes, b: bytes) -> float:
    return float(np.minimum(color_signature(a), color_signature(b)).sum())  # 1 = identical


def looks_different(distance: int, similarity: float, rule=None, limit=None, min_sim=None) -> bool:
    """The single rule deciding 'these two photos are not the same material'.
    Used by the app AND the calibration tool (which passes its own candidate values)."""
    rule = rule or config.PHOTO_RULE
    limit = config.PHOTO_HAMMING_LIMIT if limit is None else limit
    min_sim = config.PHOTO_COLOR_MIN_SIM if min_sim is None else min_sim
    shape_bad, color_bad = distance > limit, similarity < min_sim
    return {"and": shape_bad and color_bad, "or": shape_bad or color_bad,
            "color": color_bad, "shape": shape_bad}[rule]


def photo_mismatch(new_data: bytes, new_phash, prev: Handoff, first: Handoff):
    """Compare the new photo with the previous AND the original harvest photo; flag only if it
    looks different from BOTH. Returns (distance_to_previous, is_mismatch, detail)."""
    results = []
    for ref in {prev.id: prev, first.id: first}.values():
        d = new_phash - imagehash.hex_to_hash(ref.photo_phash)
        try:
            sim = color_similarity(new_data, ref.photo_data)
        except Exception:
            sim = 1.0
        results.append((d, sim))
    d_prev = new_phash - imagehash.hex_to_hash(prev.photo_phash)
    bad = all(looks_different(d, s) for d, s in results)
    best_d = min(d for d, _ in results)
    best_s = max(s for _, s in results)
    return d_prev, bad, f"shape distance {best_d}/64, colour similarity {best_s:.0%}"


# ---------- hash chain ----------
def block_hash(d: dict) -> str:
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def payload(h: Handoff) -> dict:
    """Everything covered by the hash (changing any of it breaks the chain)."""
    return dict(batch_id=h.batch_id, seq=h.seq, actor_id=h.actor_id, actor_role=h.actor_role,
                stage=h.stage, weight_kg=h.weight_kg, location=h.location, notes=h.notes or "",
                photo_phash=h.photo_phash, photo_sha256=h.photo_sha256,
                timestamp=h.timestamp, prev_hash=h.prev_hash)


def flag(code: str, message: str) -> dict:
    return {"code": code, "message": message}


def add_event(db: Session, batch: Batch, user: User, stage, weight, location, notes, data, ph, sha) -> Handoff:
    prev = batch.events[-1] if batch.events else None
    flags, dist = [], None
    if prev:
        first = batch.events[0]
        dist, mismatch, detail = photo_mismatch(data, ph, prev, first)
        if mismatch:
            flags.append(flag("PHOTO_MISMATCH", f"Photo does not match earlier photos of this batch ({detail})"))
        change = (weight - prev.weight_kg) / prev.weight_kg * 100
        if change > config.MAX_WEIGHT_GAIN_PCT:
            flags.append(flag("WEIGHT_GAIN", f"Weight rose {change:.1f}% since last handoff (possible mixing / filler / moisture)"))
        if change < -config.MAX_WEIGHT_LOSS_PCT:
            flags.append(flag("WEIGHT_LOSS", f"Weight fell {abs(change):.1f}% since last handoff (possible loss or removal)"))
        if config.ROLES.index(user.role) < config.ROLES.index(prev.actor_role):
            flags.append(flag("OUT_OF_ORDER", f"{user.role} appears after {prev.actor_role} in the chain"))
    h = Handoff(batch_id=batch.id, seq=len(batch.events), actor_id=user.id, actor_name=user.name,
                actor_role=user.role, stage=stage, weight_kg=weight, location=location, notes=notes,
                photo_data=data, photo_phash=str(ph), photo_sha256=sha, photo_distance=dist,
                flags=json.dumps(flags), timestamp=dt.datetime.now(dt.timezone.utc).isoformat(),
                prev_hash=prev.hash if prev else "GENESIS")
    h.hash = block_hash(payload(h))
    db.add(h)
    db.commit()
    db.refresh(h)
    return h


def verify_chain(events) -> list:
    problems, prev = [], "GENESIS"
    for e in events:
        if e.prev_hash != prev:
            problems.append(f"Record {e.seq}: link to the previous record is broken")
        if block_hash(payload(e)) != e.hash:
            problems.append(f"Record {e.seq}: data was modified after it was saved")
        if not e.photo_data:
            problems.append(f"Record {e.seq}: photo is missing")
        elif hashlib.sha256(e.photo_data).hexdigest() != e.photo_sha256:
            problems.append(f"Record {e.seq}: photo was replaced")
        prev = e.hash
    return problems


def serialize(h: Handoff) -> dict:
    return dict(seq=h.seq, stage=h.stage, actor=h.actor_name, role=h.actor_role,
                weight_kg=h.weight_kg, location=h.location, notes=h.notes or "",
                timestamp=h.timestamp, photo_distance=h.photo_distance,
                flags=json.loads(h.flags), hash=h.hash)
