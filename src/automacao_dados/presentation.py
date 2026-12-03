"""Formatação de dados para apresentação no portal."""

import re
from datetime import datetime
from pathlib import Path

import pandas as pd

from automacao_dados.dashboard_extras import localized_status

REVENUE_EMPTY = "—"


def source_label(filename: object) -> str:
    """Exibe apenas o nome amigável de um arquivo."""
    if not isinstance(filename, str) or not filename.strip():
        return "Arquivo desconhecido"

    basename = filename.replace("\\", "/").split("/")[-1]

    basename = re.sub(
        r"_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(?=\.)",
        "",
        basename,
        flags=re.IGNORECASE,
    )

    return basename or "Arquivo desconhecido"


def source_format(filename: object) -> str:
    """Identifica o formato do arquivo."""
    extension = Path(source_label(filename)).suffix.lower().lstrip(".")

    return {
        "xlsx": "Excel",
        "csv": "CSV",
        "json": "JSON",
    }.get(extension, "Outro")


def display_date(value: object, *, with_time: bool = False) -> str:
    """Formata datas no horário de São Paulo."""
    moment = pd.to_datetime(value, utc=True, errors="coerce")

    if pd.isna(moment):
        return "Data desconhecida"

    local = moment.tz_convert("America/Sao_Paulo")

    pattern = "%d/%m/%Y %H:%M" if with_time else "%d/%m/%Y"

    return local.strftime(pattern)


def report_filename(source: object, started_at: object) -> str:
    """Gera nomes amigáveis para download de relatórios."""
    format_name = Path(source_label(source)).suffix.lower().lstrip(".")

    if format_name not in {"csv", "xlsx", "json"}:
        format_name = "dados"

    date_text = display_date(started_at).replace("/", "-")

    if date_text == "Data desconhecida":
        date_text = datetime.now().strftime("%d-%m-%Y")

    return f"Report Sales {date_text}_{format_name}.xlsx"


def money(value: object) -> str:
    """Formata valores em reais."""
    if value is None or pd.isna(value):
        return REVENUE_EMPTY

    amount = f"{float(value):,.2f}"

    return "R$ " + amount.replace(",", "_").replace(".", ",").replace("_", ".")


def format_rows(value: object) -> str:
    """Formata a quantidade de linhas sempre como texto."""
    if value is None or pd.isna(value):
        return "—"

    return f"{int(value):,}".replace(",", ".")


def audit_view(history: pd.DataFrame) -> pd.DataFrame:
    """Prepara a tabela de histórico com tipos consistentes."""
    columns = [
        "Data",
        "Base de dados",
        "Formato",
        "Situação",
        "Linhas",
        "Faturamento",
    ]

    if history.empty:
        return pd.DataFrame(columns=columns).astype("string")

    records = []

    for record in history.to_dict("records"):
        records.append(
            {
                "Data": display_date(
                    record.get("started_at"),
                    with_time=True,
                ),
                "Base de dados": source_label(record.get("input_file")),
                "Formato": source_format(record.get("input_file")),
                "Situação": localized_status(record.get("status", "")),
                "Linhas": format_rows(record.get("records_processed")),
                "Faturamento": money(record.get("revenue")),
            }
        )

    result = pd.DataFrame(records, columns=columns)

    return result.astype("string")
