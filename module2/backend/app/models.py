import datetime as dt
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, LargeBinary
from sqlalchemy.orm import relationship
from .db import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    username = Column(String, unique=True, nullable=False, index=True)
    role = Column(String, nullable=False)
    pw_hash = Column(String, nullable=False)
    salt = Column(String, nullable=False)


class Batch(Base):
    __tablename__ = "batches"
    id = Column(String, primary_key=True)  # e.g. OSH-3F9A1C2B
    herb = Column(String, default="Ashwagandha")
    farmer_name = Column(String)
    origin_location = Column(String)
    harvest_date = Column(String)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=lambda: dt.datetime.now(dt.timezone.utc))
    events = relationship("Handoff", back_populates="batch", order_by="Handoff.seq")


class Handoff(Base):
    """One block of the batch's hash-chain."""
    __tablename__ = "handoffs"
    id = Column(Integer, primary_key=True)
    batch_id = Column(String, ForeignKey("batches.id"), index=True)
    seq = Column(Integer)
    actor_id = Column(Integer, ForeignKey("users.id"))
    actor_name = Column(String)
    actor_role = Column(String)
    stage = Column(String)
    weight_kg = Column(Float)
    location = Column(String)
    notes = Column(Text, default="")
    photo_data = Column(LargeBinary)  # JPEG bytes stored in the DB (survives restarts on any host)
    photo_phash = Column(String)
    photo_sha256 = Column(String)
    photo_distance = Column(Integer, nullable=True)
    flags = Column(Text, default="[]")  # JSON list of {code, message}
    timestamp = Column(String)
    prev_hash = Column(String)
    hash = Column(String)
    batch = relationship("Batch", back_populates="events")
