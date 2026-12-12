"""Page-specific styles for the Home page and the Auto Solver.

`page_css()` is injected only by the Home and Auto Solver pages, so no other
page's look changes. Colours come from the CSS variables that
`ui.styles.base_css` already defines.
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
    .st-key-auto_examples details > summary,
    .st-key-auto_examples details > summary:hover,
    .st-key-auto_examples details > summary:active,
    .st-key-auto_examples details > summary:focus,
    .st-key-auto_examples details[open] > summary,
    .st-key-auto_examples details[open] > summary:hover,
    .st-key-auto_examples details[open] > summary:active,
    .st-key-auto_examples details[open] > summary:focus {
        background: #f1f8f6 !important; color: var(--accent-dark) !important;
    }
    .st-key-auto_examples details > summary p,
    .st-key-auto_examples details > summary span { color: var(--accent-dark) !important; font-weight: 700; }
    .st-key-auto_examples details > summary:focus-visible {
        outline: 2px solid var(--accent) !important; outline-offset: -3px;
    }
    .st-key-auto_decision_viewer details {
        background: var(--panel) !important; border: 1px solid var(--accent-line) !important;
        border-radius: 10px !important;
    }
    .st-key-auto_decision_viewer details > summary,
    .st-key-auto_decision_viewer details > summary:hover,
    .st-key-auto_decision_viewer details > summary:active,
    .st-key-auto_decision_viewer details[open] > summary,
    .st-key-auto_decision_viewer details[open] > summary:hover,
    .st-key-auto_decision_viewer details[open] > summary:active {
        background: #f1f8f6 !important; color: var(--accent-dark) !important;
    }
    .st-key-auto_decision_viewer details > summary p,
    .st-key-auto_decision_viewer details > summary span {
        color: var(--accent-dark) !important;
    }
    .st-key-auto_decision_viewer details > summary:focus-visible {
        outline: 2px solid var(--accent) !important; outline-offset: -3px;
    }
    .st-key-auto_decision_viewer [class*="st-key-decision_candidate_selected"],
    .st-key-auto_decision_viewer [class*="st-key-decision_outcome_recommended"] {
        background: #e8f6f1 !important; border: 1px solid #9bd8b8 !important;
        border-radius: 10px !important; margin: .4rem 0; padding: .55rem .7rem;
    }
    .st-key-auto_decision_viewer [class*="st-key-decision_candidate_alternative"] {
        background: #fff !important; border: 1px solid var(--accent-line) !important;
        border-radius: 10px !important; margin: .4rem 0; padding: .55rem .7rem;
    }
    .st-key-auto_decision_viewer [class*="st-key-decision_candidate_ambiguous"],
    .st-key-auto_decision_viewer [class*="st-key-decision_outcome_ambiguous"] {
        background: #fff8e9 !important; border: 1px solid #e3bb62 !important;
        border-radius: 10px !important; margin: .4rem 0; padding: .55rem .7rem;
    }
    .st-key-auto_decision_viewer [class*="st-key-decision_candidate_unselected"],
    .st-key-auto_decision_viewer [class*="st-key-decision_candidate_rejected"],
    .st-key-auto_decision_viewer [class*="st-key-decision_candidate_outside"],
    .st-key-auto_decision_viewer [class*="st-key-decision_outcome_unselected"],
    .st-key-auto_decision_viewer [class*="st-key-decision_outcome_no_match"] {
        background: #f7f9f8 !important; border: 1px solid #dfe6ec !important;
        border-radius: 10px !important; margin: .4rem 0; padding: .55rem .7rem;
    }
    .st-key-auto_decision_viewer [class*="st-key-decision_candidate_error"] {
        background: #fbeeee !important; border: 1px solid #e7b9b9 !important;
        border-radius: 10px !important; margin: .4rem 0; padding: .55rem .7rem;
    }
    .st-key-auto_decision_viewer [data-testid="stText"] span,
    .st-key-auto_decision_viewer [data-testid="stCode"] code {
        color: var(--ink) !important;
    }
    .st-key-auto_decision_viewer [data-testid="stCode"] pre {
        background: #f6faf8 !important; border: 1px solid var(--accent-line) !important;
        border-radius: 8px !important;
    }
    .st-key-auto_decision_viewer .stMarkdownBadge { color: var(--accent-dark) !important; }
    .st-key-auto_decision_viewer [class*="st-key-decision_candidate_rejected"] .stMarkdownBadge,
    .st-key-auto_decision_viewer [class*="st-key-decision_candidate_outside"] .stMarkdownBadge,
    .st-key-auto_decision_viewer [class*="st-key-decision_outcome_no_match"] .stMarkdownBadge {
        color: var(--muted) !important;
    }
    .st-key-auto_decision_viewer [class*="st-key-decision_candidate_error"] .stMarkdownBadge {
        color: #a53d3d !important;
    }
    .st-key-auto_decision_viewer [class*="st-key-decision_candidate_ambiguous"] .stMarkdownBadge,
    .st-key-auto_decision_viewer [class*="st-key-decision_outcome_ambiguous"] .stMarkdownBadge {
        color: #805500 !important;
    }
    .st-key-auto_decision_viewer [class*="st-key-decision_input_card"],
    .st-key-auto_decision_viewer [class*="st-key-decision_pattern_card"] {
        background: #f8fbfa !important; border: 1px solid var(--accent-line) !important;
        border-radius: 9px !important; padding: .4rem .65rem;
    }
    .st-key-auto_decision_viewer [class*="st-key-decision_connector"] {
        color: var(--accent-dark); text-align: center;
    }
    .st-key-auto_decision_viewer [class*="st-key-decision_assessment_grid"] [data-testid="stHorizontalBlock"] {
        display: grid !important; gap: .65rem !important;
        grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
    }
    .st-key-auto_decision_viewer [class*="st-key-decision_assessment_grid"] [data-testid="stColumn"] {
        min-width: 0 !important; width: auto !important; flex: unset !important;
    }
    @media (max-width: 1050px) {
        .st-key-auto_decision_viewer [class*="st-key-decision_assessment_grid"] [data-testid="stHorizontalBlock"] {
            grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
        }
    }
    @media (max-width: 640px) {
        .st-key-auto_decision_viewer [class*="st-key-decision_assessment_grid"] [data-testid="stHorizontalBlock"] {
            grid-template-columns: minmax(0, 1fr) !important;
        }
    }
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

    /* Home dashboard */
    .sxa-home-topline { align-items: center; display: flex; justify-content: space-between; margin: 0 0 .75rem; }
    .sxa-home-trust { align-items: center; display: flex; flex-wrap: wrap; gap: .45rem; }
    .sxa-home-trust span { background: #e2f5ee; border: 1px solid #d0eee3; border-radius: 999px;
                           color: #087454; font-size: .76rem; font-weight: 700; padding: .3rem .7rem; }
    .sxa-home-trust span::first-letter { color: #16a06d; }
    .st-key-home_hero { background: #fff; border: 1px solid #e4efeb; border-radius: 18px;
                        box-shadow: 0 8px 26px rgba(13,62,54,.07); padding: 1.1rem; }
    .st-key-home_hero [data-testid="stColumn"] { min-width: 0 !important; }
    .sxa-hero-title { color: #073f39; font-size: clamp(2.5rem, 4.5vw, 3.8rem); font-weight: 800;
                      letter-spacing: -.045em; line-height: 1; margin: .1rem 0 .45rem; }
    .sxa-hero-title span { color: #0a9b70; }
    .sxa-hero-tag { color: #0b413b; font-size: clamp(1.05rem, 1.6vw, 1.3rem); font-weight: 700;
                    line-height: 1.3; margin-bottom: .55rem; }
    .sxa-hero-text { color: #506a6a; font-size: .9rem; line-height: 1.6; margin-bottom: .75rem; max-width: 34rem; }
    .sxa-hero-art { border-radius: 14px; line-height: 0; overflow: hidden; }
    .sxa-hero-art svg { display: block; height: auto; max-width: 100%; width: 100%; }
    .st-key-home_try_auto .stButton button { border-radius: 999px !important; min-height: 2.6rem; }
    .st-key-home_try_auto .stButton button::after { content: "  →"; }
    .sxa-demo-link { align-items: center; background: #fff; border: 1px solid #0b9870; border-radius: 999px;
                     color: #087454; display: flex; font-size: .85rem; font-weight: 700; justify-content: center;
                     min-height: 2.6rem; text-decoration: none !important; }
    .sxa-demo-link:hover { background: #e8f6f1; }
    .sxa-section-title { color: #123b38; font-size: 1.15rem; font-weight: 800; margin: 1.15rem 0 .15rem; }
    .sxa-section-subtitle { color: var(--muted); font-size: .82rem; margin-bottom: .55rem; }
    .st-key-home_feature_grid [data-testid="stHorizontalBlock"],
    .st-key-home_highlights [data-testid="stHorizontalBlock"] {
        display: grid !important; gap: .75rem; grid-template-columns: repeat(4, minmax(0, 1fr));
    }
    .st-key-home_feature_grid [data-testid="stColumn"],
    .st-key-home_highlights [data-testid="stColumn"] {
        min-width: 0 !important; width: auto !important; flex: unset !important;
    }
    [class*="st-key-home_card_"] {
        background: #fff; border: 1px solid #e0ebe8; border-radius: 14px; box-shadow: 0 3px 12px rgba(20,40,50,.05);
        box-sizing: border-box; display: flex; flex-direction: column; height: 100%; min-height: 10.25rem;
        padding: .85rem .9rem;
    }
    .sxa-home-card-icon { align-items: center; background: #e4f6ef; border-radius: 10px; color: #07875f;
                          display: inline-flex; font-size: 1.2rem; height: 2.35rem; justify-content: center; width: 2.35rem; }
    .sxa-home-card-title { color: #133b38; font-size: .95rem; font-weight: 800; margin: .55rem 0 .15rem; }
    .sxa-home-card-text { color: #5b7172; flex: 1; font-size: .76rem; line-height: 1.45; margin-bottom: .6rem; min-height: 2.2rem; }
    [class*="st-key-home_card_"] .stButton button {
        background: #fff !important; border: 1px solid #b9ded2 !important; border-radius: 8px !important;
        color: #087454 !important; min-height: 2.25rem !important;
    }
    [class*="st-key-home_card_"] .stButton button p { color: #087454 !important; font-size: .8rem; }
    [class*="st-key-home_card_"] .stButton button:hover { background: #e8f6f1 !important; border-color: #0a9b70 !important; }
    .st-key-home_workflow [data-testid="stHorizontalBlock"] {
        display: grid !important; gap: .85rem; grid-template-columns: minmax(0, 1.28fr) minmax(0, 1fr);
    }
    .st-key-home_workflow [data-testid="stColumn"] { min-width: 0 !important; width: auto !important; flex: unset !important; }
    .st-key-home_demo_panel { background: linear-gradient(130deg, #064c42, #00654f); border: 1px solid #0a7158;
                              border-radius: 16px; box-shadow: 0 6px 18px rgba(0,75,60,.13); color: #fff;
                              min-height: 100%; padding: 1rem; }
    .sxa-demo-heading { align-items: center; display: flex; gap: .65rem; margin-bottom: .75rem; }
    .sxa-demo-play { align-items: center; background: #12a875; border: 2px solid #a4f0d2; border-radius: 50%;
                     color: #fff; display: inline-flex; flex: 0 0 2rem; font-size: .75rem; height: 2rem;
                     justify-content: center; width: 2rem; }
    .sxa-demo-title { color: #fff; font-size: 1.05rem; font-weight: 800; }
    .sxa-demo-subtitle { color: #bde8d9; font-size: .73rem; margin-top: .15rem; }
    .sxa-demo-flow { align-items: stretch; display: flex; gap: .25rem; }
    .sxa-demo-stage { align-items: center; background: rgba(235,255,247,.94); border: 1px solid rgba(255,255,255,.55);
                      border-radius: 10px; color: #103a34; display: flex; flex: 1 1 0; flex-direction: column;
                      justify-content: center; min-width: 0; padding: .55rem .35rem; text-align: center; }
    .sxa-demo-stage b { color: #123b38; font-size: clamp(.72rem, 1vw, .95rem); line-height: 1.25; white-space: nowrap; }
    .sxa-demo-stage span { color: #496765; font-size: .62rem; line-height: 1.25; margin-top: .2rem; }
    .sxa-demo-flow > i { align-self: center; color: #c6f5e1; flex: 0 0 auto; font-size: .9rem; font-style: normal; }
    .sxa-demo-stage.sxa-demo-result { background: #0eac73; border-color: #a9f6d5; box-shadow: 0 0 14px rgba(97,255,190,.4); }
    .sxa-demo-stage.sxa-demo-result b, .sxa-demo-stage.sxa-demo-result span { color: #fff; }
    .sxa-demo-note { color: #c2e8dd; font-size: .7rem; margin: .65rem 0 .4rem; }
    .st-key-home_demo_panel .stButton { justify-content: center !important; }
    .st-key-home_demo_panel .stButton button { background: #d8f6eb !important; border-radius: 999px !important;
                                               color: #075343 !important; min-height: 2.3rem !important; width: auto !important; }
    .st-key-home_demo_panel .stButton button p { color: #075343 !important; }
    .st-key-home_how_card { background: #fff; border: 1px solid #dcebe7; border-radius: 16px;
                            box-shadow: 0 4px 14px rgba(20,40,50,.05); height: 100%; padding: 1rem; }
    .sxa-how-heading { align-items: center; color: #102f31; display: flex; font-size: 1.05rem; gap: .6rem; margin-bottom: .65rem; }
    .sxa-how-heading span { align-items: center; background: #e0f6ed; border-radius: 50%; color: #07936a;
                            display: inline-flex; font-size: 1rem; height: 2rem; justify-content: center; width: 2rem; }
    .sxa-how-list { display: grid; gap: .5rem; list-style: none; margin: 0; padding: 0; }
    .sxa-how-list li { align-items: center; color: #344c50; display: flex; font-size: .78rem; gap: .6rem; line-height: 1.4; }
    .sxa-how-list li span { align-items: center; background: #07875f; border-radius: 50%; color: #fff;
                            display: inline-flex; flex: 0 0 1.45rem; font-size: .7rem; font-weight: 800;
                            height: 1.45rem; justify-content: center; width: 1.45rem; }
    .sxa-highlights-title { margin-top: 1.2rem; }
    [class*="st-key-home_highlight_"] { background: #fff; border: 1px solid #e0ebe8; border-radius: 12px;
                                        box-shadow: 0 3px 10px rgba(20,40,50,.04); box-sizing: border-box;
                                        height: 100%; min-height: 7rem; padding: .8rem .85rem; }
    [class*="st-key-home_highlight_"] [data-testid="stMarkdownContainer"] {
        align-items: start; display: grid; gap: .25rem .65rem; grid-template-columns: 2.2rem minmax(0, 1fr);
    }
    .sxa-highlight-icon { align-items: center; background: #e0f6ed; border-radius: 9px; color: #07875f;
                          display: inline-flex; font-size: 1rem; grid-column: 1; grid-row: 1 / span 2; height: 1.9rem;
                          justify-content: center; width: 1.9rem; }
    .sxa-highlight-title { color: #183d3b; font-size: .9rem; font-weight: 800; line-height: 1.25; min-width: 0;
                           overflow-wrap: normal; word-break: normal; }
    .sxa-highlight-text { color: #657879; font-size: .75rem; line-height: 1.4; min-width: 0;
                          overflow-wrap: normal; word-break: normal; }
    @media (max-width: 1100px) {
        .st-key-home_hero [data-testid="stHorizontalBlock"],
        .st-key-home_workflow [data-testid="stHorizontalBlock"] {
            display: grid !important; grid-template-columns: minmax(0, 1fr) !important;
        }
        .st-key-home_hero [data-testid="stColumn"],
        .st-key-home_workflow [data-testid="stColumn"] { min-width: 0 !important; width: auto !important; flex: unset !important; }
        .st-key-home_feature_grid [data-testid="stHorizontalBlock"],
        .st-key-home_highlights [data-testid="stHorizontalBlock"] { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        .sxa-demo-flow { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); }
        .sxa-demo-flow > i { display: none; }
    }
    @media (max-width: 640px) {
        .sxa-home-topline { align-items: flex-start; flex-direction: column; gap: .5rem; }
        .st-key-home_hero, .st-key-home_demo_panel, .st-key-home_how_card { padding: .75rem; }
        .st-key-home_feature_grid [data-testid="stHorizontalBlock"],
        .st-key-home_highlights [data-testid="stHorizontalBlock"] { grid-template-columns: minmax(0, 1fr); }
        .sxa-demo-flow { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        .sxa-hero-title { font-size: 2.55rem; }
    }
    @media (max-width: 760px) { .sxa-problem { font-size: 1.15rem; } .sxa-title { font-size: 1.5rem; } }
"""


def page_css() -> str:
    return f"<style>{_PAGE}</style>"
