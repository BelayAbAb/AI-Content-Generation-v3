# Level 1 — Working Foundation

**Release scope:** a locally runnable, testable software foundation for AI Film Studio. This is not a claim that live AI media providers or the full 16-module SRS are complete.

## Included in this foundation

1. **Project structure:** FastAPI application, SQLAlchemy data models, Alembic migration entry point, web workspace, separate production pipeline, schema, tests, storage/output directories, and operational documentation.
2. **Storyboard validation:** JSON Schema validation before production; required shot-field checks; unique shot IDs; character-reference integrity; declared narration-language check; supported frame-rate check; and sequential timeline-duration reconciliation.
3. **Fallback production pipeline:** script validation, labelled keyframe placeholders, explicit video fallback records, silent audio placeholders, retry/logging helpers, SHA-256 cache metadata, and independent stage execution. Placeholder assets are simulated and must never be described as real AI output.
4. **FFmpeg assembly:** narration concatenation, English SRT, radio-cut checkpoint, music/narration mix processing, loudness processing, AI disclosure end card, and vertical/horizontal exports.
5. **PostgreSQL setup:** automatic creation of the application database only when absent; configured `.env` credentials are respected; existing provider settings are preserved; existing databases are not dropped or recreated; Alembic and seed initialization are available.
6. **Basic tests:** API health/project creation, storyboard generation/validation, pipeline stage order and quality-gate behavior, storyboard integrity, cache bypass, database-configuration preservation, and CLI validation.

## Quick verification

```bash
python -m pip install -r requirements.txt
python pipeline/run.py --validate-only
python pipeline/run.py --dry-run
pytest -q
python -m compileall -q app pipeline tests migrations
node --check web/app.js
```

To run the fallback production workflow:

```bash
python pipeline/run.py
```

To regenerate rather than reuse cache entries:

```bash
python pipeline/run.py --no-cache
```

To inspect the local artifact inventory:

```bash
python pipeline/run.py --status
```

## PostgreSQL on Windows

1. Install and start PostgreSQL. This repository does not install the PostgreSQL server.
2. Review `.env.example`; copy it to `.env` if needed.
3. Set `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, and `PGPASSWORD` to the credentials configured on your own server. Development defaults are `127.0.0.1:5433`, `filmstudio`, `postgres`, `postgres`.
4. Run `start_local_windows.bat`.
5. The setup checks whether the database exists and creates it only if missing. It preserves existing database contents and existing non-database `.env` settings.
6. Alembic migration and model seed initialization then run before FastAPI starts at `http://127.0.0.1:8000`.

Do not expose the development password on a public or production server. Back up the database before any schema migration.

## Verified in the build environment

- 16 automated tests passed using SQLite for isolated tests.
- Python compilation completed.
- `web/app.js` passed Node syntax validation.
- The storyboard validation command accepted the included 8-shot / 63-second sample.
- The FFmpeg assembly stage produced H.264/AAC, 24 fps, 63-second outputs in 1080×1920 and 1920×1080, plus a radio-cut file.
- The end-to-end smoke test used fallback media only. It did not validate a real PostgreSQL server, real provider credentials, live GPU services, or generated Amharic speech/music/video.

## Known limitations

- PostgreSQL setup code is implemented, but a live PostgreSQL connection must be tested on the target machine.
- The current migration is an initial baseline; future schema evolution needs explicit, reviewed Alembic revisions.
- Local file cache is not distributed or multi-worker safe.
- The fallback media is for testing assembly and must not be submitted as a genuine AI-generated film.
- Provider adapters are integration points; no live Gemini, Cloudflare, Wan or ACE-Step calls were made in this verification.
- Authentication is optional unless `APP_API_KEY` is configured; this is not enterprise-grade identity/RBAC/MFA.
- Backup/restore, performance, security penetration, and multi-user concurrency tests remain outstanding.

## Level 1 acceptance checklist

- [x] Project directories and application entry points are present.
- [x] Storyboard is validated before any production stage.
- [x] Invalid shot references and timeline mismatches are rejected.
- [x] Fallback pipeline stages are independently executable.
- [x] Cache can be bypassed with `--no-cache`.
- [x] FFmpeg assembly creates both required aspect ratios from fallback inputs.
- [x] PostgreSQL setup preserves configured settings and does not drop existing databases.
- [x] Automated test suite passes in isolated SQLite mode.
- [ ] Confirm PostgreSQL startup/migration against the user's actual Windows installation.
- [ ] Confirm the application starts and can create/read a project on that PostgreSQL instance.
- [ ] Configure and verify at least one real media provider before calling the film pipeline AI-generated.
