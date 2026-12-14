import hmac
from datetime import datetime, timezone

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AdminSession, AdminUser
from app.security import hash_token


SESSION_COOKIE_NAME = "egma_session"
CSRF_COOKIE_NAME = "egma_csrf"


def require_admin(
    request: Request,
    db: Session = Depends(get_db),
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
) -> AdminUser:
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    session = db.scalar(
        select(AdminSession).where(
            AdminSession.token_hash == hash_token(raw_token),
            AdminSession.revoked_at.is_(None),
            AdminSession.expires_at > datetime.now(timezone.utc),
        )
    )
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session is invalid or expired",
        )

    admin = db.get(AdminUser, session.admin_id)
    if admin is None or not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin account is inactive",
        )

    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME, "")
        if (
            not x_csrf_token
            or not csrf_cookie
            or not hmac.compare_digest(x_csrf_token, csrf_cookie)
            or not hmac.compare_digest(hash_token(x_csrf_token), session.csrf_token_hash)
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token is missing or invalid",
            )

    request.state.admin_session = session
    return admin
