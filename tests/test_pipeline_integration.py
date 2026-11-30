from pathlib import Path

import pandas as pd
import pytest

import automacao_dados.pipeline as pipeline
from automacao_dados.config import Settings
from automacao_dados.exceptions import (
    DataValidationError,
    IngestionError,
)


@pytest.fixture
def environment(tmp_path: Path, monkeypatch):
    settings = Settings(project_root=tmp_path)

    monkeypatch.setattr(
        pipeline,
        "settings",
        settings,
    )

    input_file = tmp_path / "sales.csv"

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
            "preco_unitario": [3500.0, 80.0, 1200.0],
        }
    )

    dataframe.to_csv(input_file, index=False)

    return input_file, settings


def test_pipeline_generates_complete_reports(environment):
    input_file, settings = environment

    result = pipeline.run_pipeline(
        input_file,
        execution_id="integration-test",
    )

    csv_file = Path(result["arquivo_saida"])
    excel_file = Path(result["arquivo_relatorio"])

    assert csv_file.is_file()
    assert excel_file.is_file()

    assert csv_file.parent == settings.processed_dir
    assert excel_file.parent == settings.reports_dir

    assert "integration-test" in excel_file.name
    assert result["total_registros"] == 3
    assert result["indicadores"]["faturamento_total"] == 8600.0

    processed = pd.read_csv(csv_file)

    assert "valor_total" in processed.columns
    assert processed["valor_total"].sum() == 8600.0

    with pd.ExcelFile(excel_file) as workbook:
        assert {"Resumo", "Dados"}.issubset(workbook.sheet_names)

        report_data = pd.read_excel(
            workbook,
            sheet_name="Dados",
        )

        assert len(report_data) == 3
        assert report_data["valor_total"].sum() == 8600.0


def test_pipeline_rejects_missing_file(tmp_path):
    missing_file = tmp_path / "missing.csv"

    with pytest.raises(IngestionError):
        pipeline.run_pipeline(missing_file)


def test_pipeline_rejects_invalid_data(environment):
    input_file, _ = environment

    dataframe = pd.read_csv(input_file)
    dataframe.loc[0, "quantidade"] = -10
    dataframe.to_csv(input_file, index=False)

    with pytest.raises(DataValidationError):
        pipeline.run_pipeline(input_file)
