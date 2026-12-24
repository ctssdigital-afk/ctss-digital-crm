import argparse
import sys

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import select

from app.database import SessionLocal
from app.models import AdminUser


def normalized_email(value: str) -> str:
    try:
        return validate_email(value, check_deliverability=False).normalized.lower()
    except EmailNotValidError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Manage the Chinni Lawn & Sprinkler Services admin email allowlist"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add_command = commands.add_parser("add", help="Allow an email to sign in")
    add_command.add_argument("email", type=normalized_email)

    seed_command = commands.add_parser("seed", help="Add an email only if it is not already listed")
    seed_command.add_argument("email", type=normalized_email)

    commands.add_parser("list", help="List allowed admin emails")

    deactivate_command = commands.add_parser("deactivate", help="Disable an admin email")
    deactivate_command.add_argument("email", type=normalized_email)

    args = parser.parse_args()
    with SessionLocal() as db:
        if args.command == "add":
            admin = db.get(AdminUser, args.email)
            if admin is None:
                db.add(AdminUser(email=args.email, is_active=True))
            else:
                admin.is_active = True
            db.commit()
            print("Admin email enabled.")
            return 0

        if args.command == "seed":
            # Runs on every start, so it must not re-enable a deactivated admin.
            if db.get(AdminUser, args.email) is None:
                db.add(AdminUser(email=args.email, is_active=True))
                db.commit()
            return 0

        if args.command == "list":
            for admin in db.scalars(select(AdminUser).order_by(AdminUser.email)):
                state = "active" if admin.is_active else "inactive"
                print(f"{admin.email}\t{state}")
            return 0

        admin = db.get(AdminUser, args.email)
        if admin is None:
            print("Admin email not found.", file=sys.stderr)
            return 1
        admin.is_active = False
        db.commit()
        print("Admin email deactivated.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
