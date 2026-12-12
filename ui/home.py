"""Expo Edition Home dashboard and navigation actions."""

from __future__ import annotations

import streamlit as st

from ui.auto_styles import page_css

_HERO_ART = """
<div class="sxa-hero-art">
  <svg viewBox="0 0 680 300" xmlns="http://www.w3.org/2000/svg" role="img"
       aria-label="Glowing book, Sanskrit sutra, and the calculation 98 times 97 equals 9506">
    <defs>
      <linearGradient id="heroBackground" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#08715d"/>
        <stop offset=".56" stop-color="#034f44"/>
        <stop offset="1" stop-color="#003d39"/>
      </linearGradient>
      <linearGradient id="heroPage" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#fff8df"/>
        <stop offset="1" stop-color="#eacb79"/>
      </linearGradient>
      <radialGradient id="heroGlow">
        <stop offset="0" stop-color="#f8d77f" stop-opacity=".85"/>
        <stop offset="1" stop-color="#f8d77f" stop-opacity="0"/>
      </radialGradient>
    </defs>
    <rect width="680" height="300" rx="18" fill="url(#heroBackground)"/>
    <path d="M0 245 Q125 215 240 250 T480 244 T680 235 V300 H0Z" fill="#08745e" opacity=".55"/>
    <path d="M0 260 Q130 222 265 270 T520 257 T680 248" fill="none" stroke="#57c7a6" stroke-opacity=".35"/>
    <ellipse cx="367" cy="214" rx="178" ry="76" fill="url(#heroGlow)"/>
    <g transform="translate(375 132)" fill="none" stroke="#8ee3c5" stroke-opacity=".44">
      <circle r="82" stroke-width="1.4"/>
      <circle r="62" stroke-width="1"/>
      <ellipse rx="25" ry="82"/>
      <ellipse rx="25" ry="82" transform="rotate(30)"/>
      <ellipse rx="25" ry="82" transform="rotate(60)"/>
      <ellipse rx="25" ry="82" transform="rotate(90)"/>
      <ellipse rx="25" ry="82" transform="rotate(120)"/>
      <ellipse rx="25" ry="82" transform="rotate(150)"/>
    </g>
    <text x="42" y="83" fill="#e9fff7" font-size="29" font-family="'Noto Sans Devanagari', sans-serif">निखिलं</text>
    <text x="42" y="122" fill="#e9fff7" font-size="25" font-family="'Noto Sans Devanagari', sans-serif">नवतश्चरमं</text>
    <text x="42" y="159" fill="#e9fff7" font-size="25" font-family="'Noto Sans Devanagari', sans-serif">दशतः</text>
    <path d="M42 176 H160" stroke="#73d9b8" stroke-opacity=".7"/>
    <text x="515" y="84" fill="#f3fff9" font-size="27" font-style="italic" font-family="Georgia, serif">98 × 97</text>
    <text x="564" y="121" fill="#b9e8d8" font-size="23" font-family="Georgia, serif">=</text>
    <text x="527" y="163" fill="#f3fff9" font-size="33" font-style="italic" font-family="Georgia, serif">9506</text>
    <path d="M520 171 Q566 177 626 163" fill="none" stroke="#d4f5e8" stroke-width="2"/>
    <path d="M339 211 Q292 181 222 198 L252 252 Q304 237 339 270Z" fill="url(#heroPage)" stroke="#d6b761" stroke-width="2"/>
    <path d="M339 211 Q386 181 456 198 L426 252 Q374 237 339 270Z" fill="url(#heroPage)" stroke="#d6b761" stroke-width="2"/>
    <path d="M339 211 V270" stroke="#c5a14f" stroke-width="2"/>
    <path d="M242 205 Q288 194 321 216 M251 216 Q289 205 323 226 M261 228 Q293 217 325 236
             M436 205 Q390 194 357 216 M427 216 Q389 205 355 226 M417 228 Q385 217 353 236"
          fill="none" stroke="#c6a755" stroke-opacity=".65" stroke-width="1.5"/>
    <path d="M198 253 Q275 232 338 274 Q401 232 478 253" fill="none" stroke="#f6db8c" stroke-width="3"/>
  </svg>
</div>
"""

_CARDS = (
    ("Auto Solver", "Auto Solver", "Find a suitable Sutra and follow its solution steps.", "✦"),
    ("Manual Solver", "Solver", "Choose a registered Sutra and solve with it.", "▦"),
    ("Sutra Library", "Sutra Library", "Browse the Sutras and their source-grounded notes.", "◫"),
    ("History", "History", "Revisit your previously solved problems.", "◷"),
)

_METHOD_ONE = "Method 01 — Nikhilam Navatashcaramam Dashatah"


def _go(page: str) -> None:
    st.session_state["active_page"] = page


def _run_demo() -> None:
    st.session_state["selected_method"] = _METHOD_ONE
    st.session_state["operand_a_S02"] = 98
    st.session_state["operand_b_S02"] = 97
    for key in ("solution_S02", "explanation_S02", "error_S02"):
        st.session_state.pop(key, None)
    st.session_state["active_page"] = "Solver"


