from hashlib import sha256
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from automacao_dados.dashboard_extras import (
    STATUS_COLORS,
    DataPreviewError,
    inspect_upload,
    localized_status,
    prepare_recent_activity,
    prepare_status_chart,
)
from automacao_dados.dashboard_metrics import (
    calculate_metrics,
    daily_activity,
    filter_history,
    prepare_history,
    status_distribution,
)
from automacao_dados.history import ExecutionRepository
from automacao_dados.upload_service import (
    UploadValidationError,
    process_upload,
)

TIMEZONE = "America/Sao_Paulo"

st.set_page_config(
    page_title="Data Intelligence | Operations",
    page_icon="📊",
    layout="wide",
)


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            max-width: 1480px;
            padding-top: 1.8rem;
            padding-bottom: 3rem;
        }

        h1, h2, h3 {
            letter-spacing: -0.035em;
        }

        div[data-testid="stMetric"] {
            background: #111d2e;
            border: 1px solid #26354a;
            border-radius: 14px;
            padding: 18px;
            min-height: 122px;
        }

        div[data-testid="stMetricLabel"] {
            font-size: 0.85rem;
        }

        div[data-testid="stMetricValue"] {
            font-weight: 700;
            letter-spacing: -0.04em;
        }

        .di-header {
            padding: 27px 30px;
            margin-bottom: 22px;
            background: linear-gradient(
                115deg,
                #0e2a34,
                #111b2e 80%
            );
            border: 1px solid #234252;
            border-radius: 16px;
        }

        .di-eyebrow {
            color: #2dd4bf;
            text-transform: uppercase;
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.14em;
        }

        .di-header h1 {
            margin: 10px 0 6px;
            color: #f8fafc;
        }

        .di-subtitle {
            color: #94a3b8;
            font-size: 0.92rem;
        }

        section[data-testid="stSidebar"] {
            border-right: 1px solid #243348;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=20, show_spinner=False)
def load_history() -> pd.DataFrame:
    records = ExecutionRepository().list_recent(limit=10000)
    return prepare_history(records)


@st.cache_data(show_spinner=False, max_entries=5)
def inspect_cached(filename: str, content: bytes) -> dict:
    return inspect_upload(filename, content)


def format_number(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def format_currency(value: float) -> str:
    text = f"{value:,.2f}"
    text = text.replace(",", "_").replace(".", ",")
    return "R$ " + text.replace("_", ".")


def render_header() -> None:
    st.markdown(
        """
        <div class="di-header">
            <div class="di-eyebrow">
                DATA INTELLIGENCE PLATFORM / V0.5.0
            </div>
            <h1>Operations Center</h1>
            <div class="di-subtitle">
                Automação de dados, monitoramento
                operacional e relatórios analíticos.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(history: pd.DataFrame) -> dict:
    with st.sidebar:
        st.title("◈ Data Intelligence")
        st.caption("Operations Center · 0.5.0")
        st.divider()

        st.markdown("### Filtros operacionais")

        status = st.selectbox(
            "Status",
            ["Todos", "SUCCESS", "FAILED", "RUNNING"],
            format_func=lambda x: "Todos" if x == "Todos" else localized_status(x),
        )

        query = st.text_input(
            "Buscar arquivo ou ID",
            placeholder="Nome ou UUID...",
        )

        use_period = st.toggle("Filtrar por período")

        start_date = None
        end_date = None

        valid_dates = history["local_date"].dropna()

        if use_period and not valid_dates.empty:
            start_date = st.date_input(
                "Data inicial",
                valid_dates.min(),
            )
            end_date = st.date_input(
                "Data final",
                valid_dates.max(),
            )

        st.divider()

        if st.button("Atualizar histórico", width="stretch"):
            load_history.clear()
            st.rerun()

        st.caption("Banco de dados: SQLite")
        st.caption("Horário: America/Sao_Paulo")

    return {
        "status": status,
        "query": query,
        "start_date": start_date,
        "end_date": end_date,
    }


def render_kpis(history: pd.DataFrame) -> None:
    metrics = calculate_metrics(history)
    cols = st.columns(5, gap="small")

    cols[0].metric(
        "Execuções",
        format_number(metrics["total"]),
    )
    cols[1].metric(
        "Taxa de sucesso",
        f"{metrics['success_rate']:.1f}%",
    )
    cols[2].metric(
        "Falhas",
        format_number(metrics["failed"]),
    )
    cols[3].metric(
        "Registros processados",
        format_number(metrics["processed_records"]),
    )

    duration = metrics["average_duration"]

    cols[4].metric(
        "Duração média",
        f"{duration:.3f} s" if duration is not None else "—",
    )


def render_activity_chart(history: pd.DataFrame) -> None:
    activity = daily_activity(history)

    if activity.empty:
        st.info("Sem execuções neste período.")
        return

    chart = (
        alt.Chart(activity)
        .mark_bar(
            color="#14B8A6",
            cornerRadiusTopLeft=5,
            cornerRadiusTopRight=5,
        )
        .encode(
            x=alt.X(
                "data:T",
                title="Data da execução",
                axis=alt.Axis(format="%d/%m", labelAngle=0),
            ),
            y=alt.Y(
                "execucoes:Q",
                title="Execuções",
                axis=alt.Axis(tickMinStep=1),
            ),
            tooltip=[
                alt.Tooltip("data:T", title="Data", format="%d/%m/%Y"),
                alt.Tooltip("execucoes:Q", title="Execuções"),
            ],
        )
        .properties(height=285)
    )

    st.altair_chart(chart, width="stretch")


def render_status_chart(history: pd.DataFrame) -> None:
    distribution = prepare_status_chart(status_distribution(history))

    if distribution.empty:
        st.info("Sem status para apresentar.")
        return

    chart = (
        alt.Chart(distribution)
        .mark_bar(cornerRadiusEnd=5)
        .encode(
            y=alt.Y(
                "status_label:N",
                sort=["Concluído", "Falhou", "Em andamento"],
                title=None,
            ),
            x=alt.X(
                "quantidade:Q",
                title="Quantidade de execuções",
                axis=alt.Axis(tickMinStep=1),
            ),
            color=alt.Color(
                "status:N",
                scale=alt.Scale(
                    domain=list(STATUS_COLORS),
                    range=list(STATUS_COLORS.values()),
                ),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("status_label:N", title="Status"),
                alt.Tooltip("quantidade:Q", title="Execuções"),
            ],
        )
        .properties(height=285)
    )

    st.altair_chart(chart, width="stretch")


def render_overview(history: pd.DataFrame) -> None:
    st.subheader("Visão operacional")
    st.caption("Resultados das execuções selecionadas.")

    render_kpis(history)

    st.write("")

    left, right = st.columns(2, gap="large")

    with left:
        with st.container(border=True):
            st.markdown("#### Volume de execuções")
            st.caption("Quantidade de processamentos por dia")
            render_activity_chart(history)

    with right:
        with st.container(border=True):
            st.markdown("#### Distribuição por status")
            st.caption("Concluídas, falhas e em andamento")
            render_status_chart(history)

    metrics = calculate_metrics(history)

    st.markdown("### Saúde da operação")

    if metrics["failed"]:
        st.warning(
            f"{metrics['failed']} execução(ões) com falha no filtro selecionado."
        )
    elif metrics["total"]:
        st.success("Nenhuma falha no filtro selecionado.")
    else:
        st.info("Nenhuma execução encontrada.")

    if metrics["running"]:
        st.info(f"{metrics['running']} execução(ões) em andamento.")

    st.markdown("### Atividades recentes")

    recent = prepare_recent_activity(history, limit=10)

    if recent.empty:
        st.caption("Ainda não existem atividades.")
    else:
        st.dataframe(
            recent,
            hide_index=True,
            width="stretch",
            column_config={"Duração (s)": st.column_config.NumberColumn(format="%.3f")},
        )


def render_upload() -> None:
    st.subheader("Processar dados")
    st.caption(
        "Envie uma base de vendas e analise sua estrutura antes de executar o pipeline."
    )

    left, right = st.columns([2, 1], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("#### 01 · Importar arquivo")

            uploaded = st.file_uploader(
                "CSV, Excel ou JSON",
                type=["csv", "xlsx", "json"],
                max_upload_size=10,
                help="Tamanho máximo: 10 MB.",
            )

            info = None
            content = None
            upload_key = None

            if uploaded is not None:
                content = uploaded.getvalue()
                upload_key = sha256(content).hexdigest()

                if st.session_state.get("upload_key") != upload_key:
                    st.session_state.pop("upload_result", None)
                    st.session_state["upload_key"] = upload_key

                try:
                    info = inspect_cached(uploaded.name, content)
                    st.success("Arquivo lido com sucesso.")

                except (UploadValidationError, DataPreviewError) as exc:
                    st.error(f"Arquivo inválido: {exc}")

            else:
                st.session_state.pop("upload_result", None)
                st.session_state.pop("upload_key", None)

            invalid_schema = bool(info and info["missing_columns"])

            if invalid_schema:
                st.error(
                    "Colunas obrigatórias ausentes: "
                    + ", ".join(info["missing_columns"])
                )

            process_clicked = st.button(
                "Executar processamento",
                type="primary",
                disabled=info is None or invalid_schema,
                width="stretch",
            )

    with right:
        with st.container(border=True):
            st.markdown("#### 02 · Requisitos")

            st.write("**Formatos:** CSV, XLSX, JSON")
            st.write("**Tamanho máximo:** 10 MB")
            st.write("**Saída:** relatório Excel")
            st.write("**Histórico:** SQLite")

            st.caption(
                "As colunas obrigatórias são: id, produto, "
                "categoria, quantidade e preco_unitario."
            )

    if info is not None:
        st.markdown("### Pré-visualização dos dados")

        columns = st.columns(3)

        columns[0].metric("Linhas", format_number(info["rows"]))
        columns[1].metric("Colunas", info["columns"])
        columns[2].metric("Formato", info["format"])

        with st.expander(
            "Mostrar as primeiras dez linhas",
            expanded=True,
        ):
            st.dataframe(
                info["preview"],
                hide_index=True,
                width="stretch",
            )

        with st.expander("Estrutura do arquivo"):
            st.write("**Colunas encontradas:**")
            st.code(", ".join(info["column_names"]))

    if process_clicked and info is not None and content is not None:
        st.session_state.pop("upload_result", None)

        try:
            with st.spinner("Executando pipeline..."):
                result = process_upload(
                    filename=uploaded.name,
                    content=content,
                )

            st.session_state["upload_result"] = result
            load_history.clear()

        except Exception as exc:
            st.error(f"Falha no processamento: {exc}")
            st.info("Consulte o histórico e os logs para investigar a execução.")

    st.divider()
    st.markdown("### Resultado do processamento")

    result = st.session_state.get("upload_result")

    if not result:
        st.info("O resultado aparecerá aqui após o processamento.")
        return

    st.success("Processamento concluído com sucesso.")

    indicators = result["indicadores"]
    columns = st.columns(4)

    columns[0].metric(
        "Registros",
        format_number(result["total_registros"]),
    )
    columns[1].metric(
        "Faturamento",
        format_currency(indicators["faturamento_total"]),
    )
    columns[2].metric(
        "Anomalias",
        result["total_anomalias"],
    )
    columns[3].metric(
        "Duração",
        f"{result['duration_seconds']:.3f} s",
    )

    product = indicators.get("produto_maior_faturamento", {})

    if isinstance(product, dict):
        st.write(
            "**Maior faturamento por produto:**",
            f"{product.get('nome', 'N/D')} — "
            f"{format_currency(product.get('valor', 0))}",
        )

    st.caption(f"Execução: {result['execution_id']}")

    report_path = Path(result["arquivo_relatorio"])

    if report_path.is_file():
        st.download_button(
            "Baixar relatório Excel",
            data=report_path.read_bytes(),
            file_name=report_path.name,
            mime=("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            width="stretch",
        )


def render_history(history: pd.DataFrame) -> None:
    st.subheader("Histórico e auditoria")

    if history.empty:
        st.info("Nenhuma execução encontrada.")
        return

    table = history[
        [
            "started_at",
            "id",
            "status",
            "input_file",
            "records_processed",
            "revenue",
            "anomalies",
            "duration_seconds",
        ]
    ].copy()

    table["started_at"] = (
        table["started_at"].dt.tz_convert(TIMEZONE).dt.strftime("%d/%m/%Y %H:%M:%S")
    )

    table["status"] = table["status"].map(localized_status)

    table = table.rename(
        columns={
            "started_at": "Data",
            "id": "ID",
            "status": "Status",
            "input_file": "Arquivo",
            "records_processed": "Registros",
            "revenue": "Faturamento",
            "anomalies": "Anomalias",
            "duration_seconds": "Duração (s)",
        }
    )

    st.dataframe(table, hide_index=True, width="stretch")

    csv = table.to_csv(
        index=False,
        sep=";",
        decimal=",",
    ).encode("utf-8-sig")

    st.download_button(
        "Exportar histórico CSV",
        data=csv,
        file_name="historico_execucoes.csv",
        mime="text/csv",
    )

    st.markdown("### Inspecionar execução")

    ids = history["id"].dropna().astype(str).tolist()

    if not ids:
        return

    selected = st.selectbox(
        "Identificador",
        ids,
        format_func=lambda value: value[:8] + "…",
    )

    row = history.loc[history["id"] == selected].iloc[0]

    st.write("**UUID:**", row["id"])
    st.write("**Arquivo:**", row["input_file"])
    st.write("**Status:**", localized_status(row["status"]))

    error = row["error_message"]

    if pd.notna(error) and str(error).strip():
        st.error(str(error))


def render_reports(history: pd.DataFrame) -> None:
    st.subheader("Central de relatórios")
    st.caption("Arquivos Excel das execuções concluídas.")

    available = 0

    for _, row in history.loc[history["status"] == "SUCCESS"].iterrows():
        report_file = row["report_file"]

        if not isinstance(report_file, str):
            continue

        path = Path(report_file)

        if not path.is_file() or path.suffix.lower() != ".xlsx":
            continue

        available += 1

        with st.container(border=True):
            left, right = st.columns([3, 1])

            with left:
                st.markdown(f"**{path.name}**")
                st.caption(f"Execução: {str(row['id'])[:8]}")

            with right:
                st.download_button(
                    "Baixar Excel",
                    data=path.read_bytes(),
                    file_name=path.name,
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    ),
                    key=f"report-{row['id']}",
                    width="stretch",
                )

    if not available:
        st.info("Nenhum relatório disponível neste filtro.")


def main() -> None:
    apply_styles()
    render_header()

    try:
        history = load_history()
    except Exception as exc:
        st.error(f"Erro ao consultar o histórico: {exc}")
        st.stop()

    filters = render_sidebar(history)

    start = filters["start_date"]
    end = filters["end_date"]

    if start is not None and end is not None and start > end:
        st.error("A data inicial deve ser anterior à final.")
        st.stop()

    filtered = filter_history(
        history,
        status=filters["status"],
        query=filters["query"],
        start_date=start,
        end_date=end,
    )

    overview, upload, executions, reports = st.tabs(
        [
            "Visão geral",
            "Processar dados",
            "Execuções",
            "Relatórios",
        ]
    )

    with overview:
        render_overview(filtered)

    with upload:
        render_upload()

    with executions:
        render_history(filtered)

    with reports:
        render_reports(filtered)

    st.divider()
    st.caption(
        f"Data Intelligence Platform v0.5.0 · "
        f"{len(filtered)} de {len(history)} execuções."
    )


if __name__ == "__main__":
    main()
