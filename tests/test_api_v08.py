"""Testes de segurança, prontidão e observabilidade da API."""

import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from automacao_dados.api.app import app, get_repository
from automacao_dados.history import ExecutionRepository


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Cria uma API de teste com banco SQLite isolado."""
    monkeypatch.delenv("DATA_INTELLIGENCE_ENV", raising=False)
    monkeypatch.delenv("DATA_INTELLIGENCE_API_KEY", raising=False)

    repository = ExecutionRepository(tmp_path / "v08_test.sqlite3")
    app.dependency_overrides[get_repository] = lambda: repository

    try:
        with TestClient(app) as test_client:
            yield test_client, repository
    finally:
        app.dependency_overrides.clear()


def test_development_without_key_allows_local_access(client):
    """Mantém o acesso local quando não existe chave configurada."""
    test_client, _ = client

    response = test_client.get("/api/v1/summary")

    assert response.status_code == 200


def test_development_with_key_requires_authentication(client, monkeypatch):
    """Exige autenticação quando uma chave está configurada."""
    test_client, _ = client

    monkeypatch.setenv(
        "DATA_INTELLIGENCE_API_KEY",
        "development-secret",
    )

    response = test_client.get("/api/v1/summary")

    assert response.status_code == 401


@pytest.mark.parametrize("api_key", ["", "chave-curta"])
def test_production_rejects_invalid_configuration(
    client,
    monkeypatch,
    api_key,
):
    """Produção não deve operar sem uma chave suficientemente longa."""
    test_client, _ = client

    monkeypatch.setenv("DATA_INTELLIGENCE_ENV", "production")
    monkeypatch.setenv("DATA_INTELLIGENCE_API_KEY", api_key)

    response = test_client.get("/api/v1/summary")

    assert response.status_code == 503


def test_production_rejects_request_without_key(client, monkeypatch):
    """Mesmo com configuração válida, o cliente deve se autenticar."""
    test_client, _ = client

    monkeypatch.setenv("DATA_INTELLIGENCE_ENV", "production")
    monkeypatch.setenv(
        "DATA_INTELLIGENCE_API_KEY",
        "production-secret-key-with-32-characters",
    )

    response = test_client.get("/api/v1/summary")

    assert response.status_code == 401


def test_production_accepts_correct_key(client, monkeypatch):
    """Uma chave correta permite acessar o endpoint protegido."""
    test_client, _ = client
    secret = "production-secret-key-with-32-characters"

    monkeypatch.setenv("DATA_INTELLIGENCE_ENV", "production")
    monkeypatch.setenv("DATA_INTELLIGENCE_API_KEY", secret)

    response = test_client.get(
        "/api/v1/summary",
        headers={"X-API-Key": secret},
    )

    assert response.status_code == 200


def test_invalid_environment_is_rejected(client, monkeypatch):
    """Ambientes desconhecidos não devem liberar os endpoints."""
    test_client, _ = client

    monkeypatch.setenv("DATA_INTELLIGENCE_ENV", "unknown")

    response = test_client.get("/api/v1/summary")

    assert response.status_code == 503


def test_readiness_reports_healthy_database(client):
    """A API deve reconhecer um banco SQLite inicializado."""
    test_client, _ = client

    response = test_client.get("/api/v1/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "ok",
    }


def test_readiness_detects_missing_table(client):
    """A API deve detectar quando a tabela principal não existe."""
    test_client, repository = client

    with repository._connect() as connection:
        connection.execute("DROP TABLE executions")

    response = test_client.get("/api/v1/ready")

    assert response.status_code == 503


def test_request_monitoring_adds_identifier_and_logs(client, caplog):
    """Cada requisição deve ter ID e registro de duração."""
    test_client, _ = client

    with caplog.at_level(
        logging.INFO,
        logger="automacao_dados.api.app",
    ):
        response = test_client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.headers["X-Request-ID"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"

    assert any(
        "duration_ms=" in message and "GET" in message and "/api/v1/health" in message
        for message in caplog.messages
    )


def test_root_redirects_to_documentation(client):
    """A raiz da API deve encaminhar para a documentação Swagger."""
    test_client, _ = client

    response = test_client.get("/", follow_redirects=False)

    assert response.status_code in {302, 307, 308}
    assert response.headers["location"] == "/docs"
