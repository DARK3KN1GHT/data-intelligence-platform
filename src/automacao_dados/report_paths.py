"""Localização segura de relatórios no Windows e no Docker."""

from pathlib import Path

from automacao_dados.config import settings


def resolve_report_path(stored_path: object) -> Path | None:
    """Localiza um Excel exclusivamente na pasta autorizada."""
    if not isinstance(stored_path, str) or not stored_path.strip():
        return None

    basename = stored_path.replace("\\", "/").rstrip("/").split("/")[-1]

    if not basename or basename in {".", ".."}:
        return None

    if Path(basename).suffix.lower() != ".xlsx":
        return None

    reports_dir = settings.reports_dir.resolve()
    candidate = (reports_dir / basename).resolve()

    if not candidate.is_relative_to(reports_dir):
        return None

    if not candidate.is_file():
        return None

    return candidate
