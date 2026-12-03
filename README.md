# Data Intelligence Platform

**Version 1.0.0 — Python Backend, Automation and Data Engineering Portfolio**

A modular data intelligence platform built with Python.
It imports structured datasets, validates records, computes
business indicators, generates Excel reports, and maintains
a persistent history of executions.

## Features

- CSV, XLSX and JSON data ingestion
- Data quality validation
- Sales data transformation
- Revenue and product analytics
- IQR-based anomaly detection
- Excel reports with indicators and charts
- SQLite execution history
- FastAPI REST API
- Streamlit dashboard
- API key authentication for protected endpoints
- HTTP request monitoring
- Docker Compose deployment for local use
- Portable report downloads across Windows and Docker
- Automated testing and GitHub Actions CI

## Technology Stack

| Area | Technology |
| --- | --- |
| Language | Python 3.13 |
| Data | Pandas |
| API | FastAPI |
| Dashboard | Streamlit, Altair |
| Database | SQLite |
| Excel | openpyxl, XlsxWriter |
| Infrastructure | Docker Compose |
| Testing | pytest, httpx |
| Quality | Ruff |
| CI | GitHub Actions |

## Architecture

```text
CSV / XLSX / JSON
        |
        v
   Data Validation
        |
        v
   Data Processing
        |
        +------> Sales Analytics
        |
        +------> Anomaly Detection
        |
        +------> Excel Reports
        |
        v
   SQLite History
        |
    +---+---+
    |       |
  FastAPI  Streamlit
```

Read [Architecture](docs/arquitetura.md).

## Local Installation

Requires Python 3.13 or later.

```powershell
git clone https://github.com/DARK3KN1GHT/data-intelligence-platform.git
cd data-intelligence-platform

python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install -e ".[dev]"
```

## Start the Dashboard

```powershell
python -m streamlit run src/automacao_dados/portal.py
```

Dashboard: http://127.0.0.1:8501

## Start the API

```powershell
python -m uvicorn automacao_dados.api.app:app --reload
```

Swagger: http://127.0.0.1:8000/docs

Health: http://127.0.0.1:8000/api/v1/health

Readiness: http://127.0.0.1:8000/api/v1/ready

## Command-Line Interface

```powershell
automacao-dados --help
automacao-dados run --input data/raw/vendas.csv
automacao-dados history --limit 10
```

Supported formats: CSV, XLSX and JSON.

Expected input columns:

- id
- produto
- categoria
- quantidade
- preco_unitario

## Docker Compose

Create a local environment configuration file:

```powershell
Copy-Item .env.example .env
```

Set a strong `DATA_INTELLIGENCE_API_KEY` in `.env`.

Never commit secrets or environment files to GitHub.

Start the application:

```powershell
docker compose up --build -d
docker compose ps
```

Local dashboard: http://127.0.0.1:8501

Local API documentation: http://127.0.0.1:8000/docs

The API uses an `X-API-Key` header for protected
endpoints in the production configuration.

Both services use the shared `./data:/app/data` volume.

## Tests and Quality

```powershell
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
```

GitHub Actions runs these checks automatically.

## Documentation

- [Architecture](docs/arquitetura.md)
- [Demonstration](docs/demonstracao_100.md)
- [Release Validation](docs/guia_100.md)
- [Changelog](CHANGELOG.md)

## Security and Limitations

This application is intended for local technical demonstrations.

The Streamlit dashboard does not provide individual
user authentication.

The Docker Compose configuration binds the application
ports to localhost.

The platform is not intended to be exposed directly
to the public internet without additional security.

Other limitations:

- Uploads are limited to 10 MB.
- SQLite is used for local persistence.
- Legacy Excel downloads require the physical report
  file to remain available under data/reports.
- No multi-user authorization system is implemented.

## Author

[DARK3KN1GHT](https://github.com/DARK3KN1GHT)

Python backend, automation and data engineering portfolio.
