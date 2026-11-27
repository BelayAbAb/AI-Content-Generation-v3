"""Safely create the local application database if it does not exist.

The PostgreSQL server must already be installed and running. Existing databases
are never dropped, recreated, or modified by this script. Credentials already
present in .env are respected; otherwise local development defaults are used.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote, urlparse, unquote

from sqlalchemy import create_engine, text
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"
DEFAULTS = {"PGHOST": "127.0.0.1", "PGPORT": "5433", "PGDATABASE": "filmstudio", "PGUSER": "postgres", "PGPASSWORD": "postgres"}


def load_database_settings() -> dict[str, str]:
    values = {k: str(v) for k, v in dotenv_values(ENV_FILE).items() if v is not None} if ENV_FILE.exists() else {}
    cfg = {**DEFAULTS, **{k: values[k] for k in DEFAULTS if values.get(k)}}
    # If a complete SQLAlchemy URL is already configured, it is authoritative.
    if values.get("DATABASE_URL"):
        parsed = urlparse(values["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://", 1))
        if parsed.hostname:
            cfg["PGHOST"] = parsed.hostname
        if parsed.port:
            cfg["PGPORT"] = str(parsed.port)
        if parsed.username:
            cfg["PGUSER"] = unquote(parsed.username)
        if parsed.password is not None:
            cfg["PGPASSWORD"] = unquote(parsed.password)
        if parsed.path.strip("/"):
            cfg["PGDATABASE"] = unquote(parsed.path.strip("/"))
    cfg["DATABASE_URL"] = values.get("DATABASE_URL") or (
        f"postgresql+psycopg://{quote(cfg['PGUSER'], safe='')}:"
        f"{quote(cfg['PGPASSWORD'], safe='')}@{cfg['PGHOST']}:{int(cfg['PGPORT'])}/"
        f"{quote(cfg['PGDATABASE'], safe='')}"
    )
    return cfg


def persist_database_settings(cfg: dict[str, str]) -> None:
    """Append missing DB settings without destroying provider settings or comments."""
    existing = ENV_FILE.read_text(encoding="utf-8") if ENV_FILE.exists() else ""
    present = {line.split("=", 1)[0].strip() for line in existing.splitlines() if "=" in line and not line.lstrip().startswith("#")}
    additions = [f"{key}={cfg[key]}" for key in ("DATABASE_URL", *DEFAULTS) if key not in present]
    if additions:
        with ENV_FILE.open("a", encoding="utf-8") as f:
            if existing and not existing.endswith("\n"):
                f.write("\n")
            f.write("\n# PostgreSQL local development connection (review before sharing)\n")
            f.write("\n".join(additions) + "\n")


def create_database_if_missing(cfg: dict[str, str]) -> None:
    import psycopg
    from psycopg import sql
    try:
        with psycopg.connect(host=cfg["PGHOST"], port=int(cfg["PGPORT"]), dbname="postgres",
                             user=cfg["PGUSER"], password=cfg["PGPASSWORD"], connect_timeout=8,
                             autocommit=True) as conn:
            exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (cfg["PGDATABASE"],)).fetchone()
            if exists:
                print(f"Database '{cfg['PGDATABASE']}' already exists; preserving its data.")
            else:
                conn.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(cfg["PGDATABASE"]), sql.Identifier(cfg["PGUSER"])))
                print(f"Database '{cfg['PGDATABASE']}' created.")
    except psycopg.OperationalError as exc:
        msg = str(exc).lower()
        if "password authentication failed" in msg:
            hint = "The configured PostgreSQL credentials were rejected. Check PGUSER/PGPASSWORD in .env."
        elif "connection refused" in msg or "timeout" in msg:
            hint = f"PostgreSQL is not reachable at {cfg['PGHOST']}:{cfg['PGPORT']}. Check the Windows service and port."
        else:
            hint = str(exc).splitlines()[0]
        raise RuntimeError(hint) from exc
    except psycopg.Error as exc:
        raise RuntimeError(f"Database creation failed. The configured user needs CREATEDB permission: {exc}") from exc


def main() -> None:
    cfg = load_database_settings()
    print("AI Film Studio — PostgreSQL preflight")
    print(f"Server: {cfg['PGHOST']}:{cfg['PGPORT']} | User: {cfg['PGUSER']} | Database: {cfg['PGDATABASE']}")
    create_database_if_missing(cfg)
    persist_database_settings(cfg)
    engine = create_engine(cfg["DATABASE_URL"], pool_pre_ping=True, connect_args={"connect_timeout": 8})
    try:
        with engine.connect() as connection:
            version = connection.execute(text("SELECT version()")).scalar_one()
        print("SUCCESS: application database connection established.")
        print(version.split(",")[0])
        print(f"Connection settings saved/preserved in {ENV_FILE}.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        raise SystemExit(f"\nDATABASE SETUP FAILED: {exc}") from exc
