from datetime import date
from io import BytesIO

import pandas as pd
import pytest

from automacao_dados.dashboard_extras import (
    DataPreviewError,
    inspect_upload,
    localized_status,
    prepare_recent_activity,
    prepare_status_chart,
)
from automacao_dados.dashboard_metrics import prepare_history
from automacao_dados.upload_service import UploadValidationError


@pytest.fixture
def sample_data():
    return pd.DataFrame(
        {
            "id": [1, 2],
            "produto": ["Notebook", "Mouse"],
            "categoria": ["Eletronicos", "Perifericos"],
            "quantidade": [2, 3],
            "preco_unitario": [3500.0, 80.0],
        }
    )


def test_inspect_csv(sample_data):
    content = sample_data.to_csv(index=False).encode("utf-8")

    result = inspect_upload("vendas.csv", content)

    assert result["rows"] == 2
    assert result["columns"] == 5
    assert result["missing_columns"] == []
    assert len(result["preview"]) == 2


def test_inspect_excel(sample_data):
    buffer = BytesIO()

    sample_data.to_excel(buffer, index=False)

    result = inspect_upload("vendas.xlsx", buffer.getvalue())

    assert result["format"] == "XLSX"
    assert result["rows"] == 2


def test_inspect_json(sample_data):
    content = sample_data.to_json(orient="records").encode("utf-8")

    result = inspect_upload("vendas.json", content)

    assert result["format"] == "JSON"
    assert result["rows"] == 2


def test_detects_missing_columns(sample_data):
    incomplete = sample_data.drop(columns=["preco_unitario"])

    content = incomplete.to_csv(index=False).encode("utf-8")

    result = inspect_upload("vendas.csv", content)

    assert result["missing_columns"] == ["preco_unitario"]


def test_rejects_invalid_json():
    with pytest.raises(DataPreviewError):
        inspect_upload("vendas.json", b"{invalid json")


def test_rejects_invalid_extension():
    with pytest.raises(UploadValidationError):
        inspect_upload("vendas.exe", b"conteudo")


def test_localized_status():
    assert localized_status("SUCCESS") == "Concluído"
    assert localized_status("FAILED") == "Falhou"
    assert localized_status("RUNNING") == "Em andamento"


def test_prepare_status_chart():
    distribution = pd.DataFrame(
        {
            "status": ["SUCCESS", "FAILED", "RUNNING"],
            "quantidade": [3, 1, 0],
        }
    )

    result = prepare_status_chart(distribution)

    assert result["status_label"].tolist() == [
        "Concluído",
        "Falhou",
    ]

    assert result["quantidade"].sum() == 4


def test_prepare_recent_activity():
    records = [
        {
            "id": "example-1",
            "input_file": "vendas.csv",
            "status": "SUCCESS",
            "started_at": "2026-11-23T20:00:00+00:00",
            "duration_seconds": 0.12,
            "records_processed": 5,
        }
    ]

    history = prepare_history(records)

    result = prepare_recent_activity(history)

    assert result.iloc[0]["Status"] == "Concluído"
    assert result.iloc[0]["Registros"] == 5
    assert date(2026, 11, 23).strftime("%d/%m/%Y") in (result.iloc[0]["Data"])
