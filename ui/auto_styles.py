"""Styles for the horizontal navigation, the Home page and the Auto Solver.

`nav_css()` is global but only targets the nav buttons by their widget-key
class (`st-key-nav_*`). `page_css()` is injected only by the Home and Auto
Solver pages, so no other page's look changes. Colours come from the CSS
variables that `ui.styles.base_css` already defines.
"""

NAV_ACTIVE = "#0a4f42"

_NAV = f"""
    [class*="st-key-nav_"] button {{
        border-radius: 8px !important; font-size: .86rem !important; min-height: 2.35rem !important;
        padding: 0 .35rem !important; white-space: nowrap !important;
    }}
    [class*="st-key-nav_"] button p {{
        font-size: clamp(.68rem, 1.02vw, .88rem) !important; overflow: hidden; text-overflow: clip; white-space: nowrap;
    }}
    [class*="st-key-nav_"] button[data-testid="stBaseButton-primary"] {{
        background: {NAV_ACTIVE} !important; box-shadow: inset 0 -3px 0 #7fe0c6 !important;
    }}
    [class*="st-key-nav_"] button[data-testid="stBaseButton-secondary"] {{
        background: var(--accent) !important; opacity: .93;
    }}
    [class*="st-key-nav_"] button[data-testid="stBaseButton-secondary"]:hover {{
        background: var(--accent-dark) !important; opacity: 1;
    }}
"""

