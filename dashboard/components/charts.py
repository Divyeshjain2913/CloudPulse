"""Reusable Plotly chart helpers with a unified Stripe/Linear-inspired dark navy palette."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

DARK_BG = "rgba(0,0,0,0)"
GRID_COLOR = "rgba(148, 163, 184, 0.12)"
FONT_COLOR = "#E2E8F0"
MUTED_TEXT = "#94A3B8"
PRIMARY = "#3B82F6"
SECONDARY = "#10B981"
ACCENT = "#F59E0B"
PURPLE = "#8B5CF6"
DANGER = "#EF4444"
SLATE = "#64748B"

STATUS_COLOR_MAP = {
    "Completed": SECONDARY,
    "Shipped": PRIMARY,
    "Processing": ACCENT,
    "Cancelled": DANGER,
    "Returned": PURPLE,
}


def _apply_theme(fig: go.Figure, title: str = "", height: int = 340) -> go.Figure:
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=14, color=FONT_COLOR, family="Inter, system-ui, sans-serif"),
            x=0,
            xanchor="left",
        ),
        paper_bgcolor=DARK_BG,
        plot_bgcolor=DARK_BG,
        font=dict(color=MUTED_TEXT, size=12, family="Inter, system-ui, sans-serif"),
        height=height,
        margin=dict(l=12, r=12, t=44 if title else 16, b=16),
        xaxis=dict(
            gridcolor=GRID_COLOR,
            zerolinecolor=GRID_COLOR,
            showline=False,
            tickfont=dict(color=MUTED_TEXT, size=11),
        ),
        yaxis=dict(
            gridcolor=GRID_COLOR,
            zerolinecolor=GRID_COLOR,
            showline=False,
            tickfont=dict(color=MUTED_TEXT, size=11),
        ),
        hoverlabel=dict(
            bgcolor="#0F172A",
            bordercolor="#334155",
            font=dict(color=FONT_COLOR, size=12),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(color=MUTED_TEXT, size=11),
        ),
    )
    return fig


def revenue_trend_chart(df: pd.DataFrame, title: str = "Monthly net revenue trend") -> go.Figure:
    y_col = "monthly_revenue" if "monthly_revenue" in df.columns else "net_revenue"
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["year_month"],
            y=df[y_col],
            mode="lines+markers",
            name="Net revenue",
            line=dict(color=PRIMARY, width=2.5),
            marker=dict(size=5, color=PRIMARY),
            fill="tozeroy",
            fillcolor="rgba(59, 130, 246, 0.12)",
            hovertemplate="%{x}<br>Revenue: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_yaxes(tickprefix="$", separatethousands=True)
    return _apply_theme(fig, title)


def bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str = "",
    orientation: str = "v",
    color: str = PRIMARY,
    currency: bool = False,
    height: int = 340,
) -> go.Figure:
    fig = px.bar(df, x=x, y=y, orientation=orientation, color_discrete_sequence=[color])
    fig.update_traces(marker_line_width=0, marker_opacity=0.92)
    if currency:
        if orientation == "h":
            fig.update_xaxes(tickprefix="$", separatethousands=True)
            fig.update_traces(hovertemplate="%{y}<br>$%{x:,.2f}<extra></extra>")
        else:
            fig.update_yaxes(tickprefix="$", separatethousands=True)
            fig.update_traces(hovertemplate="%{x}<br>$%{y:,.2f}<extra></extra>")
    return _apply_theme(fig, title, height=height)


def status_donut_chart(df: pd.DataFrame, title: str = "Order status distribution") -> go.Figure:
    fig = px.pie(
        df,
        names="order_status",
        values="order_count",
        hole=0.58,
        color="order_status",
        color_discrete_map=STATUS_COLOR_MAP,
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent",
        hovertemplate="%{label}<br>Orders: %{value:,} (%{percent})<extra></extra>",
    )
    return _apply_theme(fig, title, height=340)


def stacked_retention_chart(df: pd.DataFrame, title: str = "Monthly new vs repeat customers") -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(name="New customers", x=df["year_month"], y=df["new_customers"], marker_color=PRIMARY)
    )
    fig.add_trace(
        go.Bar(name="Repeat customers", x=df["year_month"], y=df["repeat_customers"], marker_color=SECONDARY)
    )
    fig.update_layout(barmode="stack")
    return _apply_theme(fig, title, height=340)


def dq_breakdown_chart(datasets_df: pd.DataFrame, title: str = "Valid vs rejected records by dataset") -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(name="Valid", x=datasets_df["dataset"], y=datasets_df["valid_records"], marker_color=SECONDARY)
    )
    fig.add_trace(
        go.Bar(name="Rejected", x=datasets_df["dataset"], y=datasets_df["rejected_records"], marker_color=DANGER)
    )
    fig.update_layout(barmode="group")
    return _apply_theme(fig, title, height=320)
