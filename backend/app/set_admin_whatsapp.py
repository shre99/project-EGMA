import argparse

from sqlalchemy import select

from app.database import SessionLocal
from app.models import AdminUser
from app.security import find_admin_by_username
from app.whatsapp import normalize_whatsapp_number


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Assign or update an admin user's registered WhatsApp number"
    )
    parser.add_argument("--username", required=True, help="Existing admin username")
    parser.add_argument(
        "--whatsapp",
        required=True,
        help="WhatsApp number in E.164 format (e.g. +919876543210)",
    )
    args = parser.parse_args()

    try:
        normalized_whatsapp = normalize_whatsapp_number(args.whatsapp)
    except ValueError as error:
        raise SystemExit(str(error)) from error

    with SessionLocal() as db:
        admin = find_admin_by_username(db, args.username)
        if admin is None:
            raise SystemExit(f"Admin '{args.username.strip().lower()}' was not found")
        existing_owner = db.scalar(
            select(AdminUser).where(
                AdminUser.whatsapp_number == normalized_whatsapp,
                AdminUser.id != admin.id,
            )
        )
        if existing_owner is not None:
            raise SystemExit(
                "Another admin account is already registered with that WhatsApp number"
            )
        admin.whatsapp_number = normalized_whatsapp
        db.add(admin)
        db.commit()

    print(
        f"Updated WhatsApp number for admin '{admin.username}' to {normalized_whatsapp}"
    )


if __name__ == "__main__":
    main()
