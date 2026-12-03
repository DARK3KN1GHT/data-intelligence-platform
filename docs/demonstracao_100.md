# Demonstration — Version 1.0.0

## Goal

Present the platform as a backend and
data engineering portfolio project.

## Demo Flow

### 1. Dashboard

Open http://127.0.0.1:8501.

Show processing history and metrics.

### 2. Upload

Open the data processing page.

Upload a sample CSV containing these columns:

id,produto,categoria,quantidade,preco_unitario

### 3. Processing

Run the pipeline and inspect its indicators.

### 4. Reports

Download and open the generated Excel workbook.

### 5. Execution History

Show execution status and historical records.

### 6. API

Open http://127.0.0.1:8000/docs.

Explain protected endpoints and the X-API-Key header.

### 7. Engineering

Show the Python project structure,
automated tests, Docker configuration
and GitHub Actions workflow.

## Technical Highlights

- Modular Python architecture
- Persistent execution tracking
- Automated testing
- REST API
- Streamlit dashboard
- Docker Compose
- Excel reporting
- CI pipeline

## Limitations

Streamlit does not have individual user login.

The application must not be directly exposed
to the public internet without additional controls.
