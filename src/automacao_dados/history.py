"""Persistência, paginação e indicadores operacionais no SQLite."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from automacao_dados.config import settings


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def to_native_int(value: object) -> int | None:
    return None if value is None else int(value)


def to_native_float(value: object) -> float | None:
    return None if value is None else float(value)


def normalize_record(record: sqlite3.Row) -> dict:
    """Aceita registros históricos contendo inteiros NumPy como BLOB."""
    data = dict(record)
    for column in ("records_processed", "anomalies"):
        value = data[column]
        if isinstance(value, bytes):
            data[column] = int.from_bytes(value, "little", signed=True)
    revenue = data["revenue"]
    if isinstance(revenue, bytes):
        data["revenue"] = (
            float(int.from_bytes(revenue, "little", signed=True))
            if len(revenue) == 8
            else None
        )
    return data


class ExecutionRepository:
    def __init__(self, database: Path | None = None):
        self.database = database or (settings.data_dir / "executions.sqlite3")
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS executions (
                    id TEXT PRIMARY KEY,
                    input_file TEXT NOT NULL,
                    status TEXT NOT NULL
                        CHECK(status IN ('RUNNING', 'SUCCESS', 'FAILED')),
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    duration_seconds REAL,
                    records_processed INTEGER,
                    revenue REAL,
                    anomalies INTEGER,
                    report_file TEXT,
                    error_message TEXT
                )
                """
            )

    def start(self, execution_id: str, input_file: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO executions (id, input_file, status, started_at)
                VALUES (?, ?, 'RUNNING', ?)
                """,
                (execution_id, input_file, utc_now()),
            )

    def finish(
        self,
        execution_id: str,
        *,
        status: str,
        duration: float,
        result: dict | None = None,
        error: str | None = None,
    ) -> None:
        if status not in {"SUCCESS", "FAILED"}:
            raise ValueError(f"Status final inválido: {status}")
        result = result or {}
        indicators = result.get("indicadores", {})
        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE executions
                SET status = ?, finished_at = ?, duration_seconds = ?,
                    records_processed = ?, revenue = ?, anomalies = ?,
                    report_file = ?, error_message = ?
                WHERE id = ? AND status = 'RUNNING'
                """,
                (
                    status,
                    utc_now(),
                    float(duration),
                    to_native_int(result.get("total_registros")),
                    to_native_float(indicators.get("faturamento_total")),
                    to_native_int(result.get("total_anomalias")),
                    result.get("arquivo_relatorio"),
                    error,
                    execution_id,
                ),
            )
            if cursor.rowcount != 1:
                raise ValueError(f"Execução inexistente ou finalizada: {execution_id}")

    def list_recent(self, limit: int = 10) -> list[dict]:
        if limit < 1:
            raise ValueError("O limite deve ser maior que zero.")
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM executions ORDER BY started_at DESC, rowid DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [normalize_record(row) for row in rows]

    def get(self, execution_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM executions WHERE id = ?", (execution_id,)
            ).fetchone()
        return normalize_record(row) if row is not None else None

    def list_page(
        self,
        *,
        limit: int = 20,
        offset: int = 0,
        status: str | None = None,
    ) -> tuple[list[dict], int]:
        if not 1 <= limit <= 100:
            raise ValueError("O limite deve estar entre 1 e 100.")
        if offset < 0:
            raise ValueError("O deslocamento não pode ser negativo.")
        if status is not None and status not in {"RUNNING", "SUCCESS", "FAILED"}:
            raise ValueError("Status inválido.")
        where = "WHERE status = ?" if status else ""
        params = (status,) if status else ()
        with self._connect() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) FROM executions {where}", params
            ).fetchone()[0]
            rows = conn.execute(
                f"""SELECT * FROM executions {where}
                    ORDER BY started_at DESC, rowid DESC LIMIT ? OFFSET ?""",
                (*params, limit, offset),
            ).fetchall()
        return [normalize_record(row) for row in rows], int(total)

    def summary(self) -> dict:
        """Calcula indicadores agregados sem carregar todo o histórico."""
        with self._connect() as conn:
            counts = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN status='SUCCESS' THEN 1 ELSE 0 END) AS success,
                    SUM(CASE WHEN status='FAILED' THEN 1 ELSE 0 END) AS failed,
                    SUM(CASE WHEN status='RUNNING' THEN 1 ELSE 0 END) AS running,
                    COALESCE(SUM(records_processed), 0) AS processed_records
                FROM executions
                """
            ).fetchone()
            # revenue histórico pode conter inteiros NumPy serializados em BLOB.
            # Normalizar registros concluídos evita somatórios SQL incorretos.
            revenue_rows = conn.execute(
                "SELECT revenue FROM executions WHERE status='SUCCESS'"
            ).fetchall()
        revenue = 0.0
        for row in revenue_rows:
            value = row[0]
            if isinstance(value, bytes):
                value = (
                    float(int.from_bytes(value, "little", signed=True))
                    if len(value) == 8
                    else 0.0
                )
            if value is not None:
                revenue += float(value)
        total = int(counts["total"])
        success = int(counts["success"] or 0)
        failed = int(counts["failed"] or 0)
        running = int(counts["running"] or 0)
        finished = success + failed
        return {
            "total": total,
            "success": success,
            "failed": failed,
            "running": running,
            "processed_records": int(counts["processed_records"] or 0),
            "revenue": revenue,
            "success_rate": round(success / finished * 100, 2) if finished else 0.0,
        }
