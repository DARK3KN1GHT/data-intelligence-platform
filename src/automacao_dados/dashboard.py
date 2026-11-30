from pathlib import Path

import pandas as pd
import streamlit as st

from automacao_dados.config import settings
from automacao_dados.dashboard_metrics import (
    calculate_metrics,
    daily_activity,
    filter_history,
    prepare_history,
    status_distribution,
)
from automacao_dados.history import ExecutionRepository

st.set_page_config(
    page_title="Data Intelligence | Operations",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1500px;
        }

        div[data-testid="stMetric"] {
            background: rgba(100, 116, 139, 0.08);
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 14px;
            padding: 18px;
        }

        div[data-testid="stMetricLabel"] {
            font-size: 0.9rem;
        }

        h1, h2, h3 {
            letter-spacing: -0.025em;
        }

        section[data-testid="stSidebar"] {
            border-right: 1px solid rgba(148, 163, 184, 0.12);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_number(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def format_duration(value: float | None) -> str:
    if value is None:
        return "—"

    return f"{value:.3f} s"


@st.cache_data(ttl=30, show_spinner=False)
def load_history() -> pd.DataFrame:
    repository = ExecutionRepository()
    records = repository.list_recent(limit=10000)
    return prepare_history(records)


def render_sidebar(df: pd.DataFrame) -> dict:
    with st.sidebar:
        st.title("Data Intelligence")
        st.caption("Operations Console · v0.4.0")

        st.divider()
        st.subheader("Filtros")

        status = st.selectbox(
            "Status da execução",
            ["Todos", "SUCCESS", "FAILED", "RUNNING"],
        )

        query = st.text_input(
            "Buscar arquivo ou UUID",
            placeholder="Ex.: vendas.csv",
        )

        use_period = st.toggle(
            "Filtrar por período",
            value=False,
        )

        start_date = None
        end_date = None

        valid_dates = df["local_date"].dropna()

        if use_period and not valid_dates.empty:
            minimum = valid_dates.min()
            maximum = valid_dates.max()

            start_date = st.date_input(
                "Data inicial",
                value=minimum,
            )

            end_date = st.date_input(
                "Data final",
                value=maximum,
            )

            if start_date > end_date:
                st.warning("A data inicial deve ser anterior à final.")

        st.divider()

        if st.button(
            "Atualizar histórico",
            use_container_width=True,
        ):
            load_history.clear()
            st.rerun()

        st.caption("Banco: SQLite")
        st.caption("Horário: America/Sao_Paulo")

    return {
        "status": status,
        "query": query,
        "start_date": start_date,
        "end_date": end_date,
    }


def render_metrics(df: pd.DataFrame) -> None:
    metrics = calculate_metrics(df)

    columns = st.columns(5)

    columns[0].metric(
        "Execuções",
        format_number(metrics["total"]),
    )

    columns[1].metric(
        "Taxa de sucesso",
        f"{metrics['success_rate']:.1f}%",
    )

    columns[2].metric(
        "Falhas",
        format_number(metrics["failed"]),
    )

    columns[3].metric(
        "Registros processados",
        format_number(metrics["processed_records"]),
    )

    columns[4].metric(
        "Duração média",
        format_duration(metrics["average_duration"]),
    )


def render_overview(df: pd.DataFrame) -> None:
    st.subheader("Visão operacional")
    st.caption("Indicadores referentes aos filtros selecionados.")

    render_metrics(df)

    st.markdown("### Atividade e distribuição")

    left, right = st.columns(2)

    activity = daily_activity(df)
    distribution = status_distribution(df)

    with left:
        st.markdown("**Execuções por dia**")

        if activity.empty:
            st.info("Sem atividade para o período selecionado.")
        else:
            st.line_chart(
                activity,
                x="data",
                y="execucoes",
                height=320,
            )

    with right:
        st.markdown("**Distribuição por status**")

        st.bar_chart(
            distribution,
            x="status",
            y="quantidade",
            height=320,
        )

    st.markdown("### Saúde operacional")

    metrics = calculate_metrics(df)

    if metrics["failed"] > 0:
        st.warning(
            f"{metrics['failed']} execução(ões) com falha nos dados selecionados."
        )
    elif metrics["total"] > 0:
        st.success("Nenhuma falha registrada neste filtro.")

    if metrics["running"] > 0:
        st.info(f"{metrics['running']} execução(ões) ainda marcadas como RUNNING.")

    st.caption(
        "Execuções RUNNING podem incluir processos interrompidos. "
        "A reconciliação automática desses estados está no roadmap."
    )


def render_history(df: pd.DataFrame) -> None:
    st.subheader("Histórico de execuções")

    if df.empty:
        st.info("Nenhuma execução corresponde aos filtros.")
        return

    table_columns = [
        "started_at",
        "id",
        "status",
        "input_file",
        "records_processed",
        "revenue",
        "anomalies",
        "duration_seconds",
    ]

    table = df[table_columns].copy()

    table["started_at"] = (
        table["started_at"]
        .dt.tz_convert("America/Sao_Paulo")
        .dt.strftime("%d/%m/%Y %H:%M:%S")
    )

    table = table.rename(
        columns={
            "started_at": "Início",
            "id": "ID da execução",
            "status": "Status",
            "input_file": "Arquivo",
            "records_processed": "Registros",
            "revenue": "Faturamento",
            "anomalies": "Anomalias",
            "duration_seconds": "Duração (s)",
        }
    )

    st.dataframe(
        table,
        use_container_width=True,
        hide_index=True,
    )

    csv_data = table.to_csv(
        index=False,
        sep=";",
        decimal=",",
    ).encode("utf-8-sig")

    st.download_button(
        "Exportar histórico filtrado",
        data=csv_data,
        file_name="historico_execucoes.csv",
        mime="text/csv",
    )

    st.divider()
    st.subheader("Inspecionar execução")

    identifiers = df["id"].dropna().astype(str).tolist()

    if not identifiers:
        st.info("Não há IDs de execução disponíveis.")
        return

    selected = st.selectbox(
        "Execução",
        identifiers,
        format_func=lambda value: value[:8] + "…",
    )

    execution = df.loc[df["id"] == selected].iloc[0]

    left, right = st.columns(2)

    with left:
        st.write("**Identificador completo**")
        st.code(str(execution["id"]))

        st.write("**Arquivo de origem**")
        st.code(str(execution["input_file"]))

    with right:
        st.write("**Status:**", execution["status"])
        st.write(
            "**Registros:**",
            execution["records_processed"],
        )
        st.write(
            "**Duração:**",
            format_duration(
                execution["duration_seconds"]
                if pd.notna(execution["duration_seconds"])
                else None
            ),
        )

    error = execution["error_message"]

    if pd.notna(error) and str(error).strip():
        st.error(str(error))


def render_reports(df: pd.DataFrame) -> None:
    st.subheader("Central de relatórios")
    st.caption("Relatórios Excel gerados em execuções bem-sucedidas.")

    if df.empty:
        st.info("Nenhuma execução corresponde aos filtros.")
        return

    successful = df.loc[df["status"] == "SUCCESS"].copy()

    if successful.empty:
        st.info("Não há relatórios disponíveis neste filtro.")
        return

    available = 0

    for _, execution in successful.iterrows():
        report_value = execution["report_file"]

        if pd.isna(report_value) or not str(report_value).strip():
            continue

        report_path = Path(str(report_value))

        if not report_path.is_file():
            continue

        if report_path.suffix.lower() != ".xlsx":
            continue

        available += 1

        with st.container(border=True):
            left, right = st.columns([3, 1])

            with left:
                st.markdown(f"**{report_path.name}**")
                st.caption(
                    f"Origem: {execution['input_file']} "
                    f"· ID: {str(execution['id'])[:8]}"
                )

            with right:
                st.download_button(
                    "Baixar Excel",
                    data=report_path.read_bytes(),
                    file_name=report_path.name,
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    ),
                    key=f"download-{execution['id']}",
                    use_container_width=True,
                )

    if available == 0:
        st.info(
            "Nenhum arquivo Excel foi localizado no disco. "
            "O histórico permanece registrado no SQLite."
        )


def main() -> None:
    apply_styles()

    st.title("Operations Dashboard")
    st.caption("Data Intelligence Platform · Monitoramento de pipelines")

    try:
        history = load_history()
    except Exception as exc:
        st.error(f"Falha ao consultar o histórico: {exc}")
        st.stop()

    if history.empty:
        st.info(
            "Ainda não há execuções registradas. Execute um pipeline pelo terminal."
        )
        st.code("automacao-dados run --input data/raw/vendas.csv")
        st.stop()

    filters = render_sidebar(history)

    if (
        filters["start_date"] is not None
        and filters["end_date"] is not None
        and filters["start_date"] > filters["end_date"]
    ):
        st.error("Corrija o intervalo de datas na barra lateral.")
        st.stop()

    filtered = filter_history(
        history,
        status=filters["status"],
        query=filters["query"],
        start_date=filters["start_date"],
        end_date=filters["end_date"],
    )

    tab_overview, tab_history, tab_reports = st.tabs(
        [
            "Visão geral",
            "Execuções",
            "Relatórios",
        ]
    )

    with tab_overview:
        render_overview(filtered)

    with tab_history:
        render_history(filtered)

    with tab_reports:
        render_reports(filtered)

    st.divider()
    st.caption(
        f"{len(filtered)} de {len(history)} execuções exibidas · "
        f"Diretório padrão de relatórios: {settings.reports_dir}"
    )


if __name__ == "__main__":
    main()
