"""Home page (reference panel 1): welcome text and quick links.

There was no Home page in the project, so this is a small new page. Its
cards only set the active page; they add no solving behaviour.
"""

from __future__ import annotations

import streamlit as st

from ui.auto_styles import page_css

_ART = """
<svg viewBox="0 0 360 250" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Open book with a tree">
  <ellipse cx="180" cy="228" rx="150" ry="14" fill="#cfe9e2"/>
  <path d="M30 150 Q105 128 180 160 Q255 128 330 150 L330 205 Q255 183 180 212 Q105 183 30 205 Z" fill="#f3e7c9" stroke="#b79b5b" stroke-width="2"/>
  <path d="M180 160 L180 212" stroke="#b79b5b" stroke-width="2"/>
  <text x="95" y="188" font-size="34" fill="#b0864a" font-family="serif" text-anchor="middle">ग</text>
  <text x="265" y="188" font-size="34" fill="#b0864a" font-family="serif" text-anchor="middle">ण</text>
  <rect x="172" y="92" width="16" height="70" rx="6" fill="#7a5a34"/>
  <circle cx="180" cy="72" r="46" fill="#2f8f78"/><circle cx="140" cy="92" r="28" fill="#3aa58c"/>
  <circle cx="222" cy="90" r="30" fill="#3aa58c"/><circle cx="180" cy="42" r="26" fill="#47b79c"/>
  <circle cx="160" cy="70" r="5" fill="#d8f3ea"/><circle cx="202" cy="62" r="5" fill="#d8f3ea"/><circle cx="188" cy="92" r="5" fill="#d8f3ea"/>
</svg>
"""

_CARDS = (
    ("Auto Solver", "Auto Solver", "Automatic detection and solution", "⚡"),
    ("Manual Solver", "Solver", "Choose sutra and solve", "✎"),
    ("Sutra Library", "Sutra Library", "Explore all sutras", "▤"),
    ("History", "History", "View past solutions", "⟲"),
)


def _go(page: str) -> None:
    st.session_state["active_page"] = page


def render_home_page() -> None:
    st.markdown(page_css(), unsafe_allow_html=True)
    text_col, art_col = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with text_col:
        st.markdown(
            '<div class="sxa-hero-title">Welcome to <span>SutrixAI</span></div>'
            '<div class="sxa-hero-tag">An Explainable AI Framework for<br>Vedic Mathematical Methods</div>'
            '<div class="sxa-hero-text">Explore, learn and solve mathematical problems using ancient Vedic sutras '
            "with step-by-step explanations and modern mathematical verification.</div>",
            unsafe_allow_html=True,
        )
        st.button("Get Started →", key="home_get_started", on_click=_go, args=("Auto Solver",), type="primary")
    with art_col:
        st.markdown(f'<div class="sxa-hero-art">{_ART}</div>', unsafe_allow_html=True)

    st.markdown('<div style="height:.6rem"></div>', unsafe_allow_html=True)
    for column, (title, page, text, icon) in zip(st.columns(len(_CARDS), gap="medium"), _CARDS):
        with column:
            with st.container(key=f"home_card_{page.replace(' ', '_')}"):
                st.markdown(
                    f'<span class="sxa-home-icon">{icon}</span><div class="sxa-home-card-title">{title}</div>'
                    f'<div class="sxa-home-card-text">{text}</div>',
                    unsafe_allow_html=True,
                )
                st.button("Open", key=f"home_open_{page.replace(' ', '_')}", on_click=_go, args=(page,), use_container_width=True)
