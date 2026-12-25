"""Page 2: Data Quality — validation summary, charts, and rejected record inspector."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.components.charts import ACCENT, bar_chart, dq_breakdown_chart
from dashboard.components.ui import (
    format_int,
    render_kpi_card,
    render_page_header,
    render_section_header,
)
from dashboard.utils.data_access import get_dq_report, load_rejected_preview

report = get_dq_report()
if not report:
    render_page_header("Data quality", "Validation metrics generated from actual ETL pipeline execution.")
    st.warning("No data quality report found. Run the ETL pipeline from **Pipeline controls** or **ETL monitoring**.")
    st.stop()

summary = report["summary"]
render_page_header(
    title="Data quality",
    subtitle=f"Validation metrics from run `{report['run_id']}` ({report['generated_at']} UTC).",
    badge_text=f"{summary.get('validity_rate_pct', 0):.1f}% Valid",
    badge_color="green",
)

c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    render_kpi_card("Total input", format_int(summary["total_input"]))
with c2:
    render_kpi_card("Valid records", format_int(summary["valid_records"]))
with c3:
    render_kpi_card("Rejected", format_int(summary["rejected_records"]))
with c4:
    render_kpi_card("Duplicates", format_int(summary["duplicate_records"]))
with c5:
    render_kpi_card("Missing values", format_int(summary["missing_values"]))
with c6:
    render_kpi_card("Invalid FKs", format_int(summary["invalid_foreign_keys"]))

datasets_rows = []
reason_totals: dict[str, int] = {}
for name, d in report["datasets"].items():
    datasets_rows.append(
        {
            "dataset": name,
            "total_input": d["total_input"],
            "valid_records": d["valid_records"],
            "rejected_records": d["rejected_records"],
            "duplicate_records": d["duplicate_records"],
            "missing_values": d["missing_values"],
            "invalid_foreign_keys": d["invalid_foreign_keys"],
        }
    )
    for reason, cnt in d.get("rejection_reasons", {}).items():
        reason_totals[reason] = reason_totals.get(reason, 0) + cnt

datasets_df = pd.DataFrame(datasets_rows)

col_left, col_right = st.columns(2)
with col_left:
    with st.container(border=True):
        st.plotly_chart(
            dq_breakdown_chart(datasets_df),
            width="stretch",
            alt="Grouped bar chart comparing valid and rejected records per dataset",
        )
with col_right:
    with st.container(border=True):
        if reason_totals:
            reasons_df = (
                pd.DataFrame([{"reason": k, "count": v} for k, v in reason_totals.items()])
                .sort_values("count", ascending=True)
            )
            st.plotly_chart(
                bar_chart(
                    reasons_df,
                    x="count",
                    y="reason",
                    title="Rejection reasons breakdown",
                    orientation="h",
                    color=ACCENT,
                    height=320,
                ),
                width="stretch",
                alt="Horizontal bar chart of validation rejection reasons",
            )
        else:
            st.info("Zero rejected records in the latest run.")

render_section_header("Per-dataset validation summary")
st.dataframe(datasets_df, width="stretch", hide_index=True, alt="Validation metrics table per dataset")

render_section_header("Inspect rejected records", "Separated during ETL validation with exact failure reasons.")
selected_ds = st.segmented_control(
    "Dataset",
    options=["customers", "products", "orders", "order_items"],
    default="orders",
    key="dq_dataset_selector",
)
rej_df = load_rejected_preview(selected_ds)
if rej_df.empty:
    st.success(f"No rejected records for `{selected_ds}`.")
else:
    st.caption(f"Showing {len(rej_df):,} rejected `{selected_ds}` records.")
    st.dataframe(rej_df, width="stretch", hide_index=True, alt=f"Rejected records table for {selected_ds}")
