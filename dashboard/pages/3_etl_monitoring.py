"""Page 3: ETL Pipeline Monitoring — execution history and live pipeline trigger."""

from __future__ import annotations

import streamlit as st

from dashboard.components.ui import (
    format_int,
    render_kpi_card,
    render_page_header,
    render_section_header,
)
from dashboard.utils.data_access import clear_all_caches, get_app_status, get_pipeline_history_df
from src.pipeline import run_etl_pipeline

render_page_header(
    title="ETL pipeline monitoring",
    subtitle="Real execution history loaded from `logs/pipeline_history.jsonl`.",
    badge_text="Operations",
    badge_color="blue",
)

if "etl_running" not in st.session_state:
    st.session_state.etl_running = False

status = get_app_status()

with st.container(border=True):
    left, right = st.columns([3, 1], vertical_alignment="center")
    with left:
        st.markdown(f"**Active mode:** `{status['data_mode'].upper()}` data · `{status['storage_mode'].upper()}` storage")
        st.caption("Triggering runs extract → validate → transform → load and appends to execution history.")
    with right:
        confirm_run = st.checkbox("Confirm run", key="confirm_etl_trigger")
        run_clicked = st.button(
            "Run ETL pipeline",
            icon=":material/play_arrow:",
            type="primary",
            width="stretch",
            disabled=(not confirm_run or st.session_state.etl_running),
        )

if run_clicked and not st.session_state.etl_running:
    st.session_state.etl_running = True
    try:
        with st.status("Executing ETL pipeline...", expanded=True) as status_box:
            st.write("Extracting raw CSV files, validating rules, and loading warehouse...")
            record = run_etl_pipeline(
                storage_mode=status["storage_mode"],
                data_mode=status["data_mode"],
            )
            clear_all_caches()
            status_box.update(
                label=f"Pipeline {record.run_id} finished: {record.status}",
                state="complete" if record.status == "SUCCESS" else "error",
            )
        st.success(
            f"Run `{record.run_id}` completed in {record.duration_seconds:.2f}s — "
            f"valid: {record.records_valid:,}, rejected: {record.records_rejected:,}, "
            f"inserted: {record.records_inserted:,}, updated: {record.records_updated:,}."
        )
    except Exception as exc:
        st.error(f"Pipeline execution failed: {exc}", title="Execution error")
    finally:
        st.session_state.etl_running = False

history_df = get_pipeline_history_df(limit=100)
if history_df.empty:
    st.info("No pipeline executions recorded yet.")
    st.stop()

latest = history_df.iloc[0]
m1, m2, m3, m4 = st.columns(4)
with m1:
    render_kpi_card("Total logged runs", format_int(len(history_df)))
with m2:
    success_count = int((history_df["status"] == "SUCCESS").sum())
    render_kpi_card("Successful runs", format_int(success_count))
with m3:
    render_kpi_card("Last duration", f"{float(latest['duration_seconds']):.2f} s")
with m4:
    render_kpi_card("Last inserted / updated", f"{int(latest['records_inserted']):,} / {int(latest['records_updated']):,}")

render_section_header("Execution history", "Newest runs appear at the top.")
cols = [
    "run_id",
    "started_at",
    "duration_seconds",
    "status",
    "storage_mode",
    "data_mode",
    "records_extracted",
    "records_valid",
    "records_rejected",
    "records_inserted",
    "records_updated",
    "error_message",
]
st.dataframe(
    history_df[[c for c in cols if c in history_df.columns]],
    width="stretch",
    hide_index=True,
    alt="Detailed ETL pipeline execution history table",
)
