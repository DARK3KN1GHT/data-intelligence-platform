"""Cobertura de autenticação, observabilidade e resumo agregado."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from automacao_dados.api.app import app, get_repository
from automacao_dados.history import ExecutionRepository


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("DATA_INTELLIGENCE_API_KEY", raising=False)
    repository = ExecutionRepository(tmp_path / "test_v07.sqlite3")
    app.dependency_overrides[get_repository] = lambda: repository
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def test_health_shows_version(client: TestClient):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["version"] == "0.8.0"


def test_request_id_header(client: TestClient):
    response = client.get("/api/v1/health")
    assert response.headers["X-Request-ID"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_request_ids_are_unique(client: TestClient):
    first = client.get("/api/v1/health")
    second = client.get("/api/v1/health")
    assert first.headers["X-Request-ID"] != second.headers["X-Request-ID"]


def test_summary_empty(client: TestClient):
    response = client.get("/api/v1/summary")
    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["success_rate"] == 0.0


def test_summary_success_and_failure(client: TestClient):
    repo = app.dependency_overrides[get_repository]()
    repo.start("ok-1", "vendas.csv")
    repo.finish(
        "ok-1",
        status="SUCCESS",
        duration=0.2,
        result={
            "total_registros": 3,
            "total_anomalias": 1,
            "indicadores": {"faturamento_total": 100.0},
        },
    )
    repo.start("fail-1", "invalido.csv")
    repo.finish("fail-1", status="FAILED", duration=0.1, error="inválido")
    payload = client.get("/api/v1/summary").json()
    assert payload["total"] == 2
    assert payload["success"] == 1
    assert payload["failed"] == 1
    assert payload["processed_records"] == 3
    assert payload["revenue"] == 100.0
    assert payload["success_rate"] == 50.0


def test_key_required_when_configured(client: TestClient, monkeypatch):
    monkeypatch.setenv("DATA_INTELLIGENCE_API_KEY", "teste-chave-privada")
    response = client.get("/api/v1/executions")
    assert response.status_code == 401


def test_wrong_key_rejected(client: TestClient, monkeypatch):
    monkeypatch.setenv("DATA_INTELLIGENCE_API_KEY", "teste-chave-privada")
    response = client.get("/api/v1/summary", headers={"X-API-Key": "incorreta"})
    assert response.status_code == 401


def test_correct_key_allows_access(client: TestClient, monkeypatch):
    monkeypatch.setenv("DATA_INTELLIGENCE_API_KEY", "teste-chave-privada")
    response = client.get(
        "/api/v1/summary", headers={"X-API-Key": "teste-chave-privada"}
    )
    assert response.status_code == 200


def test_health_stays_public(client: TestClient, monkeypatch):
    monkeypatch.setenv("DATA_INTELLIGENCE_API_KEY", "teste-chave-privada")
    assert client.get("/api/v1/health").status_code == 200


def test_upload_requires_key(client: TestClient, monkeypatch):
    monkeypatch.setenv("DATA_INTELLIGENCE_API_KEY", "teste-chave-privada")
    response = client.post(
        "/api/v1/process",
        files={"file": ("vendas.csv", b"id,produto\n1,Notebook", "text/csv")},
    )
    assert response.status_code == 401
