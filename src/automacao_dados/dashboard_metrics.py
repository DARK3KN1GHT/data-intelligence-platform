from datetime import date

import pandas as pd

TIMEZONE = "America/Sao_Paulo"

COLUMNS = [
    "id",
    "input_file",
    "status",
    "started_at",
    "finished_at",
    "duration_seconds",
    "records_processed",
    "revenue",
    "anomalies",
    "report_file",
    "error_message",
]


def prepare_history(records: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame.from_records(records, columns=COLUMNS)

    if df.empty:
        df["local_date"] = pd.Series(dtype="object")
        return df

    for column in ("started_at", "finished_at"):
        df[column] = pd.to_datetime(
            df[column],
            errors="coerce",
            utc=True,
        )

    for column in (
        "duration_seconds",
        "records_processed",
        "revenue",
        "anomalies",
    ):
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df["local_date"] = df["started_at"].dt.tz_convert(TIMEZONE).dt.date

    return df.sort_values(
        "started_at",
        ascending=False,
        na_position="last",
    ).reset_index(drop=True)


def filter_history(
    df: pd.DataFrame,
    *,
    status: str = "Todos",
    query: str = "",
    start_date: date | None = None,
    end_date: date | None = None,
) -> pd.DataFrame:
    filtered = df.copy()

    if filtered.empty:
        return filtered

    if status != "Todos":
        filtered = filtered.loc[filtered["status"] == status]

    query = query.strip()

    if query:
        input_match = (
            filtered["input_file"]
            .fillna("")
            .astype(str)
            .str.contains(
                query,
                case=False,
                regex=False,
            )
        )

        id_match = (
            filtered["id"]
            .fillna("")
            .astype(str)
            .str.contains(
                query,
                case=False,
                regex=False,
            )
        )

        filtered = filtered.loc[input_match | id_match]

    if start_date is not None:
        filtered = filtered.loc[
            filtered["local_date"].notna() & (filtered["local_date"] >= start_date)
        ]

    if end_date is not None:
        filtered = filtered.loc[
            filtered["local_date"].notna() & (filtered["local_date"] <= end_date)
        ]

    return filtered.reset_index(drop=True)


def calculate_metrics(df: pd.DataFrame) -> dict:
    if df.empty:
        return {
            "total": 0,
            "success": 0,
            "failed": 0,
            "running": 0,
            "success_rate": 0.0,
            "average_duration": None,
            "processed_records": 0,
        }

    success = int((df["status"] == "SUCCESS").sum())
    failed = int((df["status"] == "FAILED").sum())
    running = int((df["status"] == "RUNNING").sum())

    completed = success + failed
    success_rate = round(success / completed * 100, 1) if completed else 0.0

    durations = df.loc[
        df["status"].isin(("SUCCESS", "FAILED")),
        "duration_seconds",
    ].dropna()

    average_duration = float(durations.mean()) if not durations.empty else None

    processed_records = int(
        df.loc[
            df["status"] == "SUCCESS",
            "records_processed",
        ]
        .fillna(0)
        .sum()
    )

    return {
        "total": len(df),
        "success": success,
        "failed": failed,
        "running": running,
        "success_rate": success_rate,
        "average_duration": average_duration,
        "processed_records": processed_records,
    }


def daily_activity(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["data", "execucoes"])

    valid = df.dropna(subset=["local_date"])

    if valid.empty:
        return pd.DataFrame(columns=["data", "execucoes"])

    result = (
        valid.groupby("local_date")
        .size()
        .reset_index(name="execucoes")
        .rename(columns={"local_date": "data"})
    )

    result["data"] = pd.to_datetime(result["data"])

    return result.sort_values("data").reset_index(drop=True)


def status_distribution(df: pd.DataFrame) -> pd.DataFrame:
    statuses = ["SUCCESS", "FAILED", "RUNNING"]

    if df.empty:
        counts = pd.Series(dtype="int64")
    else:
        counts = df["status"].value_counts()

    return pd.DataFrame(
        {
            "status": statuses,
            "quantidade": [int(counts.get(status, 0)) for status in statuses],
        }
    )
