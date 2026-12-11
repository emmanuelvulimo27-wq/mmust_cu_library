import time

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..schemas import LoginIn, TokenOut, UserOut
from ..security import create_token, current_user, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

_FAILS: dict[str, list[float]] = {}
_MAX_FAILS = 5
_WINDOW_SECONDS = 600


def _blocked(key: str) -> bool:
    now = time.time()
    recent = [t for t in _FAILS.get(key, []) if now - t < _WINDOW_SECONDS]
    _FAILS[key] = recent
    return len(recent) >= _MAX_FAILS


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, request: Request, db: Session = Depends(get_db)):
    username = data.username.strip().lower()
    key = f"{request.client.host if request.client else 'unknown'}:{username}"
    if _blocked(key):
        raise HTTPException(status_code=429, detail="Too many wrong attempts. Please wait 10 minutes and try again.")

    user = db.scalar(select(User).where(User.username == username))
    if user is None or not verify_password(data.password, user.password_hash) or not user.is_active:
        _FAILS.setdefault(key, []).append(time.time())
        raise HTTPException(status_code=401, detail="Wrong username or password.")

    _FAILS.pop(key, None)
    return TokenOut(access_token=create_token(user), user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