_PAGE = """
    .sxa-title { color: var(--ink); font-size: 1.9rem; font-weight: 800; letter-spacing: -.02em; margin: .1rem 0 .1rem; }
    .sxa-sub { color: var(--muted); font-size: .92rem; margin-bottom: .9rem; max-width: 62rem; }
    .sxa-problem { color: var(--ink); font: 700 1.5rem var(--mono, 'JetBrains Mono', Consolas, monospace); margin: .1rem 0 .6rem; overflow-wrap: anywhere; }
    .sxa-head { align-items: center; display: flex; gap: .55rem; margin: 0 0 .65rem; }
    .sxa-num { align-items: center; background: var(--accent); border-radius: 999px; color: #fff; display: inline-flex;
               flex: 0 0 auto; font-size: .78rem; font-weight: 800; height: 1.45rem; justify-content: center; width: 1.45rem; }
    .sxa-head-title { color: var(--ink); font-size: 1rem; font-weight: 800; }
    .sxa-head-sub { color: var(--muted); font-size: .76rem; }

    /* cards built from keyed containers */
    [class*="st-key-auto_card"] { background: var(--panel); border: 1px solid var(--line); border-radius: 12px;
                                  box-shadow: 0 1px 2px rgba(22,35,43,.04); padding: 1rem 1.1rem; }
    .st-key-auto_card_reco { background: var(--accent-soft); border-color: var(--accent-line); }
    .st-key-auto_card_warn { background: #fff8e9; border-color: #e3bb62; }
    .st-key-auto_card_info { background: var(--blue-soft); border-color: #cddcfb; }
    .st-key-auto_card_error { background: var(--error-soft); border-color: #e7b9b9; }
    .st-key-auto_card_answer { background: var(--accent-soft); border-color: var(--accent-line); }

    .sxa-badge { background: var(--accent); border-radius: 999px; color: #fff; display: inline-block; font-size: .68rem;
                 font-weight: 800; letter-spacing: .04em; padding: .22rem .65rem; text-transform: uppercase; }
    .sxa-badge-muted { background: var(--muted); }
    .sxa-sanskrit { color: var(--accent-dark); font-family: 'Noto Sans Devanagari', sans-serif; font-size: 1.55rem; font-weight: 700; line-height: 1.4; }
    .sxa-sanskrit-sm { color: var(--ink); font-family: 'Noto Sans Devanagari', sans-serif; font-size: 1.1rem; font-weight: 700; line-height: 1.4; }
    .sxa-translit { color: var(--accent); font-size: 1rem; font-weight: 600; }
    .sxa-id { background: var(--accent); border-radius: 6px; color: #fff; font-size: .72rem; font-weight: 800; margin-right: .35rem; padding: .1rem .4rem; vertical-align: middle; }
    .sxa-translit-sm { color: var(--muted); font-size: .84rem; font-weight: 600; }
    .sxa-sub-h { color: var(--ink); font-size: .92rem; font-weight: 800; margin: 1rem 0 .4rem; }

    .sxa-why { list-style: none; margin: 0 0 1rem; padding: 0; }
    .sxa-why li { align-items: flex-start; color: var(--ink); display: flex; font-size: .86rem; gap: .55rem; margin: .38rem 0; }
    .sxa-why li span { align-items: center; background: var(--accent); border-radius: 999px; color: #fff; display: inline-flex;
                       flex: 0 0 auto; font-size: .7rem; font-weight: 800; height: 1.25rem; justify-content: center; width: 1.25rem; margin-top: .05rem; }
    .sxa-bullets { color: var(--ink); font-size: .82rem; margin: .1rem 0 0; padding-left: 1.05rem; }
    .sxa-bullets li { margin: .2rem 0; }

    .sxa-table { border-collapse: collapse; font-size: .84rem; width: 100%; }
    .sxa-table td { border-top: 1px solid var(--line); padding: .38rem .15rem; vertical-align: top; }
    .sxa-table tr:first-child td { border-top: 0; }
    .sxa-table td:first-child { color: var(--muted); width: 38%; }
    .sxa-table td:last-child { color: var(--ink); font-family: 'JetBrains Mono', Consolas, monospace; overflow-wrap: anywhere; }
    .sxa-box { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; color: var(--ink);
               font-family: 'JetBrains Mono', Consolas, monospace; font-size: .9rem; margin: .25rem 0 .6rem; overflow-wrap: anywhere; padding: .5rem .65rem; }
    .sxa-label { color: var(--ink); font-size: .8rem; font-weight: 700; margin-top: .5rem; }

    /* examples: light chips, full text, even grid */
    .st-key-auto_examples [data-testid="stExpander"] { background: #f1f8f6; border: 1px solid var(--accent-line); border-radius: 10px; margin-bottom: .55rem; }
    .st-key-auto_examples [data-testid="stExpander"] summary p { color: var(--ink); font-weight: 700; }
    .st-key-auto_examples .stButton button { background: var(--panel) !important; border: 1px solid var(--accent-line) !important; color: var(--ink) !important;
        font: 600 .84rem 'JetBrains Mono', Consolas, monospace !important; height: auto !important; line-height: 1.3;
        min-height: 2.5rem !important; padding: .45rem .6rem !important; white-space: normal !important; overflow-wrap: anywhere; }
    .st-key-auto_examples .stButton button p { color: var(--ink) !important; font: inherit !important; white-space: normal !important; }
    .st-key-auto_examples .stButton button:hover { background: var(--accent-soft) !important; border-color: var(--accent) !important; }

    /* secondary / outline actions */
    [class*="st-key-auto_outline"] .stButton button, [class*="st-key-auto_outline"] .stDownloadButton button {
        background: var(--panel) !important; border: 1.5px solid var(--accent) !important; color: var(--accent-dark) !important; }
    [class*="st-key-auto_outline"] .stButton button p, [class*="st-key-auto_outline"] .stDownloadButton button p { color: var(--accent-dark) !important; }
    [class*="st-key-auto_outline"] .stButton button:hover { background: var(--accent-soft) !important; }
    [class*="st-key-auto_alt"] .stButton button { background: #eaf2ff !important; border: 1.5px solid #9fbdf2 !important; color: #1b4fa8 !important; }
    [class*="st-key-auto_alt"] .stButton button p { color: #1b4fa8 !important; }
    [class*="st-key-auto_alt"] .stButton button:hover { background: #d9e8ff !important; }
    .st-key-auto_card_alts { padding-bottom: 1.4rem; }
    [class*="st-key-auto_alt_"] { border-top: 1px solid var(--line); padding-top: .7rem; margin-top: .5rem; }

    /* input row */
    .st-key-auto_card_input [data-testid="stTextInput"] input { font: 600 1rem 'JetBrains Mono', Consolas, monospace; min-height: 2.7rem; }
    .st-key-auto_card_input [data-testid="stForm"] { border: 0; padding: 0; }

    .st-key-auto_final_answer .sx-card-head { display: none; }
    .st-key-auto_final_answer .sx-answer { margin-top: 0; }
    .st-key-auto_card_info .stButton { margin: .35rem 0 .9rem; }
    .st-key-auto_card_error [data-testid="stHorizontalBlock"] { margin-top: .8rem; }
    .st-key-auto_outline_change { margin-bottom: .6rem; }
    .sxa-chip { background: var(--blue-soft); border: 1px solid #cddcfb; border-radius: 8px; color: #1b4fa8; display: inline-block;
                font-size: .8rem; font-weight: 700; padding: .4rem .75rem; }
    .sxa-valid { border-collapse: collapse; font-size: .9rem; width: 100%; }
    .sxa-valid td { border-top: 1px solid var(--line); padding: .5rem .2rem; vertical-align: top; }
    .sxa-valid tr:first-child td { border-top: 0; }
    .sxa-valid td:first-child { color: var(--muted); width: 42%; }
    .sxa-valid td:last-child { color: var(--ink); font-family: 'JetBrains Mono', Consolas, monospace; font-weight: 700; overflow-wrap: anywhere; text-align: right; }
    .sxa-ok { color: var(--accent) !important; } .sxa-bad { color: var(--error) !important; } .sxa-na { color: #8a6a14 !important; }
    .sxa-note { border-radius: 8px; font-size: .82rem; margin-top: .6rem; padding: .55rem .7rem; }
    .sxa-note-ok { background: var(--accent-soft); border: 1px solid var(--accent-line); color: var(--ink); }
    .sxa-note-bad { background: var(--error-soft); border: 1px solid #e7b9b9; color: var(--ink); }
    .sxa-note-na { background: #fff8e9; border: 1px solid #e3bb62; color: var(--ink); }
    .sxa-err-title { color: #a33a3a; font-size: 1.05rem; font-weight: 800; margin-bottom: .3rem; }
    .sxa-warn-title { color: #7a5a0a; font-size: 1.02rem; font-weight: 800; margin-bottom: .3rem; }
    .sxa-info-title { color: #1b4fa8; font-size: 1.02rem; font-weight: 800; margin-bottom: .3rem; }
    .sxa-text { color: var(--ink); font-size: .88rem; margin-bottom: .45rem; }
    .sxa-small { color: var(--muted); font-size: .78rem; }

    @media (prefers-color-scheme: dark) {
        [data-testid="stDialog"] [role="dialog"] {
            background: #171b20 !important; color: #e6edf3;
        }
        [data-testid="stDialog"] [role="dialog"] [data-testid="stMarkdownContainer"] {
            color: #e6edf3;
        }
        [data-testid="stDialog"] .sxa-sub-h,
        [data-testid="stDialog"] .sxa-sanskrit,
        [data-testid="stDialog"] .sxa-translit {
            color: #55d2b3 !important;
        }
        [data-testid="stDialog"] .sxa-text,
        [data-testid="stDialog"] .sxa-label,
        [data-testid="stDialog"] .sxa-bullets,
        [data-testid="stDialog"] .sxa-bullets li,
        [data-testid="stDialog"] .sxa-small {
            color: #c4cbd2 !important;
        }
        [data-testid="stDialog"] button[aria-label="Close"] {
            color: #e6edf3 !important;
        }
    }

    /* home */
    .sxa-hero-title { color: var(--ink); font-size: clamp(2rem, 4vw, 2.7rem); font-weight: 800; letter-spacing: -.02em; line-height: 1.15; margin: .6rem 0 .3rem; }
    .sxa-hero-title span { color: var(--accent); }
    .sxa-hero-tag { color: var(--ink); font-size: 1.15rem; font-weight: 600; margin-bottom: .6rem; }
    .sxa-hero-text { color: var(--muted); font-size: .95rem; margin-bottom: 1.1rem; max-width: 34rem; }
    [class*="st-key-home_card"] { background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: .9rem 1rem; height: 100%; }
    .sxa-home-card-title { color: var(--ink); font-size: 1rem; font-weight: 800; margin: .2rem 0 .1rem; }
    .sxa-home-card-text { color: var(--muted); font-size: .8rem; margin-bottom: .55rem; min-height: 2.3rem; }
    .sxa-home-icon { align-items: center; background: var(--accent-soft); border-radius: 8px; color: var(--accent); display: inline-flex;
                     font-size: 1.1rem; height: 2.1rem; justify-content: center; width: 2.1rem; }
    .sxa-hero-art { text-align: center; }
    .sxa-hero-art svg { max-width: 100%; height: auto; }
    @media (max-width: 760px) { .sxa-problem { font-size: 1.15rem; } .sxa-title { font-size: 1.5rem; } }
"""


# The top bar is a row of (brand | nav | badge) columns, and the nav is a nested row of
# one column per button. Both are found through the nav buttons' key class, so the rules
# below cannot touch any other columns in the app.
_TOP = (
    'div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_"])'
    ':not(:has(> [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [class*="st-key-nav_"]))'
)
_ROW = 'div[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [class*="st-key-nav_"])'

_NAV_RESPONSIVE = (
    "@media (max-width: 1150px) {"
    f" {_TOP} {{ flex-wrap: wrap !important; row-gap: .4rem; }}"
    f" {_TOP} > [data-testid=\"stColumn\"] {{ flex: 1 1 100% !important; min-width: 100% !important; }}"
    "}"
    "@media (max-width: 640px) {"
    f" {_ROW} {{ flex-wrap: wrap !important; row-gap: .35rem; }}"
    f" {_ROW} > [data-testid=\"stColumn\"] {{ flex: 1 1 30% !important; min-width: 30% !important; }}"
    "}"
)


def nav_css() -> str:
    return f"<style>{_NAV}{_NAV_RESPONSIVE}</style>"


def page_css() -> str:
    return f"<style>{_PAGE}</style>"
