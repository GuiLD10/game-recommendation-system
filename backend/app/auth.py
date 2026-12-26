"""Senha (Argon2) e sessão (JWT em cookie httpOnly, que o JavaScript não lê)."""
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Cookie, Depends, HTTPException, Response
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import User

COOKIE = "session"
ALGORITHM = "HS256"
DURATION = timedelta(days=7)
passwords = PasswordHash.recommended()  # Argon2


def start_session(response: Response, user: User) -> None:
    payload = {"sub": str(user.id), "exp": datetime.now(timezone.utc) + DURATION}
    token = jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)
    response.set_cookie(COOKIE, token, max_age=int(DURATION.total_seconds()),
                        httponly=True, samesite="lax", secure=settings.cookie_secure)


def current_user(session: str | None = Cookie(None, include_in_schema=False),
                 db: Session = Depends(get_db)) -> User:
    try:
        payload = jwt.decode(session or "", settings.secret_key, algorithms=[ALGORITHM])
        user = db.get(User, int(payload["sub"]))
    except jwt.InvalidTokenError:
        user = None
    if user is None:
        raise HTTPException(401, "Faça login para continuar")
    return user
