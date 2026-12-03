# Release 1.0.0 — Validation Guide

## Python Quality Checks

```powershell
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
```

## Docker Validation

```powershell
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

## Manual Checklist

- Dashboard opens on localhost:8501.
- API health endpoint reports version 1.0.0.
- SQLite readiness endpoint reports ready.
- CSV upload succeeds.
- Processing produces correct indicators.
- Excel report downloads correctly.
- Execution history remains available.
- Historical reports can still be downloaded.
- GitHub Actions passes before merging.

## Data Preservation

The release installation does not delete:

- data/executions.sqlite3
- data/reports
- data/raw
- data/processed
- .env

## Security

The dashboard does not implement individual logins.
Do not expose the application directly to the internet.

## Release Process

1. Validate tests.
2. Commit changes.
3. Push release/v1.0.0.
4. Create Pull Request into main.
5. Review GitHub Actions.
6. Merge the release.
7. Update local main.
