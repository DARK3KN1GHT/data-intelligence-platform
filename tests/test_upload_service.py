from pathlib import Path

import pandas as pd
import pytest

import automacao_dados.pipeline as pipeline
from automacao_dados.config import Settings
from automacao_dados.exceptions import DataValidationError
from automacao_dados.history import ExecutionRepository
from automacao_dados.upload_service import (
    MAX_UPLOAD_BYTES,
    UploadValidationError,
    process_upload,
    safe_filename,
    validate_upload,
)


@pytest.fixture
def environment(tmp_path: Path, monkeypatch):
    config = Settings(project_root=tmp_path)

    monkeypatch.setattr(
        pipeline,
        "settings",
        config,
    )

    repository = ExecutionRepository(tmp_path / "executions.sqlite3")

    return tmp_path, repository


def sample_csv() -> bytes:
    dataframe = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "produto": ["Notebook", "Mouse", "Monitor"],
            "categoria": [
                "Eletronicos",
                "Perifericos",
                "Eletronicos",
            ],
            "quantidade": [2, 5, 1],
            "preco_unitario": [3500, 80, 1200],
        }
    )

    return dataframe.to_csv(index=False).encode("utf-8")


def test_accepts_csv():
    result = validate_upload("vendas.csv", sample_csv())

    assert result == "vendas.csv"


def test_rejects_unsupported_extension():
    with pytest.raises(UploadValidationError):
        validate_upload("programa.exe", b"abc")


def test_rejects_empty_file():
    with pytest.raises(UploadValidationError):
        validate_upload("vendas.csv", b"")


def test_rejects_oversized_file():
    content = b"x" * (MAX_UPLOAD_BYTES + 1)

    with pytest.raises(UploadValidationError):
        validate_upload("vendas.csv", content)


def test_sanitizes_filename():
    assert safe_filename("Relatorio de Vendas 2026.csv") == ("Relatorio_de_Vendas_2026")


def test_processes_csv_and_generates_report(environment):
    root, repository = environment

    result = process_upload(
        filename="vendas.csv",
        content=sample_csv(),
        repository=repository,
        upload_dir=root / "uploads",
    )

    assert result["status"] == "SUCCESS"
    assert result["total_registros"] == 3
    assert result["indicadores"]["faturamento_total"] == 8600.0

    assert Path(result["arquivo_saida"]).is_file()
    assert Path(result["arquivo_relatorio"]).is_file()

    history = repository.list_recent()

    assert len(history) == 1
    assert history[0]["status"] == "SUCCESS"
    assert history[0]["records_processed"] == 3


def test_upload_creates_unique_executions(environment):
    root, repository = environment

    first = process_upload(
        "vendas.csv",
        sample_csv(),
        repository=repository,
        upload_dir=root / "uploads",
    )

    second = process_upload(
        "vendas.csv",
        sample_csv(),
        repository=repository,
        upload_dir=root / "uploads",
    )

    assert first["execution_id"] != second["execution_id"]
    assert first["arquivo_relatorio"] != second["arquivo_relatorio"]
    assert len(repository.list_recent()) == 2


def test_invalid_data_is_registered_as_failure(environment):
    root, repository = environment

    invalid_data = (
        b"id,produto,categoria,quantidade,preco_unitario\n1,Mouse,Perifericos,-10,80\n"
    )

    with pytest.raises(DataValidationError):
        process_upload(
            "invalid.csv",
            invalid_data,
            repository=repository,
            upload_dir=root / "uploads",
        )

    history = repository.list_recent()

    assert len(history) == 1
    assert history[0]["status"] == "FAILED"
    assert history[0]["error_message"]

    assert not list((root / "uploads").glob("*.csv"))


def test_windows_style_filename_is_normalized():
    name = validate_upload(
        r"C:\temp\vendas.csv",
        sample_csv(),
    )

    assert name == "vendas.csv"
