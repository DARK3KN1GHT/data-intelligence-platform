"""Testes HTTP e de integração da API REST."""

from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import automacao_dados.pipeline as pipeline
import automacao_dados.report_paths as report_paths
import automacao_dados.upload_service as upload_module
from automacao_dados.api.app import app, get_repository
from automacao_dados.config import Settings
from automacao_dados.history import ExecutionRepository


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    config = Settings(project_root=tmp_path)
    repository = ExecutionRepository(tmp_path / "executions.sqlite3")
    monkeypatch.setattr(pipeline, "settings", config)
    monkeypatch.setattr(upload_module, "settings", config)
    monkeypatch.setattr(report_paths, "settings", config)
    monkeypatch.delenv("DATA_INTELLIGENCE_API_KEY", raising=False)
    app.dependency_overrides[get_repository] = lambda: repository
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def sales_csv() -> bytes:
    data = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "produto": ["Notebook", "Mouse", "Monitor"],
            "categoria": ["Eletronicos", "Perifericos", "Eletronicos"],
            "quantidade": [2, 5, 1],
            "preco_unitario": [3500, 80, 1200],
        }
    )
    return data.to_csv(index=False).encode("utf-8")


def test_health(client: TestClient):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["version"] == "0.9.0"


def test_empty_execution_list(client: TestClient):
    response = client.get("/api/v1/executions")
    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["items"] == []


def test_missing_execution(client: TestClient):
    response = client.get("/api/v1/executions/missing")
    assert response.status_code == 404


def test_pagination_rejects_invalid_limit(client: TestClient):
    response = client.get("/api/v1/executions?limit=1000")
    assert response.status_code == 422


def test_process_and_download_report(client: TestClient):
    response = client.post(
        "/api/v1/process",
        files={"file": ("vendas.csv", sales_csv(), "text/csv")},
    )
    assert response.status_code == 201, response.text
    result = response.json()
    assert result["total_registros"] == 3
    assert result["indicadores"]["faturamento_total"] == 8600.0

    execution_id = result["execution_id"]
    detail = client.get(f"/api/v1/executions/{execution_id}")
    assert detail.status_code == 200
    assert detail.json()["status"] == "SUCCESS"

    report = client.get(result["report_download_url"])
    assert report.status_code == 200
    assert report.content[:2] == b"PK"
    assert len(pd.read_excel(BytesIO(report.content), sheet_name="Dados")) == 3


def test_execution_list_filter(client: TestClient):
    client.post(
        "/api/v1/process",
        files={"file": ("vendas.csv", sales_csv(), "text/csv")},
    )
    success = client.get("/api/v1/executions?status=SUCCESS").json()
    failed = client.get("/api/v1/executions?status=FAILED").json()
    assert success["total"] == 1
    assert failed["total"] == 0


def test_rejects_invalid_extension(client: TestClient):
    response = client.post(
        "/api/v1/process",
        files={"file": ("script.exe", b"test", "application/octet-stream")},
    )
    assert response.status_code == 422


def test_rejects_oversized_upload(client: TestClient):
    response = client.post(
        "/api/v1/process",
        files={"file": ("vendas.csv", b"x" * (10 * 1024 * 1024 + 1))},
    )
    assert response.status_code == 422


def test_rejects_invalid_sales_data_and_records_failure(client: TestClient):
    bad = b"id,produto,categoria,quantidade,preco_unitario\n1,Mouse,Perifericos,-1,10\n"
    response = client.post(
        "/api/v1/process",
        files={"file": ("dados.csv", bad, "text/csv")},
    )
    assert response.status_code == 422
    failed = client.get("/api/v1/executions?status=FAILED").json()
    assert failed["total"] == 1
    assert failed["items"][0]["status"] == "FAILED"


def test_unavailable_report(client: TestClient):
    response = client.get("/api/v1/executions/unknown/report")
    assert response.status_code == 404
