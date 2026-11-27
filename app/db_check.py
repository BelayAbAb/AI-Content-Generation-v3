"""Small connection preflight with actionable error messages."""
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from app.database import engine

if __name__ == '__main__':
    try:
        with engine.connect() as conn:
            conn.execute(text('SELECT 1'))
        print('Database connection OK.')
    except OperationalError as exc:
        msg = str(exc).lower()
        print('\nDATABASE CONNECTION FAILED.')
        if 'password authentication failed' in msg:
            print('The PostgreSQL username/password in .env is not accepted by the server.')
            print('Run: python -m app.setup_database')
        elif 'does not exist' in msg and 'database' in msg:
            print('The configured database does not exist. Create it in pgAdmin, then rerun setup.')
        elif 'connection refused' in msg:
            print('PostgreSQL is stopped or the configured host/port is incorrect.')
            print('Check the PostgreSQL Windows service and port (default in this project: 5433).')
        else:
            print(str(exc).splitlines()[0])
        raise SystemExit(1)
    finally:
        engine.dispose()
