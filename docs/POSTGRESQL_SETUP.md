# Automatic PostgreSQL database setup

## Local Windows defaults

| Setting | Value |
|---|---|
| Host | `127.0.0.1` |
| Port | `5433` |
| Maintenance database | `postgres` |
| Username | `postgres` |
| Password | `postgres` |
| Application database | `filmstudio` |

The PostgreSQL server must already be installed and running. Double-click `start_local_windows.bat`. The launcher runs `python -m app.setup_database`, which connects to the maintenance database, checks `pg_database`, and issues `CREATE DATABASE filmstudio OWNER postgres` only if the database is absent. It does not drop, recreate, or clear an existing database. Existing provider/API settings in `.env` are preserved. Alembic migrations and application initialization run afterward.

The configured login must have permission to create databases (normally the local PostgreSQL superuser). The setup script reads an existing `.env` file and respects its `DATABASE_URL` or `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, and `PGPASSWORD` values. If no values are present, it uses the local development defaults shown above. You do not need to edit Python source to change your local PostgreSQL port or credentials.

## pgAdmin connection

Register the server with host `127.0.0.1`, port `5433`, maintenance database `filmstudio`, username `postgres`, and password `postgres`.

## Docker deployment

`start_windows.bat` starts PostgreSQL 16 and the application through Docker Compose. The host port is `5433`; inside the Docker network the app connects to `db:5432`. Compose initializes a new volume using database `filmstudio` and login `postgres` / `postgres`.

Docker initialization variables only apply when the PostgreSQL data directory is first created. If an existing `pgdata` volume was initialized with different credentials, changing `POSTGRES_USER` or `POSTGRES_PASSWORD` does not rewrite that existing cluster's users. Do not delete the volume just to change a password unless you have a verified backup and intend to erase that volume.

## Data preservation and security

`docker compose down` preserves the named `pgdata` volume. `docker compose down -v` deletes it. The password `postgres` is a weak development default; replace it with a strong secret before production and keep `.env` private.
