"""
OshadhiChain - Module 2: QR-Based Herbal Supply Chain Traceability
Run:  uvicorn app.main:app --reload     (API docs: http://localhost:8000/docs)
"""
import io
import json
import os
import uuid
import logging

import qrcode
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlalchemy.orm import Session

from . import config
from .db import Base, engine, get_db
from .models import Batch, Handoff, User
from .security import current_user, hash_pw, make_token, new_salt
from .traceability import add_event, save_photo, serialize, verify_chain

Base.metadata.create_all(engine)
if config.SECRET == config.DEFAULT_SECRET:
    logging.getLogger("uvicorn.error").warning("JWT_SECRET is not set - using an insecure default. Set it before deploying!")

app = FastAPI(title="OshadhiChain - Module 2: QR Traceability")


# ---------------- auth ----------------
def find_user(db: Session, username: str):
    """Usernames are case-insensitive and ignore stray spaces (phone keyboards add both)."""
    return db.query(User).filter(func.lower(User.username) == username.strip().lower()).first()


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/auth/register")
def register(name: str = Form(...), username: str = Form(...), password: str = Form(...),
             role: str = Form(...), db: Session = Depends(get_db)):
    if role not in config.ROLES:
        raise HTTPException(400, f"Role must be one of {config.ROLES}")
    if len(password) < 6:
        raise HTTPException(400, "Password must be at least 6 characters")
    username = username.strip()
    if not username:
        raise HTTPException(400, "Username is required")
    if find_user(db, username):
        raise HTTPException(409, "Username already taken")
    salt = new_salt()
    u = User(name=name.strip(), username=username, role=role, salt=salt, pw_hash=hash_pw(password, salt))
    db.add(u)
    db.commit()
    return {"id": u.id, "role": u.role}


@app.post("/api/auth/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    u = find_user(db, form.username)
    if not u or hash_pw(form.password, u.salt) != u.pw_hash:
        raise HTTPException(401, "Wrong username or password")
    return {"access_token": make_token(u.id), "token_type": "bearer", "role": u.role, "name": u.name}


@app.get("/api/auth/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "role": user.role}


# ---------------- batches ----------------
@app.post("/api/batches")
async def create_batch(farmer_name: str = Form(...), origin_location: str = Form(...),
                       harvest_date: str = Form(...), weight_kg: float = Form(...),
                       photo: UploadFile = File(...), user: User = Depends(current_user),
                       db: Session = Depends(get_db)):
    if user.role != "collector":
        raise HTTPException(403, "Only collectors can create batches")
    if weight_kg <= 0:
        raise HTTPException(400, "Weight must be positive")
    data, ph, sha = await save_photo(photo)
    b = Batch(id="OSH-" + uuid.uuid4().hex[:8].upper(), farmer_name=farmer_name,
              origin_location=origin_location, harvest_date=harvest_date, created_by=user.id)
    db.add(b)
    db.commit()
    db.refresh(b)
    add_event(db, b, user, "harvested", weight_kg, origin_location, "", data, ph, sha)
    return {"batch_id": b.id, "trace_url": f"{config.FRONTEND_URL}/trace/{b.id}"}


@app.get("/api/batches")
def my_batches(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Batches this user created or handled."""
    ids = {r[0] for r in db.query(Handoff.batch_id).filter_by(actor_id=user.id).all()}
    batches = db.query(Batch).filter(Batch.id.in_(ids)).order_by(Batch.created_at.desc()).all() if ids else []
    out = []
    for b in batches:
        last = b.events[-1]
        out.append({"batch_id": b.id, "farmer": b.farmer_name, "origin": b.origin_location,
                    "stage": last.stage, "weight_kg": last.weight_kg, "handoffs": len(b.events),
                    "flagged": any(json.loads(e.flags) for e in b.events)})
    return out


@app.get("/api/batches/{batch_id}/link")
def link(batch_id: str, db: Session = Depends(get_db)):
    """The exact address stored inside the QR code (for copy / share)."""
    if not db.get(Batch, batch_id):
        raise HTTPException(404, "Batch not found")
    return {"batch_id": batch_id, "trace_url": f"{config.FRONTEND_URL}/trace/{batch_id}"}


@app.get("/api/batches/{batch_id}/qr")
def qr_code(batch_id: str, db: Session = Depends(get_db)):
    if not db.get(Batch, batch_id):
        raise HTTPException(404, "Batch not found")
    img = qrcode.make(f"{config.FRONTEND_URL}/trace/{batch_id}", box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return Response(buf.getvalue(), media_type="image/png")


@app.get("/api/batches/{batch_id}/summary")
def summary(batch_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """What a handler sees right after scanning: current state of the batch."""
    b = db.get(Batch, batch_id)
    if not b:
        raise HTTPException(404, "Batch not found")
    last = b.events[-1]
    return {"batch_id": b.id, "herb": b.herb, "farmer": b.farmer_name, "origin": b.origin_location,
            "last_stage": last.stage, "last_weight_kg": last.weight_kg, "last_holder": last.actor_name,
            "last_role": last.actor_role, "handoffs": len(b.events)}


@app.post("/api/batches/{batch_id}/handoff")
async def handoff(batch_id: str, stage: str = Form(...), weight_kg: float = Form(...),
                  location: str = Form(...), notes: str = Form(""), photo: UploadFile = File(...),
                  user: User = Depends(current_user), db: Session = Depends(get_db)):
    b = db.get(Batch, batch_id)
    if not b:
        raise HTTPException(404, "Batch not found")
    if weight_kg <= 0:
        raise HTTPException(400, "Weight must be positive")
    if b.events[-1].actor_id == user.id and user.role != "collector":
        raise HTTPException(400, "You already hold this batch - hand it to the next person first")
    data, ph, sha = await save_photo(photo)
    h = add_event(db, b, user, stage.strip(), weight_kg, location.strip(), notes.strip(), data, ph, sha)
    flags = json.loads(h.flags)
    return {"status": "FLAGGED" if flags else "OK", **serialize(h)}


# ---------------- public trace (what a consumer sees) ----------------
@app.get("/api/batches/{batch_id}/trace")
def trace(batch_id: str, db: Session = Depends(get_db)):
    b = db.get(Batch, batch_id)
    if not b:
        raise HTTPException(404, "Batch not found")
    problems = verify_chain(b.events)
    flagged = any(json.loads(e.flags) for e in b.events)
    verdict = "TAMPERED" if problems else ("SUSPICIOUS" if flagged else "VERIFIED")
    return {"batch_id": b.id, "herb": b.herb, "farmer": b.farmer_name, "origin": b.origin_location,
            "harvest_date": b.harvest_date, "verdict": verdict, "chain_problems": problems,
            "journey": [serialize(e) for e in b.events]}


@app.get("/api/batches/{batch_id}/photo/{seq}")
def photo(batch_id: str, seq: int, db: Session = Depends(get_db)):
    e = db.query(Handoff).filter_by(batch_id=batch_id, seq=seq).first()
    if not e or not e.photo_data:
        raise HTTPException(404, "Photo not found")
    return Response(e.photo_data, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})


# ---------------- serve the built React app (production) ----------------
DIST = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
if os.path.isdir(DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(DIST, "assets")), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        full = os.path.join(DIST, path)
        if path and os.path.isfile(full):
            return FileResponse(full)
        return FileResponse(os.path.join(DIST, "index.html"))
