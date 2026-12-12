"""Design tokens and injected CSS for the Sutrix AI frontend.

Pure presentation — no data, no calculation, no knowledge of solver
internals. Safe to change freely without touching backend behaviour.
"""

ACCENT = "#12866f"
ACCENT_DARK = "#0e6f5d"
ACCENT_SOFT = "#e8f6f1"
ACCENT_LINE = "#c9e9df"
BLUE = "#2f6fed"
BLUE_SOFT = "#eef3ff"
ERROR = "#c85757"
ERROR_SOFT = "#fbeeee"
INK = "#16232b"
MUTED = "#5c7180"
PAPER = "#f8fbfa"
PANEL = "#ffffff"
LINE = "#dfe6ec"

FONT_SANS = "'Inter', 'Segoe UI', sans-serif"
FONT_MONO = "'JetBrains Mono', 'Cascadia Mono', Consolas, monospace"
FONT_DEVANAGARI = "'Noto Sans Devanagari', sans-serif"

GOOGLE_FONTS_LINK = (
    "https://fonts.googleapis.com/css2?"
    "family=Inter:wght@400;500;600;700;800"
    "&family=JetBrains+Mono:wght@400;600;700"
    "&family=Noto+Sans+Devanagari:wght@400;600;700"
    "&display=swap"
)


