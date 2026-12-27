import datetime as dt
import hashlib
import os

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from . import config
from .db import get_db
from .models import User

oauth2 = OAuth2PasswordBearer(tokenUrl="api/auth/login")


def new_salt() -> str:
    return os.urandom(16).hex()


def hash_pw(pw: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()


def make_token(uid: int) -> str:
    exp = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=config.TOKEN_HOURS)
    return jwt.encode({"uid": uid, "exp": exp}, config.SECRET, "HS256")


def current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> User:
    try:
        uid = jwt.decode(token, config.SECRET, algorithms=["HS256"])["uid"]
    except Exception:
        raise HTTPException(401, "Invalid or expired token")
    user = db.get(User, uid)
    if not user:
        raise HTTPException(401, "User not found")
    return user
