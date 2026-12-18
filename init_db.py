"""Standalone database initialization and secure admin provisioning script.

Usage:
    python init_db.py
    python init_db.py --create-admin
"""

import argparse
import getpass
import os

from app import create_app
from app.extensions import db
from app.models import User
from app.seed import seed_services


def initialize_database(create_admin: bool = False) -> None:
    """Create database schema, seed services, and optionally provision an admin."""
    app = create_app(os.environ.get("FLASK_CONFIG", "development"))
    with app.app_context():
        db.create_all()
        inserted = seed_services()
        print(f"[DreamSpace] Database tables verified. Seeded {inserted} new service(s).")

        if create_admin:
            email = (
                os.environ.get("ADMIN_EMAIL")
                or input("Administrator email: ").strip()
            ).lower()
            if not email or "@" not in email:
                raise SystemExit("Error: A valid administrator email is required.")

            if User.query.filter_by(email=email).first():
                print(f"[DreamSpace] Administrator '{email}' already exists. Skipping.")
                return

            full_name = (
                os.environ.get("ADMIN_FULL_NAME")
                or input("Administrator full name [DreamSpace Administrator]: ").strip()
                or "DreamSpace Administrator"
            )
            phone = (
                os.environ.get("ADMIN_PHONE")
                or input("Administrator phone [+91 33 4012 8890]: ").strip()
                or "+91 33 4012 8890"
            )
            password = os.environ.get("ADMIN_PASSWORD")
            if not password:
                password = getpass.getpass("Administrator password (min 8 chars): ")
                confirm = getpass.getpass("Confirm administrator password: ")
                if password != confirm:
                    raise SystemExit("Error: Passwords do not match.")

            if len(password) < 8:
                raise SystemExit("Error: Password must be at least 8 characters long.")

            admin_user = User(
                full_name=full_name,
                email=email,
                phone=phone,
                role=User.ROLE_ADMIN,
                is_active=True,
            )
            admin_user.set_password(password)
            db.session.add(admin_user)
            db.session.commit()
            print(f"[DreamSpace] Administrator account created for {email}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize DreamSpace Interiors database.")
    parser.add_argument(
        "--create-admin",
        action="store_true",
        help="Prompt for (or read from env) initial administrator credentials.",
    )
    args = parser.parse_args()
    initialize_database(create_admin=args.create_admin)
