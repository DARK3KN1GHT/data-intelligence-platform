from datetime import date

from automacao_dados.dashboard_metrics import (
    calculate_metrics,
    daily_activity,
    filter_history,
    prepare_history,
    status_distribution,
)


def sample_records():
    return [
        {
            "id": "exec-001",
            "input_file": "vendas.csv",
            "status": "SUCCESS",
            "started_at": "2026-11-23T20:00:00+00:00",
            "finished_at": "2026-11-23T20:00:01+00:00",
            "duration_seconds": 0.2,
            "records_processed": 5,
            "revenue": 11150.0,
            "anomalies": 0,
            "report_file": "report.xlsx",
            "error_message": None,
        },
        {
            "id": "exec-002",
            "input_file": "dados.json",
            "status": "SUCCESS",
            "started_at": "2026-11-24T20:00:00+00:00",
            "finished_at": "2026-11-24T20:00:01+00:00",
            "duration_seconds": 0.4,
            "records_processed": 3,
            "revenue": 7850.0,
            "anomalies": 0,
            "report_file": "report2.xlsx",
            "error_message": None,
        },
        {
            "id": "exec-003",
            "input_file": "inexistente.csv",
            "status": "FAILED",
            "started_at": "2026-11-24T21:00:00+00:00",
            "finished_at": "2026-11-24T21:00:01+00:00",
            "duration_seconds": 0.1,
            "records_processed": None,
            "revenue": None,
            "anomalies": None,
            "report_file": None,
            "error_message": "Arquivo não encontrado",
        },
    ]


def test_prepare_history_converts_dates():
    df = prepare_history(sample_records())

    assert len(df) == 3
    assert df["local_date"].iloc[0] == date(2026, 11, 24)
    assert str(df["started_at"].dt.tz) == "UTC"


def test_metrics_calculate_success_rate():
    df = prepare_history(sample_records())

    metrics = calculate_metrics(df)

    assert metrics["total"] == 3
    assert metrics["success"] == 2
    assert metrics["failed"] == 1
    assert metrics["success_rate"] == 66.7
    assert metrics["processed_records"] == 8


def test_metrics_exclude_running_from_success_rate():
    records = sample_records()

    records.append(
        {
            "id": "exec-004",
            "input_file": "pendente.csv",
            "status": "RUNNING",
            "started_at": "2026-11-24T22:00:00+00:00",
        }
    )

    df = prepare_history(records)
    metrics = calculate_metrics(df)

    assert metrics["total"] == 4
    assert metrics["running"] == 1
    assert metrics["success_rate"] == 66.7


def test_filter_by_status():
    df = prepare_history(sample_records())

    filtered = filter_history(df, status="FAILED")

    assert len(filtered) == 1
    assert filtered.iloc[0]["id"] == "exec-003"


def test_filter_by_filename_or_id():
    df = prepare_history(sample_records())

    filename_result = filter_history(df, query="VENDAS")
    id_result = filter_history(df, query="exec-002")

    assert len(filename_result) == 1
    assert len(id_result) == 1


def test_filter_by_date_range():
    df = prepare_history(sample_records())

    filtered = filter_history(
        df,
        start_date=date(2026, 11, 24),
        end_date=date(2026, 11, 24),
    )

    assert len(filtered) == 2


def test_daily_activity():
    df = prepare_history(sample_records())

    activity = daily_activity(df)

    assert activity["execucoes"].tolist() == [1, 2]


def test_status_distribution():
    df = prepare_history(sample_records())

    distribution = status_distribution(df)

    assert distribution["quantidade"].tolist() == [2, 1, 0]


def test_empty_history():
    df = prepare_history([])

    metrics = calculate_metrics(df)
    activity = daily_activity(df)
    distribution = status_distribution(df)

    assert metrics["total"] == 0
    assert metrics["average_duration"] is None
    assert activity.empty
    assert distribution["quantidade"].sum() == 0
