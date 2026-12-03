"""Operations Workspace 1.0.0 — apresentação simplificada e rastreável."""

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
from automacao_dados.presentation import (
    audit_view,
    display_date,
    money,
    report_filename,
    source_label,
)
from automacao_dados.report_paths import resolve_report_path
from automacao_dados.upload_service import UploadValidationError, process_upload

st.set_page_config(
    page_title="Data Intelligence | Workspace",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = ("Visão geral", "Processar dados", "Histórico", "Relatórios", "Sobre")
EXCEL_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def apply_theme() -> None:
    """Personaliza tipografia e respiro sem depender de elementos frágeis do DOM."""
    st.markdown(
        """
        <style>
        .block-container {max-width: 1320px; padding: 2.1rem 2.4rem 3rem;}
        h1, h2, h3 {letter-spacing: -.035em;}
        h1 {font-weight: 720;}
        section[data-testid="stSidebar"] {border-right:1px solid #263448;}
        div[data-testid="stMetric"] {
            padding: 1.05rem 1.15rem; background:#142033;
            border:1px solid #26384d; border-radius:13px;
        }
        div[data-testid="stMetricValue"] {font-size:1.7rem; font-weight:700;}
        .di-kicker {font-weight:700; font-size:.76rem; color:#5eead4;
            text-transform:uppercase; letter-spacing:.12em; margin-bottom:.45rem;}
        .di-muted {color:#94a3b8; font-size:.93rem;}
        .di-spacer {height:.5rem;}
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=15, show_spinner=False)
def history_frame() -> pd.DataFrame:
    """Lê o SQLite com cache curto e explícito."""
    return prepare_history(ExecutionRepository().list_recent(limit=10000))


@st.cache_data(max_entries=4, show_spinner=False)
def inspect_cached(filename: str, content: bytes) -> dict:
    return inspect_upload(filename, content)


def header(page: str) -> None:
    st.markdown(
        '<div class="di-kicker">DATA INTELLIGENCE · 1.0.0</div>', unsafe_allow_html=True
    )
    st.title(page)
    descriptions = {
        "Visão geral": "Acompanhe seus processamentos em uma visão objetiva.",
        "Processar dados": "Envie, valide e transforme sua base em relatório.",
        "Histórico": "Consulte resultados e investigue execuções quando necessário.",
        "Relatórios": "Seus arquivos estão organizados para download.",
        "Sobre": "Informações sobre esta versão da plataforma.",
    }
    st.markdown(
        f'<div class="di-muted">{descriptions[page]}</div>', unsafe_allow_html=True
    )
    st.write("")


def sidebar(history: pd.DataFrame) -> tuple[str, dict]:
    with st.sidebar:
        st.markdown("### ◈ Data Intelligence")
        st.caption("Workspace · versão 1.0.0")
        st.divider()
        page = st.radio("Navegação", PAGES, label_visibility="collapsed")
        st.divider()
        filters = {"status": "Todos", "query": "", "start_date": None, "end_date": None}
        if page in {"Histórico", "Visão geral", "Relatórios"}:
            with st.expander("Filtros", expanded=(page == "Histórico")):
                filters["status"] = st.selectbox(
                    "Situação",
                    ["Todos", "SUCCESS", "FAILED", "RUNNING"],
                    format_func=lambda value: (
                        "Todas" if value == "Todos" else localized_status(value)
                    ),
                )
                filters["query"] = st.text_input(
                    "Buscar base", placeholder="Ex.: vendas.csv"
                )
                if st.toggle("Período"):
                    dates = history["local_date"].dropna()
                    if not dates.empty:
                        filters["start_date"] = st.date_input("De", dates.min())
                        filters["end_date"] = st.date_input("Até", dates.max())
        if st.button("Atualizar dados", width="stretch"):
            history_frame.clear()
            st.rerun()
        st.caption("Ambiente local · SQLite")
    return page, filters


def overview(history: pd.DataFrame) -> None:
    metrics = calculate_metrics(history)
    kpis = st.columns(4)
    kpis[0].metric("Processamentos", f"{metrics['total']:,}".replace(",", "."))
    kpis[1].metric("Concluídos", metrics["success"])
    kpis[2].metric("Com falha", metrics["failed"])
    kpis[3].metric("Taxa de sucesso", f"{metrics['success_rate']:.1f}%")
    st.write("")

    left, right = st.columns([1.35, 1], gap="large")
    with left, st.container(border=True):
        st.markdown("#### Processamentos por dia")
        activity = daily_activity(history)
        if activity.empty:
            st.info("Nenhuma atividade no período.")
        else:
            chart = (
                alt.Chart(activity)
                .mark_bar(
                    color="#2dd4bf",
                    size=26,
                    cornerRadiusTopLeft=5,
                    cornerRadiusTopRight=5,
                )
                .encode(
                    x=alt.X(
                        "data:T",
                        title=None,
                        axis=alt.Axis(format="%d/%m", labelAngle=0),
                    ),
                    y=alt.Y("execucoes:Q", title=None, axis=alt.Axis(tickMinStep=1)),
                    tooltip=[
                        alt.Tooltip("data:T", title="Dia", format="%d/%m/%Y"),
                        alt.Tooltip("execucoes:Q", title="Processamentos"),
                    ],
                )
                .properties(height=235)
            )
            st.altair_chart(chart, width="stretch")
    with right, st.container(border=True):
        st.markdown("#### Situação das execuções")
        distribution = prepare_status_chart(status_distribution(history))
        if distribution.empty:
            st.info("Sem dados no período.")
        else:
            chart = (
                alt.Chart(distribution)
                .mark_bar(cornerRadiusEnd=5)
                .encode(
                    y=alt.Y(
                        "status_label:N",
                        title=None,
                        sort=["Concluído", "Falhou", "Em andamento"],
                    ),
                    x=alt.X("quantidade:Q", title=None, axis=alt.Axis(tickMinStep=1)),
                    color=alt.Color(
                        "status:N",
                        legend=None,
                        scale=alt.Scale(
                            domain=list(STATUS_COLORS),
                            range=list(STATUS_COLORS.values()),
                        ),
                    ),
                    tooltip=[
                        alt.Tooltip("status_label:N", title="Situação"),
                        alt.Tooltip("quantidade:Q", title="Total"),
                    ],
                )
                .properties(height=235)
            )
            st.altair_chart(chart, width="stretch")

    st.markdown("#### Atividade recente")
    if history.empty:
        st.info("Envie um arquivo em 'Processar dados' para começar.")
    else:
        st.dataframe(audit_view(history.head(6)), hide_index=True, width="stretch")
        st.caption("Detalhes técnicos e mensagens de erro ficam na seção Histórico.")


def upload_panel() -> None:
    with st.container(border=True):
        st.markdown("#### 1. Selecionar arquivo")
        uploaded = st.file_uploader(
            "CSV, Excel ou JSON · até 10 MB",
            type=["csv", "xlsx", "json"],
            max_upload_size=10,
        )
        info = content = None
        if uploaded is not None:
            content = uploaded.getvalue()
            signature = (uploaded.name, sha256(content).hexdigest())
            if st.session_state.get("source_signature") != signature:
                st.session_state.pop("last_result", None)
                st.session_state["source_signature"] = signature
            try:
                info = inspect_cached(uploaded.name, content)
            except (UploadValidationError, DataPreviewError) as exc:
                st.error(f"Não foi possível ler o arquivo: {exc}")
        else:
            st.session_state.pop("last_result", None)
            st.session_state.pop("source_signature", None)
        missing = info["missing_columns"] if info else []
        if missing:
            st.error("Colunas ausentes: " + ", ".join(missing))

    if info is not None:
        st.markdown("#### 2. Conferir dados")
        cols = st.columns(3)
        cols[0].metric("Linhas", info["rows"])
        cols[1].metric("Colunas", info["columns"])
        cols[2].metric("Formato", info["format"])
        with st.expander("Ver amostra das primeiras 10 linhas"):
            st.dataframe(info["preview"], hide_index=True, width="stretch")

    pressed = st.button(
        "3. Processar e gerar Excel",
        type="primary",
        width="stretch",
        disabled=info is None or bool(missing),
    )
    if pressed and uploaded is not None and content is not None:
        st.session_state.pop("last_result", None)
        try:
            with st.spinner("Processando arquivo..."):
                st.session_state["last_result"] = process_upload(uploaded.name, content)
            history_frame.clear()
        except Exception as exc:
            st.error(f"O processamento falhou: {exc}")

    result = st.session_state.get("last_result")
    if not result:
        return
    st.success("Relatório gerado com sucesso.")
    cols = st.columns(3)
    cols[0].metric("Linhas processadas", result["total_registros"])
    cols[1].metric("Faturamento", money(result["indicadores"]["faturamento_total"]))
    cols[2].metric("Anomalias", result["total_anomalias"])
    report_path = Path(result["arquivo_relatorio"])
    if report_path.is_file():
        friendly_name = report_filename(
            result.get("original_filename", "base.csv"), pd.Timestamp.now(tz="UTC")
        )
        st.download_button(
            "Baixar relatório Excel",
            data=report_path.read_bytes(),
            file_name=friendly_name,
            mime=EXCEL_MIME,
            type="primary",
        )
    with st.expander("Detalhes técnicos da execução"):
        st.code(result["execution_id"])
        st.caption(f"Relatório armazenado em: {report_path}")


def audit_panel(history: pd.DataFrame) -> None:
    if history.empty:
        st.info("Nenhuma execução encontrada.")
        return
    st.dataframe(audit_view(history), hide_index=True, width="stretch")
    st.download_button(
        "Exportar histórico CSV",
        data=audit_view(history).to_csv(index=False, sep=";").encode("utf-8-sig"),
        file_name="Historico de Processamentos.csv",
        mime="text/csv",
    )
    with st.expander("Inspecionar detalhes técnicos"):
        ids = history["id"].astype(str).tolist()
        selected = st.selectbox(
            "Escolher execução",
            ids,
            format_func=lambda value: (
                f"{display_date(history.loc[history['id'] == value, 'started_at'].iloc[0])} · "
                f"{source_label(history.loc[history['id'] == value, 'input_file'].iloc[0])}"
                f" · {value[:8]}"
            ),
        )
        record = history.loc[history["id"] == selected].iloc[0]
        st.write("**Identificador:**", record["id"])
        st.write("**Arquivo original:**", record["input_file"])
        st.write("**Situação:**", localized_status(record["status"]))
        if pd.notna(record["error_message"]) and str(record["error_message"]).strip():
            st.error(str(record["error_message"]))


def reports_panel(history: pd.DataFrame) -> None:
    reports = history.loc[history["status"] == "SUCCESS"]
    count = 0
    for _, record in reports.iterrows():
        value = record["report_file"]
        if not isinstance(value, str):
            continue
        path = resolve_report_path(value)
        if path is None:
            continue
        count += 1
        name = report_filename(record["input_file"], record["started_at"])
        with st.container(border=True):
            left, right = st.columns([3.5, 1.2], vertical_alignment="center")
            with left:
                st.markdown(f"**{name}**")
                st.caption(
                    f"{source_label(record['input_file'])} · "
                    f"{display_date(record['started_at'])} · "
                    f"{money(record['revenue'])}"
                )
            with right:
                st.download_button(
                    "Baixar Excel",
                    data=path.read_bytes(),
                    file_name=name,
                    mime=EXCEL_MIME,
                    width="stretch",
                    key=f"report-{record['id']}",
                )
    if count == 0:
        st.info("Ainda não há relatórios disponíveis para este filtro.")


def about_panel() -> None:
    st.markdown(
        """
        **Data Intelligence Platform 1.0.0**

        Aplicação local de processamento e inteligência de dados, com Python,
        Pandas, FastAPI, SQLite, Streamlit e geração de relatórios Excel.

        **API:** `http://127.0.0.1:8000/docs`

        O portal funciona localmente. Ele não possui login próprio e não deve ser
        exposto à internet sem controles de acesso adicionais.
        """
    )


def main() -> None:
    apply_theme()
    try:
        original = history_frame()
    except Exception as exc:
        st.error(f"Falha ao carregar o histórico: {exc}")
        st.stop()
    page, filters = sidebar(original)
    header(page)
    if (
        filters["start_date"] is not None
        and filters["end_date"] is not None
        and filters["start_date"] > filters["end_date"]
    ):
        st.error("A data inicial não pode ser posterior à final.")
        st.stop()
    filtered = filter_history(original, **filters)
    if page == "Visão geral":
        overview(filtered)
    elif page == "Processar dados":
        upload_panel()
    elif page == "Histórico":
        audit_panel(filtered)
    elif page == "Relatórios":
        reports_panel(filtered)
    else:
        about_panel()
    st.divider()
    st.caption("Data Intelligence · v1.0.0 · Ambiente local")


if __name__ == "__main__":
    main()
