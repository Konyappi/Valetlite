# backend/routers/auth.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

# waktu & timezone (hindari bentrok nama)
from datetime import datetime, time as dtime, timedelta, timezone as tzmod
import time as pytime
try:
    import zoneinfo  # butuh paket 'tzdata' di Windows
except Exception:
    zoneinfo = None

from ..db import get_session
from ..security import hash_pw, verify_pw, create_token, JWT_EXP_MIN
from ..config import TIMEZONE
from ..models import User
from ..utils.idgen import new_id

router = APIRouter(prefix="/api/auth", tags=["auth"])

# =========================
# Schemas
# =========================
class RegisterBody(BaseModel):
    username: str
    password: str
    full_name: str = "0"
    role: str = "OPERATOR"  # OPERATOR / MANAGER

class LoginBody(BaseModel):
    username: str
    password: str
    remember: bool = False  # kalau True: token berlaku s/d 23:59:59 hari ini (zona lokal)

# util timezone (fallback UTC+8 jika tzdata/zoneinfo tidak ada)
def _get_tz(tz_name: str):
    if zoneinfo:
        try:
            return zoneinfo.ZoneInfo(tz_name)
        except Exception:
            pass
    # Makassar = UTC+8
    return tzmod(timedelta(hours=8))

# =========================
# Register
# =========================
@router.post("/register")
def register(body: RegisterBody, session: Session = Depends(get_session)):
    uname = body.username.strip()
    if not uname or not body.password:
        raise HTTPException(400, detail="missing_username_or_password")

    # Cek duplikat (case-insensitive) tanpa sqlalchemy.func agar simpel & portable
    existing = session.exec(select(User)).all()
    if any(u.username.lower() == uname.lower() for u in existing):
        raise HTTPException(400, detail="username_exists")

    user = User(
        id=new_id(),
        username=uname,
        full_name=body.full_name,
        role=body.role.upper(),
        password_hash=hash_pw(body.password),
        created_at_utc=int(pytime.time()),   # Wajib, kolom NOT NULL di schema kamu
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return {"id": user.id, "username": user.username, "role": user.role}

# =========================
# Login (+ remember me)
# =========================
@router.post("/login")
def login(body: LoginBody, session: Session = Depends(get_session)):
    uname = body.username.strip()
    if not uname or not body.password:
        raise HTTPException(400, detail="missing_username_or_password")

    # Cari user case-insensitive
    users = session.exec(select(User)).all()
    user = next((u for u in users if u.username.lower() == uname.lower()), None)
    if not user or not verify_pw(body.password, user.password_hash):
        raise HTTPException(401, detail="invalid_credentials")

    now_utc = datetime.now(tzmod.utc)
    if body.remember:
        tz = _get_tz(TIMEZONE)
        now_local = now_utc.astimezone(tz)
        eod_local = datetime.combine(now_local.date(), dtime(23, 59, 59), tzinfo=tz)
        minutes = max(5, int((eod_local - now_local).total_seconds() // 60))
        exp_utc = eod_local.astimezone(tzmod.utc)
    else:
        minutes = JWT_EXP_MIN
        exp_utc = now_utc + timedelta(minutes=minutes)

    token = create_token(str(user.id), user.username, user.role, minutes=minutes)
    exp_ms = int(exp_utc.timestamp() * 1000)

    return {"access_token": token, "token_type": "bearer", "exp_ms": exp_ms}
