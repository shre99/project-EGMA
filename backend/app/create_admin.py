from getpass import getpass

from sqlalchemy import select

from app.database import SessionLocal
from app.models import AdminUser
from app.security import hash_password
from app.whatsapp import normalize_whatsapp_number


def main() -> None:
    username = input("Admin username: ").strip().lower()
    if not username or len(username) > 80:
        raise SystemExit("Username must contain 1 to 80 characters")

    raw_whatsapp = input(
        "WhatsApp number in E.164 format (optional, e.g. +919876543210): "
    ).strip()
    whatsapp_number: str | None = None
    if raw_whatsapp:
        try:
            whatsapp_number = normalize_whatsapp_number(raw_whatsapp)
        except ValueError as error:
            raise SystemExit(str(error)) from error

    password = getpass("Admin password (minimum 8 characters): ")
    confirmation = getpass("Confirm password: ")
    if len(password) < 8:
        raise SystemExit("Password must contain at least 8 characters")
    if any(character.isspace() for character in password):
        raise SystemExit("Password cannot contain spaces")
    if password != confirmation:
        raise SystemExit("Passwords do not match")

    with SessionLocal() as db:
        existing = db.scalar(select(AdminUser).where(AdminUser.username == username))
        if existing:
            raise SystemExit("An admin with that username already exists")
        if whatsapp_number:
            existing_whatsapp = db.scalar(
                select(AdminUser).where(AdminUser.whatsapp_number == whatsapp_number)
            )
            if existing_whatsapp:
                raise SystemExit(
                    "An admin with that WhatsApp number already exists"
                )
        db.add(
            AdminUser(
                username=username,
                password_hash=hash_password(password),
                whatsapp_number=whatsapp_number,
            )
        )
        db.commit()

    print(f"Admin '{username}' created")


if __name__ == "__main__":
    main()
