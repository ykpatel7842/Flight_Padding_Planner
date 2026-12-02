"""Change the class MySQL password and save the new one to .env (run it YOURSELF, in your own terminal).

    python scripts/cloud_change_password.py

Reads host, port, user and database from .env. Asks for the temporary password from the
instructor's email and a new password of your choice (neither is shown on screen), runs
ALTER USER, checks the new password works with SELECT USER(), DATABASE(), and only then
writes DB_PASSWORD=<new> into .env. .env is git-ignored: never share it or commit it.
"""
import getpass
import sys
from pathlib import Path

import pymysql
from dotenv import dotenv_values

ENV = Path(__file__).resolve().parents[1] / ".env"


def connect(cfg, password):
    return pymysql.connect(host=cfg["DB_HOST"], port=int(cfg["DB_PORT"]), user=cfg["DB_USER"],
                           password=password, database=cfg["DB_NAME"], connect_timeout=15,
                           ssl={"ssl": {}})  # DigitalOcean managed MySQL requires TLS


def main():
    cfg = dotenv_values(ENV)
    missing = [k for k in ("DB_HOST", "DB_PORT", "DB_USER", "DB_NAME") if not cfg.get(k)]
    if missing:
        sys.exit(f"{ENV} is missing {', '.join(missing)}")

    old = getpass.getpass("Temporary password from the email (hidden): ")
    new = getpass.getpass("New password (hidden; no quotes or backslashes): ")
    if not new or any(c in new for c in "'\"\\") or new != getpass.getpass("New password again: "):
        sys.exit("Passwords empty, contain quotes/backslashes, or do not match. Nothing changed.")

    with connect(cfg, old) as con, con.cursor() as cur:
        cur.execute("ALTER USER USER() IDENTIFIED BY %s", (new,))
    print("Password changed.")

    with connect(cfg, new) as con, con.cursor() as cur:
        cur.execute("SELECT USER(), DATABASE()")
        print("New password works:", cur.fetchone())

    lines = [l for l in ENV.read_text(encoding="utf-8").splitlines() if not l.startswith("DB_PASSWORD=")]
    lines.append(f"DB_PASSWORD={new}")
    ENV.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved DB_PASSWORD to {ENV} (git-ignored).")


if __name__ == "__main__":
    main()
