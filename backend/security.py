# backend/security.py
from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext
import jwt, os
from fastapi import HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session, select
from backend.db import get_session
import backend.models as models
from pydantic import BaseModel

DISABLE_AUTH = os.getenv("DISABLE_AUTH", "0") == "1"  # default: auth aktif

oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-me")
JWT_EXP_MIN = int(os.getenv("JWT_EXP_MIN", "360"))  # 6 jam

def hash_pw(p: str) -> str: return pwd.hash(p)
def verify_pw(p: str, h: str) -> bool: return pwd.verify(p, h)

def create_token(sub: str, username: str, role: str, *, minutes: int | None = None):
    now = datetime.now(timezone.utc)
    exp_minutes = minutes if minutes is not None else JWT_EXP_MIN
    payload = {
        "sub": sub, "username": username, "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=exp_minutes)).timestamp())
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def parse_token(token: str):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="invalid_token")

def current_user(session: Session = Depends(get_session), token: str = Depends(oauth2)):
    if DISABLE_AUTH:
        class SimpleUser(BaseModel):
            id: str; username: str; role: str
        return SimpleUser(id="dev", username="local", role="MANAGER")
    data = parse_token(token)
    user = session.exec(select(models.User).where(models.User.id == data["sub"])).first()
    if not user:
        raise HTTPException(401, "user_not_found")
    return user

def require_role(*roles):
    def dep(user=Depends(current_user)):
        if DISABLE_AUTH:
            return True
        if user.role not in roles:
            raise HTTPException(403, detail="forbidden")
        return True
    return dep
