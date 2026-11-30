"""Portal operacional do Data Intelligence Platform v0.6.0."""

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
from automacao_dados.upload_service import UploadValidationError, process_upload

st.set_page_config(
    page_title="Data Intelligence · Console",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def styles() -> None:
    """Camada de identidade visual, mantendo componentes acessíveis nativos."""
    st.markdown(
        """
        <style>
        .block-container {max-width: 1500px; padding-top: 2rem;}
        h1,h2,h3 {letter-spacing: -.035em;}
        div[data-testid="stMetric"] {
            background: #142338; border: 1px solid #28425a;
            padding: 1.1rem 1.25rem; border-radius: 15px;
        }
        div[data-testid="stMetricValue"] {font-weight: 750;}
        .di-hero {
            background: linear-gradient(110deg,#11353d 0%,#14243b 52%,#0d192d 100%);
            padding: 1.9rem 2.1rem; border:1px solid #2a4a57;
            border-radius: 18px; margin-bottom: 1.1rem;
        }
        .di-eyebrow {font-size: .75rem; font-weight: 700;
            letter-spacing: .15em; color: #5eead4;}
        .di-hero h1 {color: #f8fafc; margin: .45rem 0;}
        .di-hero p {color: #a8bdcf; margin: 0;}
        section[data-testid="stSidebar"] {border-right:1px solid #263d55;}
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=15, show_spinner=False)
def history_frame() -> pd.DataFrame:
    return prepare_history(ExecutionRepository().list_recent(limit=10000))


@st.cache_data(max_entries=3, show_spinner=False)
def preview_file(name: str, content: bytes) -> dict:
    return inspect_upload(name, content)


def fmt_number(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def fmt_money(value: float) -> str:
    return "R$ " + f"{value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def sidebar(df: pd.DataFrame) -> dict:
    with st.sidebar:
        st.title("◈ Data Intelligence")
        st.caption("Operations Console · v0.6.0")
        st.divider()
        st.markdown("#### Filtros operacionais")
        status = st.selectbox(
            "Status",
            ["Todos", "SUCCESS", "FAILED", "RUNNING"],
            format_func=lambda x: "Todos" if x == "Todos" else localized_status(x),
        )
        query = st.text_input("Arquivo ou identificador", placeholder="Pesquisar...")
        period = st.toggle("Filtrar por período")
        start = end = None
        dates = df["local_date"].dropna()
        if period and not dates.empty:
            start = st.date_input("Início", value=dates.min())
            end = st.date_input("Fim", value=dates.max())
        st.divider()
        if st.button("↻ Atualizar histórico", width="stretch"):
            history_frame.clear()
            st.rerun()
        st.caption("SQLite · Horário de São Paulo")
    return {"status": status, "query": query, "start_date": start, "end_date": end}


def overview(df: pd.DataFrame) -> None:
    st.subheader("Visão operacional")
    st.caption("Indicadores do histórico selecionado")
    kpi = calculate_metrics(df)
    cols = st.columns(5)
    cols[0].metric("Execuções", fmt_number(kpi["total"]))
    cols[1].metric("Taxa de sucesso", f"{kpi['success_rate']:.1f}%")
    cols[2].metric("Falhas", fmt_number(kpi["failed"]))
    cols[3].metric("Registros processados", fmt_number(kpi["processed_records"]))
    duration = kpi["average_duration"]
    cols[4].metric(
        "Duração média", f"{duration:.3f} s" if duration is not None else "—"
    )
    st.write("")

    left, right = st.columns(2, gap="large")
    with left, st.container(border=True):
        st.markdown("#### Execuções por dia")
        activity = daily_activity(df)
        if activity.empty:
            st.info("Sem execuções no intervalo.")
        else:
            chart = (
                alt.Chart(activity)
                .mark_bar(
                    color="#2dd4bf", cornerRadiusTopLeft=6, cornerRadiusTopRight=6
                )
                .encode(
                    x=alt.X("data:T", title="Data", axis=alt.Axis(format="%d/%m")),
                    y=alt.Y(
                        "execucoes:Q", title="Execuções", axis=alt.Axis(tickMinStep=1)
                    ),
                    tooltip=[alt.Tooltip("data:T", format="%d/%m/%Y"), "execucoes:Q"],
                )
                .properties(height=290)
            )
            st.altair_chart(chart, width="stretch")
    with right, st.container(border=True):
        st.markdown("#### Distribuição por status")
        distribution = prepare_status_chart(status_distribution(df))
        if distribution.empty:
            st.info("Sem execuções no intervalo.")
        else:
            chart = (
                alt.Chart(distribution)
                .mark_bar(cornerRadiusEnd=6)
                .encode(
                    y=alt.Y("status_label:N", title=None),
                    x=alt.X(
                        "quantidade:Q", title="Execuções", axis=alt.Axis(tickMinStep=1)
                    ),
                    color=alt.Color(
                        "status:N",
                        scale=alt.Scale(
                            domain=list(STATUS_COLORS),
                            range=list(STATUS_COLORS.values()),
                        ),
                        legend=None,
                    ),
                    tooltip=["status_label:N", "quantidade:Q"],
                )
                .properties(height=290)
            )
            st.altair_chart(chart, width="stretch")

    st.markdown("### Saúde da operação")
    if kpi["failed"]:
        st.warning(
            f"{kpi['failed']} execução(ões) com falha. Consulte a aba Auditoria."
        )
    elif kpi["total"]:
        st.success("Nenhuma falha no período filtrado.")
    else:
        st.info("Ainda não existem execuções neste filtro.")

    st.markdown("### Execuções recentes")
    recent = prepare_recent_activity(df, limit=10)
    st.dataframe(recent, hide_index=True, width="stretch")


def upload_panel() -> None:
    st.subheader("Processar arquivo")
    st.caption("Pré-visualize uma base antes de executar a análise")
    left, right = st.columns([2, 1], gap="large")
    with left, st.container(border=True):
        uploaded = st.file_uploader(
            "Escolher CSV, Excel ou JSON",
            type=["csv", "xlsx", "json"],
            max_upload_size=10,
        )
        info = content = None
        if uploaded:
            content = uploaded.getvalue()
            signature = (uploaded.name, sha256(content).hexdigest())
            if st.session_state.get("signature") != signature:
                st.session_state.pop("result", None)
                st.session_state["signature"] = signature
            try:
                info = preview_file(uploaded.name, content)
            except (UploadValidationError, DataPreviewError) as exc:
                st.error(f"Não foi possível inspecionar o arquivo: {exc}")
        else:
            st.session_state.pop("result", None)
            st.session_state.pop("signature", None)
        missing = info["missing_columns"] if info else []
        if missing:
            st.error("Colunas obrigatórias ausentes: " + ", ".join(missing))
        clicked = st.button(
            "Executar pipeline",
            type="primary",
            width="stretch",
            disabled=(info is None or bool(missing)),
        )
    with right, st.container(border=True):
        st.markdown("#### Requisitos da base")
        st.write("**Formatos:** CSV, XLSX e JSON")
        st.write("**Limite:** 10 MB")
        st.write("**Processamento:** validação, indicadores e anomalias")
        st.write("**Saída:** relatório Excel e histórico SQLite")
        st.caption(
            "Campos obrigatórios: id, produto, categoria, quantidade e preco_unitario"
        )

    if info is not None:
        cols = st.columns(3)
        cols[0].metric("Linhas", fmt_number(info["rows"]))
        cols[1].metric("Colunas", info["columns"])
        cols[2].metric("Formato", info["format"])
        with st.expander("Prévia dos dados", expanded=True):
            st.dataframe(info["preview"], width="stretch", hide_index=True)

    if clicked and uploaded is not None and content is not None:
        st.session_state.pop("result", None)
        try:
            with st.spinner("Processando base..."):
                st.session_state["result"] = process_upload(uploaded.name, content)
                history_frame.clear()
        except Exception as exc:
            st.error(f"Processamento rejeitado: {exc}")

    result = st.session_state.get("result")
    st.markdown("### Resultado")
    if not result:
        st.info("Envie uma base e execute o pipeline para obter os resultados.")
        return

    st.success("Processamento concluído.")
    kpi = result["indicadores"]
    cols = st.columns(4)
    cols[0].metric("Registros", fmt_number(result["total_registros"]))
    cols[1].metric("Faturamento", fmt_money(kpi["faturamento_total"]))
    cols[2].metric("Anomalias", result["total_anomalias"])
    cols[3].metric("Duração", f"{result['duration_seconds']:.3f} s")
    product = kpi.get("produto_maior_faturamento", {})
    if isinstance(product, dict):
        st.caption(
            f"Maior faturamento: {product.get('nome', 'N/D')} — {fmt_money(product.get('valor', 0))}"
        )
    path = Path(result["arquivo_relatorio"])
    if path.is_file():
        st.download_button(
            "Baixar Excel",
            data=path.read_bytes(),
            file_name=path.name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )


def audit_panel(df: pd.DataFrame) -> None:
    st.subheader("Auditoria de execuções")
    if df.empty:
        st.info("Nenhuma execução localizada.")
        return
    visible = df[
        [
            "started_at",
            "id",
            "status",
            "input_file",
            "records_processed",
            "duration_seconds",
        ]
    ].copy()
    visible["started_at"] = (
        visible["started_at"]
        .dt.tz_convert("America/Sao_Paulo")
        .dt.strftime("%d/%m/%Y %H:%M:%S")
    )
    visible["status"] = visible["status"].map(localized_status)
    visible.columns = ["Data", "ID", "Status", "Arquivo", "Registros", "Duração (s)"]
    st.dataframe(visible, width="stretch", hide_index=True)
    st.download_button(
        "Exportar histórico CSV",
        visible.to_csv(index=False, sep=";").encode("utf-8-sig"),
        "historico.csv",
        "text/csv",
    )
    selected = st.selectbox("Detalhar UUID", df["id"].astype(str).tolist())
    record = df.loc[df["id"] == selected].iloc[0]
    st.write("**Status:**", localized_status(record["status"]))
    st.write("**Origem:**", record["input_file"])
    if pd.notna(record["error_message"]) and str(record["error_message"]).strip():
        st.error(str(record["error_message"]))


def reports_panel(df: pd.DataFrame) -> None:
    st.subheader("Central de relatórios")
    count = 0
    for _, record in df.loc[df["status"] == "SUCCESS"].iterrows():
        value = record["report_file"]
        if not isinstance(value, str):
            continue
        path = Path(value)
        if path.suffix.lower() != ".xlsx" or not path.is_file():
            continue
        count += 1
        with st.container(border=True):
            st.write("**" + path.name + "**")
            st.caption("Execução: " + str(record["id"])[:8])
            st.download_button(
                "Baixar relatório",
                data=path.read_bytes(),
                file_name=path.name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"report-{record['id']}",
            )
    if not count:
        st.info("Nenhum relatório disponível neste filtro.")


def main() -> None:
    styles()
    st.markdown(
        '<div class="di-hero"><div class="di-eyebrow">DATA INTELLIGENCE / V0.6.0</div>'
        "<h1>Operations Console</h1>"
        "<p>Processamento · Auditoria · Inteligência operacional</p></div>",
        unsafe_allow_html=True,
    )
    try:
        all_history = history_frame()
    except Exception as exc:
        st.error(f"Não foi possível abrir o histórico: {exc}")
        st.stop()
    filters = sidebar(all_history)
    if (
        filters["start_date"] is not None
        and filters["end_date"] is not None
        and filters["start_date"] > filters["end_date"]
    ):
        st.error("A data inicial deve ser anterior à final.")
        st.stop()
    filtered = filter_history(all_history, **filters)
    tabs = st.tabs(["Visão geral", "Processar", "Auditoria", "Relatórios"])
    with tabs[0]:
        overview(filtered)
    with tabs[1]:
        upload_panel()
    with tabs[2]:
        audit_panel(filtered)
    with tabs[3]:
        reports_panel(filtered)
    st.divider()
    st.caption(
        f"Data Intelligence Platform v0.6.0 · {len(filtered)} de {len(all_history)} execuções"
    )


if __name__ == "__main__":
    main()
