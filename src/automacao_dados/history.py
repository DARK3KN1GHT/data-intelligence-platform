"""Persistência e consulta do histórico de execuções no SQLite."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from automacao_dados.config import settings


def utc_now() -> str:
    """Retorna a data e hora atual em UTC."""
    return datetime.now(UTC).isoformat()


def to_native_int(value: object) -> int | None:
    """Converte inteiros de Pandas/NumPy para int do Python."""
    if value is None:
        return None

    return int(value)


def to_native_float(value: object) -> float | None:
    """Converte números de Pandas/NumPy para float do Python."""
    if value is None:
        return None

    return float(value)


def normalize_record(record: sqlite3.Row) -> dict:
    """Normaliza os tipos retornados pelo SQLite."""
    data = dict(record)

    for column in ("records_processed", "anomalies"):
        value = data[column]

        if isinstance(value, bytes):
            data[column] = int.from_bytes(
                value,
                byteorder="little",
                signed=True,
            )

    revenue = data["revenue"]

    if isinstance(revenue, bytes):
        # Compatibilidade com registros antigos gravados
        # com inteiros NumPy como SQLite BLOB.
        if len(revenue) == 8:
            data["revenue"] = float(
                int.from_bytes(
                    revenue,
                    byteorder="little",
                    signed=True,
                )
            )
        else:
            data["revenue"] = None

    return data


class ExecutionRepository:
    """Gerencia registros de execução no banco SQLite."""

    def __init__(self, database: Path | None = None):
        self.database = database or (settings.data_dir / "executions.sqlite3")

        self.database.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        """Abre uma conexão com retorno de linhas nomeadas."""
        connection = sqlite3.connect(
            self.database,
            timeout=10,
        )

        connection.row_factory = sqlite3.Row

        return connection

    def _initialize(self) -> None:
        """Cria a tabela caso ainda não exista."""
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS executions (
                    id TEXT PRIMARY KEY,
                    input_file TEXT NOT NULL,
                    status TEXT NOT NULL
                        CHECK (
                            status IN (
                                'RUNNING',
                                'SUCCESS',
                                'FAILED'
                            )
                        ),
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

    def start(
        self,
        execution_id: str,
        input_file: str,
    ) -> None:
        """Registra uma execução em andamento."""
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO executions (
                    id,
                    input_file,
                    status,
                    started_at
                )
                VALUES (?, ?, 'RUNNING', ?)
                """,
                (
                    execution_id,
                    input_file,
                    utc_now(),
                ),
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
        """Finaliza uma execução com sucesso ou falha."""
        if status not in {"SUCCESS", "FAILED"}:
            raise ValueError(f"Status final inválido: {status}")

        result = result or {}

        indicators = result.get("indicadores", {})

        records_processed = to_native_int(result.get("total_registros"))

        revenue = to_native_float(indicators.get("faturamento_total"))

        anomalies = to_native_int(result.get("total_anomalias"))

        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE executions
                SET
                    status = ?,
                    finished_at = ?,
                    duration_seconds = ?,
                    records_processed = ?,
                    revenue = ?,
                    anomalies = ?,
                    report_file = ?,
                    error_message = ?
                WHERE id = ?
                    AND status = 'RUNNING'
                """,
                (
                    status,
                    utc_now(),
                    float(duration),
                    records_processed,
                    revenue,
                    anomalies,
                    result.get("arquivo_relatorio"),
                    error,
                    execution_id,
                ),
            )

            if cursor.rowcount != 1:
                raise ValueError(f"Execução inexistente ou finalizada: {execution_id}")

    def list_recent(self, limit: int = 10) -> list[dict]:
        """Retorna as execuções mais recentes."""
        if limit < 1:
            raise ValueError("O limite deve ser maior que zero.")

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM executions
                ORDER BY started_at DESC, rowid DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [normalize_record(row) for row in rows]

    def get(self, execution_id: str) -> dict | None:
        """Consulta uma execução pelo identificador."""
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM executions
                WHERE id = ?
                """,
                (execution_id,),
            ).fetchone()

        if row is None:
            return None

        return normalize_record(row)

    def list_page(
        self,
        *,
        limit: int = 20,
        offset: int = 0,
        status: str | None = None,
    ) -> tuple[list[dict], int]:
        """Consulta uma página de execuções com filtro."""
        if not 1 <= limit <= 100:
            raise ValueError("O limite deve estar entre 1 e 100.")

        if offset < 0:
            raise ValueError("O deslocamento não pode ser negativo.")

        if status is not None and status not in {
            "RUNNING",
            "SUCCESS",
            "FAILED",
        }:
            raise ValueError("Status inválido.")

        where = "WHERE status = ?" if status else ""

        params = (status,) if status else ()

        with self._connect() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) FROM executions {where}",
                params,
            ).fetchone()[0]

            rows = conn.execute(
                f"""
                SELECT *
                FROM executions
                {where}
                ORDER BY started_at DESC, rowid DESC
                LIMIT ? OFFSET ?
                """,
                (*params, limit, offset),
            ).fetchall()

        records = [normalize_record(row) for row in rows]

        return records, int(total)
