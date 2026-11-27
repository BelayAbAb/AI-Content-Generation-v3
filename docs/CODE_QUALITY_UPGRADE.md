# Code Quality Upgrade Notes

## Scope preserved
This upgrade retains the original application modules, pipeline stages, web workspace, storyboard and schema, documentation, deployment scripts, sample data, migrations, submission materials, and existing tests. No original functional section was intentionally removed.

## Changes
- Added `tests/conftest.py` to give automated tests an isolated SQLite database by default. This prevents test collection from requiring a locally running PostgreSQL server or changing the developer's application database.
- Explicit `DATABASE_URL` values supplied by CI or the test runner remain respected.
- The application deployment configuration remains PostgreSQL-first; the test-only SQLite setting does not change `.env`, Docker, or Windows startup behavior.

## Verification performed
- Python source compilation: passed.
- Existing automated test suite: 18 passed using the isolated SQLite test database.
- PostgreSQL runtime, live AI providers, ComfyUI/media generation, and Windows startup were not exercised in this build environment. Configure the services and credentials described in the existing documentation before production use.

## Run checks
From this project directory:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

For the application, follow the existing PostgreSQL setup and Windows startup instructions in `README.md` and `docs/POSTGRESQL_SETUP.md`.
