# Architecture — Data Intelligence Platform 1.0.0

## Purpose

The application separates ingestion, validation,
processing, analysis, reporting, and persistence.

## Data Pipeline

1. Import a CSV, XLSX or JSON file.
2. Validate mandatory columns and data consistency.
3. Transform records with Pandas.
4. Calculate business indicators.
5. Detect possible anomalies using IQR.
6. Generate an Excel workbook.
7. Register the execution in SQLite.

## Components

### Ingestion

Reads source files and creates Pandas DataFrames.

### Validation

Checks required fields, duplicates and invalid values.

### Processing

Normalizes datasets and calculates derived fields.

### Analysis

Computes total revenue, product performance
and category-level indicators.

### Reporting

Creates XLSX workbooks with tables and charts.

### History

Tracks execution IDs, statuses, timestamps,
processing results and report paths.

### FastAPI

Provides health, readiness, data processing,
execution history, summary and report downloads.

### Streamlit

Provides dashboard views, dataset upload,
historical execution inspection and Excel downloads.

## Docker and Paths

The Docker Compose volume `./data:/app/data`
preserves local data between container rebuilds.

The environment variable DATA_INTELLIGENCE_PROJECT_ROOT
allows containers to use the same data directory.

Legacy Windows report paths are resolved
inside the configured reports directory.

## Security

Production API endpoints require a configured API key.
The Streamlit dashboard has no individual login.

The project is intended for controlled local use.

## Quality

The project uses pytest, Ruff and GitHub Actions.
