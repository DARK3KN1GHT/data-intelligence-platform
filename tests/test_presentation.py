"""Regressões dos nomes e tabelas apresentados no portal."""

import pandas as pd

from automacao_dados.presentation import (
    audit_view,
    display_date,
    money,
    report_filename,
    source_format,
    source_label,
)


def test_source_label_handles_windows_paths():
    assert source_label(r"data\raw\vendas.json") == "vendas.json"


def test_source_label_handles_unix_paths():
    assert source_label("/tmp/dados/relatorio.csv") == "relatorio.csv"


def test_source_format():
    assert source_format("vendas.xlsx") == "Excel"
    assert source_format("vendas.json") == "JSON"


def test_date_in_sao_paulo():
    assert display_date("2026-11-23T22:00:00+00:00") == "23/11/2026"


def test_report_filename_json():
    assert report_filename("data/raw/vendas.json", "2026-11-23T22:00:00Z") == (
        "Report Sales 23-11-2026_json.xlsx"
    )


def test_report_filename_csv():
    assert report_filename("vendas.csv", "2026-11-23T22:00:00Z") == (
        "Report Sales 23-11-2026_csv.xlsx"
    )


def test_money_formats_empty_and_numbers():
    assert money(None) == "—"
    assert money(11150) == "R$ 11.150,00"


def test_audit_view_hides_technical_columns():
    frame = pd.DataFrame(
        [
            {
                "id": "abcd-1234",
                "started_at": "2026-11-23T22:00:00Z",
                "input_file": r"data\raw\vendas.json",
                "status": "SUCCESS",
                "records_processed": 3,
                "revenue": 7850.0,
            }
        ]
    )
    result = audit_view(frame)
    assert "UUID" not in result.columns
    assert result.loc[0, "Base de dados"] == "vendas.json"
    assert result.loc[0, "Faturamento"] == "R$ 7.850,00"


def test_audit_view_empty():
    assert audit_view(pd.DataFrame()).empty