def render_home_page() -> None:
    st.markdown(page_css(), unsafe_allow_html=True)
    st.markdown(
        '<div class="sxa-home-topline">'
        '<div class="sxa-home-trust">'
        '<span>● Explainable</span><span>● Interactive</span><span>● Verified</span>'
        '</div></div>',
        unsafe_allow_html=True,
    )

    with st.container(key="home_hero"):
        text_col, art_col = st.columns([1.05, 1.1], gap="medium", vertical_alignment="center")
        with text_col:
            st.markdown(
                '<div class="sxa-hero-title">Sutrix<span>AI</span></div>'
                '<div class="sxa-hero-tag">Explainable Vedic Mathematical Intelligence</div>'
                '<div class="sxa-hero-text">Solve, explore, and understand mathematics through '
                'Vedic Sutras, clear step-by-step reasoning, and modern symbolic verification.</div>',
                unsafe_allow_html=True,
            )
            action_col, demo_col = st.columns([1.08, 1], gap="small")
            with action_col:
                st.button(
                    "Try Auto Solver",
                    key="home_try_auto",
                    on_click=_go,
                    args=("Auto Solver",),
                    type="primary",
                    width="stretch",
                )
            with demo_col:
                st.markdown(
                    '<a class="sxa-demo-link" href="#home-live-demo">Explore Example</a>',
                    unsafe_allow_html=True,
                )
        with art_col:
            st.markdown(_HERO_ART, unsafe_allow_html=True)

    st.markdown(
        '<div class="sxa-section-title">Explore SutrixAI</div>'
        '<div class="sxa-section-subtitle">Choose a place to continue your work.</div>',
        unsafe_allow_html=True,
    )
    with st.container(key="home_feature_grid"):
        for column, (title, page, description, icon) in zip(
            st.columns(len(_CARDS), gap="small"), _CARDS
        ):
            page_key = page.replace(" ", "_")
            with column:
                with st.container(key=f"home_card_{page_key}"):
                    st.markdown(
                        f'<div class="sxa-home-card-icon">{icon}</div>'
                        f'<div class="sxa-home-card-title">{title}</div>'
                        f'<div class="sxa-home-card-text">{description}</div>',
                        unsafe_allow_html=True,
                    )
                    st.button(
                        "Open",
                        key=f"home_open_{page_key}",
                        on_click=_go,
                        args=(page,),
                        width="stretch",
                    )

    with st.container(key="home_workflow"):
        demo_col, how_col = st.columns([1.28, 1], gap="medium")
        with demo_col:
            with st.container(key="home_demo_panel"):
                st.markdown(
                    '<div id="home-live-demo" class="sxa-demo-heading"><span class="sxa-demo-play">▶</span>'
                    '<div><div class="sxa-demo-title">Sutra in Action</div>'
                    '<div class="sxa-demo-subtitle">A worked example using the Nikhilam method.</div></div></div>'
                    '<div class="sxa-demo-flow">'
                    '<div class="sxa-demo-stage"><b>98 × 97</b><span>Problem</span></div><i>→</i>'
                    '<div class="sxa-demo-stage"><b>100</b><span>Base</span></div><i>→</i>'
                    '<div class="sxa-demo-stage"><b>−2, −3</b><span>Deviations</span></div><i>→</i>'
                    '<div class="sxa-demo-stage"><b>95</b><span>Cross-subtraction</span></div><i>→</i>'
                    '<div class="sxa-demo-stage"><b>06</b><span>Deviation product</span></div><i>→</i>'
                    '<div class="sxa-demo-stage sxa-demo-result"><b>9506</b><span>Final result</span></div>'
                    '</div>'
                    '<div class="sxa-demo-note">Run the existing Solver with this example ready to solve.</div>',
                    unsafe_allow_html=True,
                )
                st.button(
                    "Solve This Example",
                    key="home_run_demo",
                    on_click=_run_demo,
                    type="primary",
                )
        with how_col:
            with st.container(key="home_how_card"):
                st.markdown(
                    '<div class="sxa-how-heading"><span>✿</span><strong>How SutrixAI Works</strong></div>'
                    '<ol class="sxa-how-list">'
                    '<li><span>1</span>Understand the mathematical input</li>'
                    '<li><span>2</span>Identify applicable Sutras</li>'
                    '<li><span>3</span>Generate explainable solutions</li>'
                    '<li><span>4</span>Verify using symbolic computation</li>'
                    '</ol>',
                    unsafe_allow_html=True,
                )

    st.markdown(
        '<div class="sxa-section-title sxa-highlights-title">Built for explainable mathematics</div>',
        unsafe_allow_html=True,
    )
    highlights = (
        ("16 Sutra Modules", "Registered mathematical methods with structured knowledge.", "▤"),
        ("Symbolic AI", "Rule-based identification of applicable Vedic methods.", "✦"),
        ("SymPy Verification", "Independent mathematical checking of computed results.", "✓"),
        ("Step-by-Step Reasoning", "Clear explanations of how solutions are derived.", "↗"),
    )
    with st.container(key="home_highlights"):
        for index, (column, (title, description, icon)) in enumerate(zip(
            st.columns(len(highlights), gap="small"), highlights
        )):
            with column:
                with st.container(key=f"home_highlight_{index}"):
                    st.markdown(
                        f'<div class="sxa-highlight-icon">{icon}</div>'
                        f'<div class="sxa-highlight-title">{title}</div>'
                        f'<div class="sxa-highlight-text">{description}</div>',
                        unsafe_allow_html=True,
                    )
