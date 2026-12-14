from datetime import datetime, timezone
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME, require_admin
from app.config import COOKIE_SECURE, SESSION_TTL_MINUTES
from app.database import get_db
from app.models import AdminUser
from app.schemas import (
    AdminLoginRequest,
    AdminLoginResponse,
    AdminResponse,
    ForgotPasswordRequest,
    MessageResponse,
    ResetPasswordRequest,
    ResetTokenValidationResponse,
)
from app.security import (
    create_password_reset_token,
    create_session,
    deliver_password_reset_token,
    find_admin_by_username,
    get_valid_password_reset_token,
    reset_admin_password,
    verify_password,
)


router = APIRouter(prefix="/api/auth", tags=["authentication"])


def set_session_cookies(response: Response, session_token: str, csrf_token: str) -> None:
    cookie_options = {
        "max_age": SESSION_TTL_MINUTES * 60,
        "secure": COOKIE_SECURE,
        "samesite": "lax",
    }
    response.set_cookie(
        SESSION_COOKIE_NAME,
        session_token,
        httponly=True,
        path="/api",
        **cookie_options,
    )
    # Remove the earlier development cookie path if a browser has it cached.
    response.delete_cookie(
        CSRF_COOKIE_NAME,
        path="/api",
        secure=COOKIE_SECURE,
        samesite="lax",
    )
    response.set_cookie(
        CSRF_COOKIE_NAME,
        csrf_token,
        httponly=False,
        path="/",
        **cookie_options,
    )


@router.post("/login", response_model=AdminLoginResponse)
def login(
    payload: AdminLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AdminLoginResponse:
    admin = find_admin_by_username(db, payload.username)
    if admin is None or not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if not verify_password(payload.password, admin.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    session_token, csrf_token, session = create_session(db, admin)
    set_session_cookies(response, session_token, csrf_token)
    return AdminLoginResponse(
        admin=AdminResponse(id=admin.id, username=admin.username),
        csrf_token=csrf_token,
        expires_at=session.expires_at,
    )


@router.get("/me", response_model=AdminResponse)
def current_admin(admin: AdminUser = Depends(require_admin)) -> AdminResponse:
    return AdminResponse(id=admin.id, username=admin.username)


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    _admin: AdminUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    session = request.state.admin_session
    session.revoked_at = datetime.now(timezone.utc)
    db.add(session)
    db.commit()
    response.delete_cookie(
        SESSION_COOKIE_NAME,
        path="/api",
        secure=COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(
        CSRF_COOKIE_NAME,
        path="/",
        secure=COOKIE_SECURE,
        samesite="lax",
    )
    response.delete_cookie(
        CSRF_COOKIE_NAME,
        path="/api",
        secure=COOKIE_SECURE,
        samesite="lax",
    )
    return MessageResponse(message="Logged out")


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    admin = find_admin_by_username(db, payload.username)
    if admin is not None and admin.is_active:
        number_matches = (
            admin.whatsapp_number is None and payload.whatsapp_number is None
        ) or (
            admin.whatsapp_number is not None
            and payload.whatsapp_number is not None
            and secrets.compare_digest(admin.whatsapp_number, payload.whatsapp_number)
        )
        if number_matches:
            raw_token, reset_record = create_password_reset_token(db, admin)
            deliver_password_reset_token(
                admin.username,
                raw_token,
                reset_record.expires_at,
                whatsapp_number=admin.whatsapp_number,
            )
    return MessageResponse(
        message=(
            "If the admin account and WhatsApp details match, a password reset token "
            "has been generated."
        )
    )


@router.get("/reset-password/validate", response_model=ResetTokenValidationResponse)
def validate_reset_token(
    token: str = Query(min_length=1, max_length=256),
    db: Session = Depends(get_db),
) -> ResetTokenValidationResponse:
    reset_record = get_valid_password_reset_token(db, token)
    if reset_record is None:
        return ResetTokenValidationResponse(valid=False)
    admin = db.get(AdminUser, reset_record.admin_id)
    return ResetTokenValidationResponse(valid=admin is not None and admin.is_active)


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    reset_record = get_valid_password_reset_token(db, payload.token)
    if reset_record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reset token is invalid or has expired",
        )
    try:
        reset_admin_password(db, reset_record, payload.new_password)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reset token is invalid or has expired",
        ) from error
    return MessageResponse(message="Password has been reset. You can now sign in.")