def base_css() -> str:
    """Return the full injectable stylesheet for the app.

    IMPORTANT: Streamlit's `st.markdown(..., unsafe_allow_html=True)` still
    runs the string through a Markdown parser before passing raw HTML
    through. A blank line inside a raw <style>/<link> block causes the
    parser to treat the block as closed and dump everything after it as
    literal paragraph text (tags stripped, content visible) instead of
    real CSS. To avoid that, the readable multi-line source below is
    stripped of blank lines before being returned, so the whole
    <link>...<style>...</style> sequence reaches the browser as one
    unbroken raw-HTML block.
    """
    raw = f"""
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="stylesheet" href="{GOOGLE_FONTS_LINK}">
    <style>
    :root {{
        color-scheme: light;
        --ink: {INK}; --muted: {MUTED}; --paper: {PAPER}; --panel: {PANEL};
        --line: {LINE}; --accent: {ACCENT}; --accent-dark: {ACCENT_DARK};
        --accent-soft: {ACCENT_SOFT}; --accent-line: {ACCENT_LINE};
        --blue: {BLUE}; --blue-soft: {BLUE_SOFT};
        --error: {ERROR}; --error-soft: {ERROR_SOFT};
    }}
    html, body {{ color-scheme: light; }}
    .stApp {{ background: var(--paper); color: var(--ink); color-scheme: light; }}
    .block-container {{ max-width: 1560px; padding: 1.35rem clamp(1rem, 2.5vw, 2.5rem) 2.5rem; }}
    header[data-testid="stHeader"] {{ background: transparent; }}
    h1, h2, h3, p, label, button, span, div {{ font-family: {FONT_SANS}; }}
    /* ---- Expo Edition sidebar ---- */
    section[data-testid="stSidebar"] {{
        background: linear-gradient(180deg, #003d3a 0%, #004b43 100%);
        border-right: 1px solid rgba(255,255,255,.08);
    }}
    section[data-testid="stSidebar"] > div:first-child {{ background: transparent; }}
    [data-testid="stSidebarCollapseButton"] {{
        opacity: 1 !important; visibility: visible !important;
    }}
    [data-testid="stSidebarCollapseButton"] button {{
        color: #d9f4eb !important; opacity: 1 !important; visibility: visible !important;
    }}
    [data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"] {{
        color: #d9f4eb !important;
    }}
    [data-testid="stExpandSidebarButton"] {{
        background: #d9f4eb !important; border: 1px solid #b9ead9 !important; border-radius: 8px !important;
        color: #0e6f5d !important; opacity: 1 !important; visibility: visible !important; z-index: 1001 !important;
    }}
    [data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {{
        color: #0e6f5d !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{ color: #e8f5f1; }}
    .sx-sidebar-brand {{
        align-items: center; display: flex; gap: .75rem; margin: .55rem .25rem 1.65rem;
        min-height: 3.5rem;
    }}
    section[data-testid="stSidebar"] .sx-brand-glyph {{
        color: #75e2c2; font-family: {FONT_DEVANAGARI}; font-size: 2rem; font-weight: 700;
    }}
    section[data-testid="stSidebar"] .sx-brand-name {{
        color: #fff; font-size: 1.2rem; font-weight: 800; letter-spacing: -.02em; line-height: 1.15;
    }}
    section[data-testid="stSidebar"] .sx-brand-name span {{ color: #50d6ae; }}
    section[data-testid="stSidebar"] .sx-brand-sub {{
        color: #b7d4ce; font-size: .68rem; line-height: 1.4; margin-top: .2rem;
    }}
    section[data-testid="stSidebar"] [class*="st-key-nav_"] {{
        margin: .22rem 0;
    }}
    section[data-testid="stSidebar"] [class*="st-key-nav_"] button {{
        align-items: center !important; background: transparent !important; border: 1px solid transparent !important;
        border-radius: 10px !important; box-shadow: none !important; color: #e3f0ed !important;
        justify-content: flex-start !important; min-height: 2.75rem !important; padding: .5rem .75rem !important;
        text-align: left !important; transition: background .16s ease, color .16s ease;
    }}
    section[data-testid="stSidebar"] [class*="st-key-nav_"] button p {{
        color: inherit !important; font-size: .9rem !important; font-weight: 600 !important;
    }}
    section[data-testid="stSidebar"] [class*="st-key-nav_"] button::before {{
        color: #a7d2c8; content: "•"; flex: 0 0 1.65rem; font-size: 1.15rem; line-height: 1;
        text-align: center;
    }}
    section[data-testid="stSidebar"] [class*="st-key-nav_Home"] button::before {{ content: "⌂"; }}
    section[data-testid="stSidebar"] [class*="st-key-nav_Auto-Solver"] button::before {{ content: "✦"; }}
    section[data-testid="stSidebar"] [class*="st-key-nav_Solver"] button::before {{ content: "▦"; }}
    section[data-testid="stSidebar"] [class*="st-key-nav_Sutra-Library"] button::before {{ content: "◫"; }}
    section[data-testid="stSidebar"] [class*="st-key-nav_History"] button::before {{ content: "◷"; }}
    section[data-testid="stSidebar"] [class*="st-key-nav_About"] button::before {{ content: "ⓘ"; }}
    section[data-testid="stSidebar"] [class*="st-key-nav_"] button[data-testid="stBaseButton-secondary"]:hover {{
        background: rgba(224,255,246,.11) !important; border-color: rgba(224,255,246,.08) !important;
        color: #fff !important;
    }}
    section[data-testid="stSidebar"] [class*="st-key-nav_"] button[data-testid="stBaseButton-primary"] {{
        background: #d9f4eb !important; border-color: #b9ead9 !important; box-shadow: inset 3px 0 #19a77d !important;
        color: #063e37 !important;
    }}
    section[data-testid="stSidebar"] [class*="st-key-nav_"] button[data-testid="stBaseButton-primary"]::before {{
        color: #087b5c;
    }}
    section[data-testid="stSidebar"] [class*="st-key-nav_"] button[data-testid="stBaseButton-primary"] p {{
        color: #063e37 !important;
    }}
    section[data-testid="stSidebar"] [class*="st-key-nav_"] button:focus-visible {{
        outline: 2px solid #78e2c3 !important; outline-offset: 2px;
    }}
    section[data-testid="stSidebar"] hr.sx-sidebar-divider {{
        border-color: rgba(204,238,229,.25); margin: .85rem .25rem;
    }}
    .sx-status-row {{ display: flex; justify-content: flex-end; margin: 0 0 .45rem; }}
    .sx-status-row .sx-badge-verified, .sx-status-row .sx-badge-neutral {{ min-width: 8.5rem; }}
    /* ---- Remove Streamlit's default vertical gaps that create dead space ---- */
    div[data-testid="stVerticalBlock"] {{ gap: .55rem; }}
    div[data-testid="stForm"] {{ border: 0; padding: 0; }}
    /* ---- Top bar ---- */
    .sx-topbar {{
        align-items: center; background: var(--panel); border: 1px solid var(--line);
        border-radius: 12px; display: flex; justify-content: space-between;
        margin-bottom: .9rem; padding: .7rem 1.1rem;
    }}
    .sx-brand {{ align-items: center; display: flex; gap: .55rem; }}
    .sx-brand-glyph {{ color: var(--accent); font-family: {FONT_DEVANAGARI}; font-size: 1.6rem; }}
    .sx-brand-name {{ color: var(--ink); font-size: 1.25rem; font-weight: 800; letter-spacing: .01em; }}
    .sx-brand-name span {{ color: var(--accent); }}
    .sx-brand-sub {{ color: var(--muted); font-size: .68rem; margin-top: .05rem; }}
    .sx-nav {{ align-items: center; display: flex; gap: .5rem; justify-content: center; width: 100%; }}
    .sx-nav .stButton {{ display: block; flex: 1 1 0; min-width: 0; }}
    .sx-nav .stButton button {{ background: transparent !important; border: 1px solid var(--line) !important; border-radius: 999px !important; color: var(--ink) !important; display: flex !important; align-items: center !important; justify-content: center !important; font-weight: 600 !important; min-height: 2.4rem; padding: .5rem .9rem !important; width: 100% !important; height: 100% !important; }}
    .sx-nav .stButton button:hover {{ background: var(--accent-soft) !important; border-color: var(--accent-line) !important; color: var(--ink) !important; }}
    .sx-nav .stButton button:focus {{ outline: 2px solid var(--accent-line); outline-offset: 2px; }}
    .sx-nav .stButton button[aria-pressed="true"] {{ background: var(--accent-soft) !important; border-color: var(--accent-line) !important; color: var(--accent) !important; }}
    .sx-badge-verified {{
        align-items: center; background: var(--accent-soft); border: 1px solid var(--accent-line);
        border-radius: 8px; color: var(--accent); display: flex; flex-direction: column;
        font-size: .72rem; font-weight: 700; gap: .1rem; padding: .5rem .9rem; text-align: center;
    }}
    .sx-badge-neutral {{
        align-items: center; background: #f1f4f6; border: 1px solid var(--line);
        border-radius: 8px; color: var(--muted); display: flex; flex-direction: column;
        font-size: .72rem; font-weight: 700; gap: .1rem; padding: .5rem .9rem; text-align: center;
    }}
    /* ---- Generic numbered card ---- */
    .sx-card {{
        background: var(--panel); border: 1px solid var(--line); border-radius: 12px;
        box-shadow: 0 2px 10px rgba(20,40,50,.04); margin-bottom: .85rem; padding: 1rem 1.15rem;
    }}
    /* Remove only empty placeholder shells so blank white cards do not render while real content cards remain intact. */
    .sx-card:empty,
    div:empty:not([data-testid="stApp"]):not([data-testid="stMain"]):not([data-testid="stVerticalBlock"]):not([data-testid="stForm"]),
    .sx-method-row:empty,
    .sx-page-header:empty {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        display: none !important;
        margin: 0 !important;
        min-height: 0 !important;
        padding: 0 !important;
    }}
    .sx-card-head {{ align-items: flex-start; display: flex; gap: .55rem; margin-bottom: .7rem; }}
    .sx-card-num {{
        background: var(--accent); border-radius: 50%; color: white; flex-shrink: 0;
        font-size: .72rem; font-weight: 800; height: 1.5rem; line-height: 1.5rem;
        text-align: center; width: 1.5rem;
    }}
    .sx-card-title {{ color: var(--ink); font-size: .92rem; font-weight: 800; letter-spacing: .01em; text-transform: uppercase; }}
    .sx-card-sub {{ color: var(--muted); font-size: .76rem; margin-top: .1rem; }}
    .sx-page-header {{ color: var(--ink); font-size: 1.8rem; font-weight: 800; letter-spacing: -.02em; margin: .2rem 0 .15rem; }}
    .sx-page-subtitle {{ color: var(--muted); font-size: .9rem; margin-bottom: 1rem; }}
    /* ---- Key/value tables ---- */
    .sx-table {{ border-collapse: collapse; width: 100%; }}
    .sx-table tr {{ border-bottom: 1px solid var(--line); }}
    .sx-table tr:last-child {{ border-bottom: 0; }}
    .sx-table td {{ color: var(--ink); font-size: .82rem; padding: .5rem .3rem; vertical-align: top; }}
    .sx-table td.sx-key {{ color: var(--muted); font-weight: 600; white-space: nowrap; width: 38%; }}
    .sx-table td.sx-val-accent {{ color: var(--accent); font-weight: 700; }}
    /* ---- Sanskrit word table ---- */
    .sx-word-table {{ border-collapse: collapse; width: 100%; }}
    .sx-word-table th {{
        background: #f7f9fa; color: var(--muted); font-size: .68rem; font-weight: 700;
        letter-spacing: .04em; padding: .45rem .5rem; text-align: left; text-transform: uppercase;
    }}
    .sx-word-table td {{ border-top: 1px solid var(--line); font-size: .82rem; padding: .5rem; vertical-align: top; }}
    .sx-word-table td.sx-devanagari {{ font-family: {FONT_DEVANAGARI}; }}
    .sx-overall-meaning {{
        background: var(--accent-soft); border: 1px solid var(--accent-line); border-radius: 8px;
        margin-top: .7rem; padding: .7rem .85rem;
    }}
    .sx-overall-meaning-label {{ color: var(--accent); font-size: .68rem; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; }}
    .sx-overall-meaning-text {{ color: var(--ink); font-size: .85rem; margin-top: .2rem; }}
    /* ---- Method preview (replaces free-text Sanskrit input, honestly) ---- */
    .sx-method-preview {{ background: #fbfdfe; border: 1px solid var(--line); border-radius: 8px; padding: .8rem .9rem; }}
    .sx-method-sanskrit {{ color: var(--ink); font-family: {FONT_DEVANAGARI}; font-size: 1.4rem; }}
    .sx-method-translit {{ color: var(--accent); font: 600 .85rem {FONT_MONO}; margin-top: .15rem; }}
    /* ---- States ---- */
    .sx-inline-empty {{ color: var(--muted); font-size: .85rem; margin: .2rem 0 0; }}
    .sx-error {{ background: #fff7e8 !important; border: 1px solid #d7a33d !important; border-radius: 10px; color: #3e2d12 !important; font-size: .86rem; padding: .9rem 1rem; }}
    .sx-error * {{ color: #3e2d12 !important; }}
    .sx-error-title {{ font-weight: 700; margin-bottom: .2rem; }}
    .st-key-s10_input_requirements [data-testid="stMarkdownContainer"],
    .st-key-s10_validation_error [data-testid="stMarkdownContainer"] {{ margin-bottom: 0 !important; }}
    /* ---- Steps ---- */
    .sx-step {{ background: var(--panel); border: 1px solid var(--line); border-radius: 10px; box-sizing: border-box; margin-bottom: .5rem; max-width: 100%; min-width: 0; padding: .75rem .9rem; }}
    .sx-step-top {{ align-items: flex-start; display: flex; flex-wrap: wrap; gap: .35rem .55rem; justify-content: space-between; min-width: 0; }}
    .sx-step-left {{ align-items: flex-start; display: flex; flex: 1 1 12rem; gap: .55rem; min-width: 0; }}
    .sx-step-number {{ background: var(--accent); border-radius: 50%; color: white; flex-shrink: 0; font: 700 .68rem {FONT_MONO}; height: 1.5rem; line-height: 1.5rem; text-align: center; width: 1.5rem; }}
    .sx-step-title {{ color: var(--ink); font-size: .88rem; font-weight: 700; min-width: 0; overflow-wrap: anywhere; }}
    .sx-step-tag {{ color: var(--accent); flex: 0 1 auto; font: 700 .78rem {FONT_MONO}; max-width: 100%; overflow-wrap: anywhere; text-align: right; white-space: normal; }}
    .sx-step-expr {{ color: var(--ink); font: .82rem {FONT_MONO}; margin-top: .45rem; max-width: 100%; min-width: 0; overflow-wrap: anywhere; }}
    .sx-step-explanation {{ color: var(--muted); font-size: .78rem; line-height: 1.5; margin-top: .3rem; max-width: 100%; overflow-wrap: anywhere; }}
    /* ---- Result / verification / answer ---- */
    .sx-answer {{ background: var(--accent-soft); border: 1px solid var(--accent-line); border-radius: 12px; box-sizing: border-box; margin-bottom: .45rem; max-width: 100%; min-width: 0; padding: .85rem 1rem; text-align: center; }}
    .sx-answer-label {{ color: var(--accent); font: 700 .68rem {FONT_MONO}; letter-spacing: .1em; text-transform: uppercase; }}
    .sx-answer-value {{ color: var(--accent); font: 800 clamp(1.15rem, 2.4vw, 1.65rem) {FONT_MONO}; line-height: 1.35; margin-top: .3rem; max-width: 100%; min-width: 0; overflow-wrap: anywhere; white-space: pre-line; word-break: normal; }}
    .sx-answer-value-s09 {{ font-size: clamp(1.1rem, 2.5vw, 1.6rem); }}
    .sx-answer-value-compact {{ font-size: clamp(.9rem, 1.4vw, 1.15rem); text-align: left; }}
    .sx-answer-caption {{ color: var(--accent); font-size: .8rem; font-weight: 700; margin-top: .4rem; }}
    .sx-validation-table {{ table-layout: fixed; }}
    .sx-validation-table td {{ max-width: 100%; overflow-wrap: anywhere; word-break: normal; }}
    .sx-validation-table td.sx-key {{ white-space: normal; width: 38%; }}
    .sx-match-yes {{ color: var(--accent); font-weight: 700; }}
    .sx-match-no {{ color: var(--error); font-weight: 700; }}
    .sx-verified-strip {{ background: var(--accent-soft); border: 1px solid var(--accent-line); border-radius: 8px; box-sizing: border-box; color: var(--accent); font-size: .8rem; font-weight: 700; line-height: 1.5; margin: .6rem 0 .45rem; max-width: 100%; min-width: 0; overflow-wrap: anywhere; padding: .5rem .7rem; word-break: normal; }}
    .sx-not-verified-strip {{ background: var(--error-soft); border: 1px solid #f0c9c9; border-radius: 8px; box-sizing: border-box; color: var(--error); font-size: .8rem; font-weight: 700; line-height: 1.5; margin: .6rem 0 .45rem; max-width: 100%; min-width: 0; overflow-wrap: anywhere; padding: .5rem .7rem; word-break: normal; }}
    /* ---- Applicability lists ---- */
    .sx-list-label {{ color: var(--ink); font-size: .78rem; font-weight: 700; margin-bottom: .25rem; margin-top: .6rem; }}
    .sx-list-label:first-child {{ margin-top: 0; }}
    .sx-list {{ color: var(--muted); font-size: .8rem; line-height: 1.6; margin: 0; padding-left: 1.1rem; }}
    /* ---- Chips (Related Sutras) ---- */
    .sx-chip-static {{ background: var(--accent-soft); border: 1px solid var(--accent-line); border-radius: 999px; color: var(--accent); display: inline-block; font-size: .78rem; font-weight: 600; margin: .2rem .3rem .2rem 0; padding: .35rem .8rem; }}
    /* ---- Buttons: force contrast regardless of Streamlit theme ---- */
    .stButton, .stButton button {{ display: flex !important; align-items: center !important; justify-content: center !important; width: 100% !important; min-height: 2.5rem; }}
    .stButton button {{
        background: var(--accent) !important; border: 0 !important; border-radius: 7px !important;
        color: #ffffff !important; font-weight: 700 !important; min-height: 2.5rem; width: 100% !important;
    }}
    .stButton button:hover {{ background: var(--accent-dark) !important; color: #ffffff !important; }}
    .stButton button:focus {{ outline: 2px solid rgba(18,134,111,.35); outline-offset: 2px; }}
    .stButton button p {{ color: #ffffff !important; }}
    .stFormSubmitButton button {{
        background: var(--accent) !important; border: 0 !important; border-radius: 7px !important;
        color: #ffffff !important; font-weight: 700 !important; min-height: 2.7rem; width: 100% !important;
    }}
    .stFormSubmitButton button:hover {{ background: var(--accent-dark) !important; color: #ffffff !important; }}
    .stFormSubmitButton button:focus {{ outline: 2px solid rgba(18,134,111,.35); outline-offset: 2px; }}
    .stFormSubmitButton button p {{ color: #ffffff !important; }}
    .sx-btn-outline .stButton button {{
        background: var(--panel) !important; border: 1px solid var(--line) !important; color: var(--ink) !important;
    }}
    .sx-btn-outline .stButton button:hover {{ background: #f3f6f7 !important; color: var(--ink) !important; }}
    .sx-btn-outline .stButton button p {{ color: var(--ink) !important; }}
    .stDownloadButton > button {{
        background: var(--panel) !important; border: 1px solid var(--line) !important; border-radius: 7px !important;
        color: var(--ink) !important; font-weight: 600 !important; width: 100%;
    }}
    .stDownloadButton > button p {{ color: var(--ink) !important; }}
    /* ---- Native inputs / selects / tabs ---- */
    div[data-testid="stNumberInput"] label {{ color: var(--muted); font-size: .78rem; font-weight: 600; }}
    div[data-testid="stNumberInput"] input {{ background: #fbfdfe; border-color: var(--line); border-radius: 7px; color: var(--ink); font: 1rem {FONT_MONO}; }}
    div[data-testid="stTextInput"] label {{ color: var(--muted); font-size: .78rem; font-weight: 600; }}
    div[data-testid="stTextInput"] input {{ background: #fbfdfe; border-color: var(--line); border-radius: 7px; color: var(--ink); font: 1rem {FONT_MONO}; }}
    div[data-testid="stTextInput"] input::placeholder {{ color: var(--muted); font: .82rem {FONT_SANS}; opacity: 1; }}
    div[data-testid="stSelectbox"] label {{ color: var(--muted); font-size: .78rem; font-weight: 600; }}
    button[data-baseweb="tab"],
    button[data-baseweb="tab"] p,
    button[data-baseweb="tab"] div,
    button[data-baseweb="tab"] span {{
        background: #f5f8fa !important; border: 1px solid var(--line) !important; border-radius: 8px 8px 0 0 !important; color: var(--ink) !important; font-weight: 600 !important; opacity: 1 !important; padding: .6rem 1rem !important; text-shadow: none !important;
    }}
    button[data-baseweb="tab"][aria-selected="true"] {{ background: var(--accent-soft) !important; border-color: var(--accent-line) !important; color: var(--accent) !important; }}
    button[data-baseweb="tab"][aria-selected="true"] p,
    button[data-baseweb="tab"][aria-selected="true"] div,
    button[data-baseweb="tab"][aria-selected="true"] span {{ color: var(--accent) !important; }}
    button[data-baseweb="tab"][aria-selected="false"] {{ color: var(--ink) !important; opacity: 1 !important; }}
    button[data-baseweb="tab"][aria-selected="false"] p,
    button[data-baseweb="tab"][aria-selected="false"] div,
    button[data-baseweb="tab"][aria-selected="false"] span {{ color: var(--ink) !important; opacity: 1 !important; }}
    button[data-baseweb="tab"]:hover,
    button[data-baseweb="tab"]:hover p,
    button[data-baseweb="tab"]:hover div,
    button[data-baseweb="tab"]:hover span {{ color: var(--ink) !important; opacity: 1 !important; }}
    button[data-baseweb="tab"]:focus {{ outline: 2px solid rgba(18,134,111,.35); outline-offset: 2px; }}
    div[data-baseweb="tab-highlight"] {{ background-color: var(--accent) !important; height: 3px !important; }}
    div[role="alert"], div[data-testid="stAlert"], .stAlert {{
        background: #fff7e8 !important; border: 1px solid #d7a33d !important; border-radius: 10px !important; color: #2b1d10 !important;
    }}
    div[role="alert"] *, div[data-testid="stAlert"] *, .stAlert * {{ color: #2b1d10 !important; }}
    div[role="alert"] p, div[data-testid="stAlert"] p, .stAlert p {{ color: #2b1d10 !important; }}
    div[role="alert"] svg, div[data-testid="stAlert"] svg, .stAlert svg {{ fill: #2b1d10 !important; }}
    /* ---- Pipeline diagram ---- */
    .sx-pipeline {{ display: flex; flex-wrap: wrap; gap: .4rem; justify-content: space-between; }}
    .sx-pipe-node {{ background: var(--panel); border: 1px solid var(--line); border-radius: 10px; flex: 1 1 130px; padding: .7rem; text-align: center; }}
    .sx-pipe-icon {{ font-size: 1.2rem; }}
    .sx-pipe-label {{ color: var(--ink); font-size: .72rem; font-weight: 700; margin-top: .25rem; }}
    .sx-pipe-arrow {{ align-self: center; color: var(--line); font-size: 1.1rem; }}
    /* ---- Sutra Library ---- */
    .sx-library-title {{ font-family: Georgia, 'Times New Roman', serif; font-size: 2rem; }}
    .st-key-sx-library-arithmetic {{
        background: linear-gradient(110deg, rgba(232,246,241,.96), rgba(232,246,241,.78));
        border: 1px solid #c9e9df; border-radius: 14px; margin: .35rem 0 .8rem;
        padding: .85rem;
    }}
    .st-key-sx-library-algebraic {{
        background: linear-gradient(110deg, rgba(235,243,255,.96), rgba(235,243,255,.8));
        border: 1px solid #cfe0ff; border-radius: 14px; margin: .35rem 0 .8rem;
        padding: .85rem;
    }}
    .sx-library-heading {{ align-items: center; display: flex; gap: .8rem; margin-bottom: .65rem; }}
    .sx-library-domain-icon {{
        align-items: center; background: #0d9879; border-radius: 50%; color: white;
        display: flex; flex: 0 0 2.8rem; font-size: 1.25rem; font-weight: 800;
        height: 2.8rem; justify-content: center;
    }}
    .st-key-sx-library-algebraic .sx-library-domain-icon {{ background: #347df5; }}
    .sx-library-domain-copy {{ flex: 1; min-width: 0; }}
    .sx-library-domain-title {{ color: #075947; font-size: 1.15rem; font-weight: 800; }}
    .st-key-sx-library-algebraic .sx-library-domain-title {{ color: #123c83; }}
    .sx-library-domain-description {{ color: var(--muted); font-size: .8rem; line-height: 1.4; }}
    .sx-library-count {{
        background: #42c6a6; border-radius: 999px; color: #fff; flex-shrink: 0;
        font-size: .75rem; font-weight: 800; padding: .35rem .75rem;
    }}
    .st-key-sx-library-algebraic .sx-library-count {{ background: #347df5; }}
    [class*="st-key-sx-library-card-"] {{
        background: #fff; border: 1px solid #e0e8ec; border-radius: 10px;
        box-shadow: 0 2px 8px rgba(20,40,50,.035); box-sizing: border-box;
        display: flex; flex-direction: column; height: 245px; min-height: 245px;
        overflow: hidden; padding: .75rem;
    }}
    [class*="st-key-sx-library-card-"] > [data-testid="stElementContainer"]:first-child {{
        flex: 1 1 0; min-height: 0; overflow: hidden;
    }}
    .sx-lib-card {{
        display: flex; flex-direction: column; gap: .35rem; height: 100%; min-height: 0;
    }}
    .sx-library-card-top {{ align-items: center; display: flex; }}
    .sx-library-id {{
        background: #d8f3ea; border-radius: 999px; color: #08765e;
        font: 700 .68rem {FONT_MONO}; padding: .2rem .5rem;
    }}
    .st-key-sx-library-algebraic .sx-library-id {{ background: #dceaff; color: #175bb9; }}
    .sx-library-sanskrit {{ color: var(--ink); font: 700 1.04rem {FONT_DEVANAGARI}; line-height: 1.5; }}
    .sx-library-transliteration {{ color: var(--accent-dark); font-size: .76rem; font-weight: 700; line-height: 1.35; }}
    .st-key-sx-library-algebraic .sx-library-transliteration {{ color: #175bb9; }}
    .sx-library-description {{
        color: #40596b; font-size: .77rem; line-height: 1.45; margin-top: .15rem;
        overflow: hidden; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 3;
    }}
    .sx-library-empty, .sx-library-no-domain-matches {{
        color: var(--muted); font-size: .86rem; padding: .6rem .2rem;
    }}
    .sx-library-empty {{
        background: #fff; border: 1px dashed #cbd7df; border-radius: 10px;
        margin: .5rem 0 .8rem; padding: 1rem;
    }}
    /* ---- Footer ---- */
    .sx-footer {{ color: var(--muted); font-size: .72rem; margin-top: 1.4rem; text-align: center; }}
    @media (max-width: 900px) {{
        .sx-topbar {{ align-items: flex-start; flex-direction: column; gap: .5rem; }}
        .sx-nav {{ flex-wrap: wrap; gap: .5rem; }}
        .block-container {{ padding: .85rem .75rem 1.75rem; }}
        .sx-pipeline {{ flex-direction: column; }}
        .sx-library-title {{ font-size: 1.65rem; }}
        .sx-library-heading {{ align-items: flex-start; flex-wrap: wrap; }}
        .sx-library-count {{ margin-left: 3.6rem; }}
        [class*="st-key-sx-library-card-"] {{ height: 235px; min-height: 235px; }}
    }}
    </style>
    """
    return "\n".join(line for line in raw.splitlines() if line.strip() != "")
