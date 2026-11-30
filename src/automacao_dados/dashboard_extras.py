from io import BytesIO

import pandas as pd

from automacao_dados.upload_service import validate_upload

REQUIRED_COLUMNS = {
    "id",
    "produto",
    "categoria",
    "quantidade",
    "preco_unitario",
}

STATUS_LABELS = {
    "SUCCESS": "Concluído",
    "FAILED": "Falhou",
    "RUNNING": "Em andamento",
}

STATUS_COLORS = {
    "SUCCESS": "#14B8A6",
    "FAILED": "#F87171",
    "RUNNING": "#FBBF24",
}


class DataPreviewError(ValueError):
    """Erro ao interpretar um arquivo para pré-visualização."""


def inspect_upload(filename: str, content: bytes) -> dict:
    """Valida e inspeciona um arquivo antes do processamento."""
    original_name = validate_upload(filename, content)
    extension = original_name.rsplit(".", maxsplit=1)[-1].lower()

    source = BytesIO(content)

    try:
        if extension == "csv":
            df = pd.read_csv(source)
        elif extension == "xlsx":
            df = pd.read_excel(source)
        else:
            df = pd.read_json(source)

    except (ValueError, OSError, UnicodeError) as exc:
        raise DataPreviewError(f"Não foi possível ler o arquivo: {exc}") from exc

    if not isinstance(df, pd.DataFrame) or df.empty:
        raise DataPreviewError("O arquivo não contém registros válidos para análise.")

    missing = sorted(REQUIRED_COLUMNS - set(df.columns))

    return {
        "filename": original_name,
        "format": extension.upper(),
        "rows": len(df),
        "columns": len(df.columns),
        "column_names": list(df.columns),
        "missing_columns": missing,
        "preview": df.head(10).copy(),
    }


def localized_status(status: str) -> str:
    """Retorna o nome de exibição de um status."""
    return STATUS_LABELS.get(status, status)


def prepare_status_chart(distribution: pd.DataFrame) -> pd.DataFrame:
    """Prepara a distribuição para apresentação no dashboard."""
    result = distribution.copy()
    result["status_label"] = result["status"].map(localized_status)
    result["quantidade"] = result["quantidade"].astype(int)

    return result.loc[
        result["quantidade"] > 0,
        ["status", "status_label", "quantidade"],
    ].reset_index(drop=True)


def prepare_recent_activity(
    history: pd.DataFrame,
    *,
    timezone: str = "America/Sao_Paulo",
    limit: int = 10,
) -> pd.DataFrame:
    """Formata as execuções recentes para exibição."""
    columns = [
        "started_at",
        "status",
        "input_file",
        "records_processed",
        "duration_seconds",
    ]

    result = history.head(limit)[columns].copy()

    if result.empty:
        return pd.DataFrame(
            columns=[
                "Data",
                "Status",
                "Arquivo",
                "Registros",
                "Duração (s)",
            ]
        )

    result["started_at"] = (
        result["started_at"].dt.tz_convert(timezone).dt.strftime("%d/%m/%Y %H:%M")
    )

    result["status"] = result["status"].map(localized_status)

    return result.rename(
        columns={
            "started_at": "Data",
            "status": "Status",
            "input_file": "Arquivo",
            "records_processed": "Registros",
            "duration_seconds": "Duração (s)",
        }
    )
