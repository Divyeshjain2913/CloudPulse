"""Reusable UI components and formatting helpers for a cohesive dark navy theme."""

from __future__ import annotations

import streamlit as st


def format_currency(value: float) -> str:
    return f"${value:,.2f}"


def format_int(value: int | float) -> str:
    return f"{int(value):,}"


def render_page_header(
    title: str,
    subtitle: str,
    badge_text: str | None = None,
    badge_color: str = "blue",
) -> None:
    """Render a clean, consistent enterprise page header."""
    st.title(title)
    if badge_text:
        st.badge(badge_text, color=badge_color)
    st.caption(subtitle)
    st.space("small")


def render_section_header(title: str, caption: str | None = None) -> None:
    """Render a subtle, consistent section heading with optional description."""
    st.subheader(title)
    if caption:
        st.caption(caption)


def render_kpi_card(
    label: str,
    value: str,
    help_text: str | None = None,
    delta: str | None = None,
    delta_color: str = "normal",
) -> None:
    """Render a bordered KPI metric card with consistent alignment."""
    with st.container(border=True):
        st.metric(
            label=label,
            value=value,
            delta=delta,
            delta_color=delta_color,
            help=help_text,
        )
