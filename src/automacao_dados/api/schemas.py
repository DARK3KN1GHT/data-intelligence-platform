"""Contratos de entrada e saída HTTP para a API."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str = "data-intelligence-api"
    version: str = "0.8.0"


class ExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    input_file: str
    status: Literal["RUNNING", "SUCCESS", "FAILED"]
    started_at: datetime
    finished_at: datetime | None = None
    duration_seconds: float | None = None
    records_processed: int | None = None
    revenue: float | None = None
    anomalies: int | None = None
    report_file: str | None = None
    error_message: str | None = None


class ExecutionListResponse(BaseModel):
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
    items: list[ExecutionResponse]


class ProcessingResponse(BaseModel):
    execution_id: str
    status: Literal["SUCCESS"] = "SUCCESS"
    original_filename: str
    total_registros: int = Field(ge=0)
    total_anomalias: int = Field(ge=0)
    duration_seconds: float = Field(ge=0)
    indicadores: dict
    report_download_url: str


class SummaryResponse(BaseModel):
    total: int = Field(ge=0)
    success: int = Field(ge=0)
    failed: int = Field(ge=0)
    running: int = Field(ge=0)
    processed_records: int = Field(ge=0)
    revenue: float = 0.0
    success_rate: float = Field(ge=0, le=100)
