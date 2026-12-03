"""Testes de consistência da release 1.0.0."""

from pathlib import Path

from fastapi.testclient import TestClient

from automacao_dados.api.app import app
from automacao_dados.api.schemas import HealthResponse


def test_application_version():
    assert app.version == "1.0.0"


def test_health_schema_version():
    assert HealthResponse().version == "1.0.0"


def test_health_endpoint():
    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["version"] == "1.0.0"


def test_release_documentation():
    root = Path(__file__).resolve().parents[1]

    required = [
        "README.md",
        "CHANGELOG.md",
        "docs/arquitetura.md",
        "docs/demonstracao_100.md",
        "docs/guia_100.md",
    ]

    for file in required:
        assert (root / file).is_file()
