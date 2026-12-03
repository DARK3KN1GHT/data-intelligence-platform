"""API REST v0.7.0: autenticação opcional, auditoria e relatórios."""

import json
import logging
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse

from automacao_dados.api.schemas import (
    ExecutionListResponse,
    ExecutionResponse,
    HealthResponse,
    ProcessingResponse,
    SummaryResponse,
)
from automacao_dados.api.security import require_api_key
from automacao_dados.config import settings
from automacao_dados.exceptions import AutomationError
from automacao_dados.history import ExecutionRepository
from automacao_dados.upload_service import (
    MAX_UPLOAD_BYTES,
    UploadValidationError,
    process_upload,
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Data Intelligence API",
    description="Processamento, auditoria e relatórios. Chave X-API-Key quando configurada.",
    version="0.7.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.middleware("http")
async def request_identifier(request: Request, call_next):
    """Adiciona um identificador único para correlacionar requisições."""
    request_id = str(uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def get_repository() -> ExecutionRepository:
    return ExecutionRepository()


RepositoryDependency = Annotated[ExecutionRepository, Depends(get_repository)]
AuthDependency = Annotated[None, Depends(require_api_key)]


@app.get("/api/v1/health", response_model=HealthResponse, tags=["Sistema"])
def health() -> HealthResponse:
    return HealthResponse()


@app.get(
    "/api/v1/summary",
    response_model=SummaryResponse,
    tags=["Indicadores"],
)
def summary(repository: RepositoryDependency, auth: AuthDependency) -> SummaryResponse:
    return SummaryResponse(**repository.summary())


@app.get(
    "/api/v1/executions",
    response_model=ExecutionListResponse,
    tags=["Execuções"],
)
def list_executions(
    repository: RepositoryDependency,
    auth: AuthDependency,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    status: Literal["RUNNING", "SUCCESS", "FAILED"] | None = None,
) -> ExecutionListResponse:
    rows, total = repository.list_page(limit=limit, offset=offset, status=status)
    return ExecutionListResponse(total=total, limit=limit, offset=offset, items=rows)


@app.get(
    "/api/v1/executions/{execution_id}",
    response_model=ExecutionResponse,
    tags=["Execuções"],
)
def get_execution(
    execution_id: str, repository: RepositoryDependency, auth: AuthDependency
) -> dict:
    row = repository.get(execution_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Execução não encontrada.")
    return row


@app.post(
    "/api/v1/process",
    response_model=ProcessingResponse,
    status_code=201,
    tags=["Processamento"],
)
async def process_file(
    file: Annotated[UploadFile, File(description="CSV, XLSX ou JSON, até 10 MB")],
    repository: RepositoryDependency,
    auth: AuthDependency,
) -> ProcessingResponse:
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    filename = file.filename or ""
    try:
        result = process_upload(filename, content, repository=repository)
    except UploadValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (AutomationError, ValueError, OSError) as exc:
        logger.info("Arquivo rejeitado: %s", exc)
        raise HTTPException(
            status_code=422,
            detail="Arquivo não pôde ser processado. Verifique conteúdo e colunas.",
        ) from exc
    except Exception as exc:
        logger.exception("Erro inesperado ao processar upload")
        raise HTTPException(
            status_code=500, detail="Erro interno ao processar arquivo."
        ) from exc
    return ProcessingResponse(
        execution_id=result["execution_id"],
        original_filename=result["original_filename"],
        total_registros=result["total_registros"],
        total_anomalias=result["total_anomalias"],
        duration_seconds=result["duration_seconds"],
        indicadores=json.loads(
            json.dumps(
                result["indicadores"],
                default=lambda value: (
                    value.item() if hasattr(value, "item") else str(value)
                ),
            )
        ),
        report_download_url=f"/api/v1/executions/{result['execution_id']}/report",
    )


@app.get("/api/v1/executions/{execution_id}/report", tags=["Relatórios"])
def download_report(
    execution_id: str, repository: RepositoryDependency, auth: AuthDependency
) -> FileResponse:
    row = repository.get(execution_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Execução não encontrada.")
    if row["status"] != "SUCCESS" or not row["report_file"]:
        raise HTTPException(status_code=404, detail="Relatório não disponível.")
    report_dir = settings.reports_dir.resolve()
    path = Path(row["report_file"]).resolve()
    if path.suffix.lower() != ".xlsx" or not path.is_relative_to(report_dir):
        raise HTTPException(status_code=404, detail="Relatório não disponível.")
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Arquivo não encontrado.")
    return FileResponse(
        path,
        filename=path.name,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
