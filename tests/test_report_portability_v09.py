"""Regressão de relatórios legados e fluxo completo da API."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import automacao_dados.pipeline as pipeline
import automacao_dados.report_paths as report_paths
import automacao_dados.upload_service as upload_service
from automacao_dados.api.app import app, get_repository
from automacao_dados.config import Settings
from automacao_dados.history import ExecutionRepository
from automacao_dados.report_paths import resolve_report_path


@pytest.fixture
def environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    config = Settings(project_root=tmp_path)

    monkeypatch.setattr(pipeline, "settings", config)
    monkeypatch.setattr(upload_service, "settings", config)
    monkeypatch.setattr(report_paths, "settings", config)

    monkeypatch.delenv("DATA_INTELLIGENCE_ENV", raising=False)
    monkeypatch.delenv("DATA_INTELLIGENCE_API_KEY", raising=False)

    repository = ExecutionRepository(tmp_path / "data" / "executions.sqlite3")

    app.dependency_overrides[get_repository] = lambda: repository

    try:
        with TestClient(app) as client:
            yield config, repository, client
    finally:
        app.dependency_overrides.clear()


def test_legacy_windows_path_resolves_inside_reports(environment):
    config, _, _ = environment

    config.reports_dir.mkdir(parents=True, exist_ok=True)

    expected = config.reports_dir / "historico.xlsx"
    expected.write_bytes(b"arquivo-teste")

    found = resolve_report_path(
        r"C:\Users\USER\Desktop\DEV\projeto\data\reports\historico.xlsx"
    )

    assert found == expected


def test_legacy_linux_path_resolves_inside_reports(environment):
    config, _, _ = environment

    config.reports_dir.mkdir(parents=True, exist_ok=True)

    expected = config.reports_dir / "novo.xlsx"
    expected.write_bytes(b"arquivo-teste")

    assert resolve_report_path("/app/data/reports/novo.xlsx") == expected


@pytest.mark.parametrize(
    "invalid",
    [
        None,
        "",
        "../segredo.txt",
        "/etc/passwd",
        "C:\\dados\\arquivo.csv",
    ],
)
def test_invalid_report_reference_is_rejected(environment, invalid):
    assert resolve_report_path(invalid) is None


def test_unavailable_report_is_not_downloaded(environment):
    _, repository, client = environment

    repository.start("without-report", "vendas.csv")

    repository.finish(
        "without-report",
        status="SUCCESS",
        duration=0.1,
        result={"arquivo_relatorio": r"C:\antigo\reports\inexistente.xlsx"},
    )

    response = client.get("/api/v1/executions/without-report/report")

    assert response.status_code == 404


def test_legacy_report_download_via_api(environment):
    config, repository, client = environment

    config.reports_dir.mkdir(parents=True, exist_ok=True)

    (config.reports_dir / "legado.xlsx").write_bytes(b"excel-legado")

    repository.start("legacy", "vendas.csv")

    repository.finish(
        "legacy",
        status="SUCCESS",
        duration=0.1,
        result={"arquivo_relatorio": (r"C:\projeto\data\reports\legado.xlsx")},
    )

    response = client.get("/api/v1/executions/legacy/report")

    assert response.status_code == 200
    assert response.content == b"excel-legado"


def test_upload_process_and_excel_download(environment):
    _, repository, client = environment

    source = (
        b"id,produto,categoria,quantidade,preco_unitario\n"
        b"1,Notebook,Eletronicos,2,3500\n"
        b"2,Mouse,Perifericos,5,80\n"
        b"3,Monitor,Eletronicos,1,1200\n"
    )

    response = client.post(
        "/api/v1/process",
        files={
            "file": (
                "vendas.csv",
                source,
                "text/csv",
            )
        },
    )

    assert response.status_code == 201, response.text

    payload = response.json()

    assert payload["total_registros"] == 3
    assert payload["indicadores"]["faturamento_total"] == 8600.0

    stored = repository.get(payload["execution_id"])

    assert stored is not None
    assert stored["status"] == "SUCCESS"

    report = client.get(payload["report_download_url"])

    assert report.status_code == 200
    assert report.content[:2] == b"PK"
    assert len(report.content) > 100
