"""Wait for Postgres and create the app database (APP_DB_NAME, default mem0_app) if it is
missing. Upstream's compose does this with an init script that Railway's Postgres never
runs. Exit 1 with a one-line message when it can't be done."""
import os
import sys
import time

import psycopg
from psycopg import sql

host = os.environ.get("POSTGRES_HOST", "")
port = os.environ.get("POSTGRES_PORT", "5432")
user = os.environ.get("POSTGRES_USER", "")
password = os.environ.get("POSTGRES_PASSWORD", "")
dbname = os.environ.get("POSTGRES_DB", "postgres")
app_db = os.environ.get("APP_DB_NAME", "mem0_app")

missing = [n for n, v in (("POSTGRES_HOST", host), ("POSTGRES_USER", user), ("POSTGRES_PASSWORD", password)) if not v]
if missing:
    print(f"{', '.join(missing)} not set. They should point at the Postgres service "
          "(${{Postgres.RAILWAY_PRIVATE_DOMAIN}} and its user and password).")
    sys.exit(1)

last = ""
for attempt in range(60):  # up to 5 minutes while Postgres starts
    try:
        with psycopg.connect(host=host, port=port, user=user, password=password, dbname=dbname,
                             connect_timeout=5, autocommit=True) as conn:
            if conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (app_db,)).fetchone() is None:
                conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(app_db)))
                print(f"==> Created database {app_db}", file=sys.stderr)
        sys.exit(0)
    except psycopg.OperationalError as e:
        last = str(e).strip().splitlines()[-1] if str(e).strip() else e.__class__.__name__
        last = last.split("FATAL:")[-1].strip()
        if "password authentication failed" in last or "does not exist" in last:
            print(f"Postgres refused the connection: {last}. Check POSTGRES_USER, POSTGRES_PASSWORD "
                  "and POSTGRES_DB on the Mem0 service against the Postgres service.")
            sys.exit(1)
        print(f"==> Postgres not ready yet ({attempt + 1}/60): {last}", file=sys.stderr)
        time.sleep(5)
print(f"Postgres at {host}:{port} did not answer for 5 minutes (last error: {last}). "
      "Check that the Postgres service is running, then redeploy.")
sys.exit(1)
