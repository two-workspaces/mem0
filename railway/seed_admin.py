"""Create the first admin from ADMIN_EMAIL / ADMIN_PASSWORD. Upstream opens POST
/auth/register (and the dashboard's /setup) to whoever comes first while no user exists;
seeding before the API starts closes that. RESET_ADMIN_PASSWORD=true sets the admin's
password back to ADMIN_PASSWORD on this boot (the recovery path, since Railway has no
shell for upstream's reset script). Exit 1 with a message on bad input."""
import os
import sys

sys.path.insert(0, "/app")

from email_validator import EmailNotValidError, validate_email  # noqa: E402
from sqlalchemy import func, select  # noqa: E402

from auth import hash_password  # noqa: E402
from db import SessionLocal  # noqa: E402
from models import User  # noqa: E402

email = os.environ.get("ADMIN_EMAIL", "").strip()
password = os.environ.get("ADMIN_PASSWORD", "")
reset = os.environ.get("RESET_ADMIN_PASSWORD", "").lower() in {"1", "true", "yes", "on"}

with SessionLocal() as db:
    users = db.scalar(select(func.count(User.id)))
    if users and not reset:
        print("==> Admin account exists; sign in to the dashboard with it.")
        sys.exit(0)

    if not email or not password:
        print("ADMIN_EMAIL and ADMIN_PASSWORD must be set on the Mem0 service: they become the "
              "dashboard login. Set both and redeploy.")
        sys.exit(1)
    try:
        email = validate_email(email, check_deliverability=False).normalized
    except EmailNotValidError as e:
        print(f"ADMIN_EMAIL '{email}' is not a valid email address ({e}). Fix it and redeploy.")
        sys.exit(1)
    if len(password) < 12:
        print("ADMIN_PASSWORD must be at least 12 characters. Set a longer one and redeploy.")
        sys.exit(1)

    if not users:
        db.add(User(name="Admin", email=email, password_hash=hash_password(password), role="admin"))
        db.commit()
        print(f"==> Created the admin account {email} (password: ADMIN_PASSWORD on the Mem0 service).")
        sys.exit(0)

    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        print(f"RESET_ADMIN_PASSWORD is on but no account uses ADMIN_EMAIL {email}. "
              "Set ADMIN_EMAIL to the account's email, or delete RESET_ADMIN_PASSWORD, and redeploy.")
        sys.exit(1)
    user.password_hash = hash_password(password)
    db.commit()
    print(f"==> Password for {email} reset to ADMIN_PASSWORD. Delete RESET_ADMIN_PASSWORD now, "
          "or every redeploy resets it again.")
