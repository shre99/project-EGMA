from email.message import EmailMessage
import hashlib
import logging
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from pwdlib import PasswordHash
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import (
    FRONTEND_LOGIN_URL,
    PASSWORD_RESET_TTL_MINUTES,
    SESSION_TTL_MINUTES,
    SMTP_FROM,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_USE_TLS,
    SMTP_USER,
)
from app.models import AdminSession, AdminUser, PasswordResetToken
from app.whatsapp import send_whatsapp_reset_message


password_hasher = PasswordHash.recommended()
auth_logger = logging.getLogger("uvicorn.error")


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db: Session, admin: AdminUser) -> tuple[str, str, AdminSession]:
    raw_token = secrets.token_urlsafe(48)
    csrf_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=SESSION_TTL_MINUTES)

    session = AdminSession(
        admin_id=admin.id,
        token_hash=hash_token(raw_token),
        csrf_token_hash=hash_token(csrf_token),
        expires_at=expires_at,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return raw_token, csrf_token, session


def find_admin_by_username(db: Session, username: str) -> AdminUser | None:
    normalized = username.strip().lower()
    return db.scalar(select(AdminUser).where(AdminUser.username == normalized))


def create_password_reset_token(db: Session, admin: AdminUser) -> tuple[str, PasswordResetToken]:
    now = datetime.now(timezone.utc)
    db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.admin_id == admin.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )

    raw_token = secrets.token_urlsafe(32)
    expires_at = now + timedelta(minutes=PASSWORD_RESET_TTL_MINUTES)
    reset_record = PasswordResetToken(
        admin_id=admin.id,
        token_hash=hash_token(raw_token),
        expires_at=expires_at,
    )
    db.add(reset_record)
    db.commit()
    db.refresh(reset_record)
    return raw_token, reset_record


def get_valid_password_reset_token(
    db: Session,
    raw_token: str,
) -> PasswordResetToken | None:
    normalized_token = raw_token.strip()
    if not normalized_token:
        return None
    now = datetime.now(timezone.utc)
    return db.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == hash_token(normalized_token),
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
    )


def reset_admin_password(
    db: Session,
    reset_record: PasswordResetToken,
    new_password: str,
) -> None:
    now = datetime.now(timezone.utc)
    admin = db.get(AdminUser, reset_record.admin_id)
    if admin is None or not admin.is_active:
        raise ValueError("Admin account is unavailable")

    admin.password_hash = hash_password(new_password)
    reset_record.used_at = now
    db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.admin_id == admin.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    db.execute(
        update(AdminSession)
        .where(
            AdminSession.admin_id == admin.id,
            AdminSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    db.add(admin)
    db.commit()


def build_reset_url(raw_token: str) -> str:
    separator = "&" if "?" in FRONTEND_LOGIN_URL else "?"
    return f"{FRONTEND_LOGIN_URL}{separator}{urlencode({'reset_token': raw_token})}"


def deliver_password_reset_token(
    username: str,
    raw_token: str,
    expires_at: datetime,
    *,
    whatsapp_number: str | None = None,
) -> None:
    reset_url = build_reset_url(raw_token)
    if whatsapp_number and send_whatsapp_reset_message(
        recipient_e164=whatsapp_number,
        username=username,
        reset_url=reset_url,
        raw_token=raw_token,
        ttl_minutes=PASSWORD_RESET_TTL_MINUTES,
    ):
        return

    if SMTP_HOST and SMTP_FROM:
        message = EmailMessage()
        message["Subject"] = "EGMA Admin Password Reset"
        message["From"] = SMTP_FROM
        message["To"] = SMTP_FROM
        message.set_content(
            f"Password reset requested for EGMA admin '{username}'.\n\n"
            f"Reset link (expires {expires_at.isoformat()}):\n{reset_url}\n\n"
            f"Token: {raw_token}\n"
        )
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as client:
            if SMTP_USE_TLS:
                client.starttls()
            if SMTP_USER and SMTP_PASSWORD:
                client.login(SMTP_USER, SMTP_PASSWORD)
            client.send_message(message)
        auth_logger.info(
            "EGMA password reset dispatched via SMTP for admin '%s' (expires %s)",
            username,
            expires_at.isoformat(),
        )
        return

    auth_logger.info(
        "[EGMA Password Reset] username=%s whatsapp=%s token=%s reset_url=%s expires_at=%s",
        username,
        whatsapp_number or "none",
        raw_token,
        reset_url,
        expires_at.isoformat(),
    )
