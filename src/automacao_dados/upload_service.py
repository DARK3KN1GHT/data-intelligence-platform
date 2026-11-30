import re
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from automacao_dados.config import settings
from automacao_dados.history import ExecutionRepository
from automacao_dados.pipeline import run_pipeline

MAX_UPLOAD_BYTES = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".csv",
    ".xlsx",
    ".json",
}


class UploadValidationError(ValueError):
    """Erro de validação do arquivo enviado."""


def validate_upload(filename: str, content: bytes) -> str:
    if not isinstance(filename, str):
        raise UploadValidationError("Nome de arquivo inválido.")

    if not isinstance(content, bytes):
        raise UploadValidationError("O conteúdo precisa estar em formato binário.")

    filename = filename.replace("\\", "/").split("/")[-1]

    if filename in {"", ".", ".."}:
        raise UploadValidationError("Nome de arquivo inválido.")

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise UploadValidationError("Formato não permitido. Use CSV, XLSX ou JSON.")

    if not content:
        raise UploadValidationError("O arquivo está vazio.")

    if len(content) > MAX_UPLOAD_BYTES:
        raise UploadValidationError("O arquivo não pode ultrapassar 10 MB.")

    return filename


def safe_filename(filename: str) -> str:
    name = Path(filename).stem

    name = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        name,
    )

    name = name.strip("_")[:60]

    return name or "dataset"


def process_upload(
    filename: str,
    content: bytes,
    *,
    repository: ExecutionRepository | None = None,
    upload_dir: Path | None = None,
) -> dict:
    original_name = validate_upload(filename, content)

    if repository is None:
        repository = ExecutionRepository()

    destination = (
        Path(upload_dir) if upload_dir is not None else settings.raw_dir / "uploads"
    )

    destination.mkdir(
        parents=True,
        exist_ok=True,
    )

    execution_id = str(uuid4())

    base_name = safe_filename(original_name)
    extension = Path(original_name).suffix.lower()

    input_path = destination / (f"{base_name}_{execution_id}{extension}")

    repository.start(
        execution_id,
        str(input_path),
    )

    started = perf_counter()

    try:
        input_path.write_bytes(content)

        result = run_pipeline(
            file_path=input_path,
            execution_id=execution_id,
        )

    except Exception as exc:
        duration = perf_counter() - started

        try:
            repository.finish(
                execution_id,
                status="FAILED",
                duration=duration,
                error=str(exc),
            )
        finally:
            input_path.unlink(missing_ok=True)

        raise

    duration = perf_counter() - started

    repository.finish(
        execution_id,
        status="SUCCESS",
        duration=duration,
        result=result,
    )

    return {
        **result,
        "execution_id": execution_id,
        "original_filename": original_name,
        "duration_seconds": duration,
        "status": "SUCCESS",
    }
