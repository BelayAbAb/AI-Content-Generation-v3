# Operations and deployment

- Development: run `start_windows.bat`; Docker Compose starts PostgreSQL 16 on host port 5433. Use `start_local_windows.bat` with an independently installed PostgreSQL server.
- PostgreSQL: set `DATABASE_URL=postgresql+psycopg://user:password@host:5433/db` for host-based development; inside Compose use `db:5432`. Add Alembic migrations before production.
- Demo mode is safe for UI and workflow tests. Live mode requires API credentials and provider-specific adapter payloads.
- Never expose development mode publicly. Enable APP_API_KEY, TLS, reverse proxy, rate limiting and enterprise OIDC/MFA/RBAC before multi-user deployment.
- Store credentials in a secret manager; verify licences for models, datasets, voices, music and generated assets.
- Add S3-compatible storage, malware scanning, file-type validation, retention and deletion workflows.
- FastAPI background tasks are not a crash-safe distributed queue. Replace with Celery/Dramatiq/Temporal + Redis/RabbitMQ for production.
- Back up database and object storage; define and test RPO/RTO. No HA/DR guarantee is made by this starter.
- Full MP4 assembly needs real generated media, approved timeline and FFmpeg render pipeline.
