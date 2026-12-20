# Local Airflow scheduler

The `seattle_fleet_ingestion` DAG checks for a new release Mondays at 9 AM in America/New_York, starting December 15, 2026. Newly created DAGs start paused. Catchup is disabled, only one run can be active, and failures require manual review and retry. A release already in PostgreSQL produces a successful skip.

## First setup

1. Configure the project root `.env` from `.env.example`. Prepare the fleet database using `database/schema.sql` on an empty database. Containers connect to the host through `host.docker.internal`. The separate Compose PostgreSQL service stores Airflow metadata.
2. In this directory, copy `.env.example` to `.env` only on first setup. Set a private administrator password. Generate a Fernet key with `python -c "import base64,secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"` and a separate JWT secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Keep both files private and preserve existing keys.
3. From this directory with Docker Desktop running, execute each command after the previous one succeeds.

```powershell
docker compose config --quiet
docker compose build
docker compose up airflow-init
docker compose up -d
docker compose ps
docker compose exec airflow-scheduler airflow dags list-import-errors
```

Open http://localhost:8080 with username `airflow` and your configured password. Trigger a manual check, review the task log and confirm the row count stays stable on a second run of the same release. Enable the DAG for weekly checks. Avoid running the local benchmark concurrently.

Keep Docker, the host and PostgreSQL available during scheduled runs. Use `docker compose stop` and `docker compose start` to pause and resume services. Rebuild after changing dependencies. This local development setup uses example credentials internally and is unsuitable for public deployment.
