"""Core logic of Module 2: photo comparison, fraud flags, tamper-evident hash chain."""
import datetime as dt
import hashlib
import io
import json
import os
import uuid

import imagehash
import numpy as np
from fastapi import HTTPException, UploadFile
from PIL import Image
from sqlalchemy.orm import Session

from . import config
from .models import Batch, Handoff, User


# ---------- photos ----------
async def save_photo(file: UploadFile):
    """Validate + store the photo. Returns (path, perceptual-hash, sha256-of-file)."""
    raw = await file.read()
    try:
        img = Image.open(io.BytesIO(raw))
        img = img.convert("RGB")
        img.thumbnail((1600, 1600))
    except Exception:
        raise HTTPException(400, "Uploaded file is not a valid image")
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    path = os.path.join(config.UPLOAD_DIR, f"{uuid.uuid4().hex}.jpg")
    img.save(path, "JPEG", quality=85)
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return path, imagehash.phash(img), sha


def color_signature(path: str) -> np.ndarray:
    """Normalised 4x4x4 RGB histogram - robust to angle changes, sensitive to different material."""
    img = Image.open(path).convert("RGB").resize((128, 128))
    arr = np.asarray(img) // 64
    idx = arr[..., 0] * 16 + arr[..., 1] * 4 + arr[..., 2]
    hist = np.bincount(idx.ravel(), minlength=64).astype(float)
    return hist / hist.sum()


def color_similarity(path_a: str, path_b: str) -> float:
    return float(np.minimum(color_signature(path_a), color_signature(path_b)).sum())  # 1 = identical


def photo_mismatch(new_path, new_phash, prev: Handoff, first: Handoff):
    """Compare the new photo with the previous AND the original harvest photo.
    Returns (distance_to_previous, is_mismatch, detail). Flagged only when the photo
    looks different by BOTH shape (pHash) and colour, against BOTH reference photos,
    which keeps false alarms low when the angle/light changes."""
    results = []
    for ref in {prev.id: prev, first.id: first}.values():
        d = new_phash - imagehash.hex_to_hash(ref.photo_phash)
        try:
            sim = color_similarity(new_path, ref.photo_path)
        except Exception:
            sim = 1.0
        results.append((d, sim))
    d_prev = new_phash - imagehash.hex_to_hash(prev.photo_phash)
    bad = all(d > config.PHOTO_HAMMING_LIMIT and s < config.PHOTO_COLOR_MIN_SIM for d, s in results)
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


def add_event(db: Session, batch: Batch, user: User, stage, weight, location, notes, path, ph, sha) -> Handoff:
    prev = batch.events[-1] if batch.events else None
    flags, dist = [], None
    if prev:
        first = batch.events[0]
        dist, mismatch, detail = photo_mismatch(path, ph, prev, first)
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
                photo_path=path, photo_phash=str(ph), photo_sha256=sha, photo_distance=dist,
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
        try:
            with open(e.photo_path, "rb") as f:
                if hashlib.sha256(f.read()).hexdigest() != e.photo_sha256:
                    problems.append(f"Record {e.seq}: photo file was replaced")
        except OSError:
            problems.append(f"Record {e.seq}: photo file is missing")
        prev = e.hash
    return problems


def serialize(h: Handoff) -> dict:
    return dict(seq=h.seq, stage=h.stage, actor=h.actor_name, role=h.actor_role,
                weight_kg=h.weight_kg, location=h.location, notes=h.notes or "",
                timestamp=h.timestamp, photo_distance=h.photo_distance,
                flags=json.loads(h.flags), hash=h.hash)
