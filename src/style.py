"""Visual design system for the xT dashboard.

Single source of truth for color tokens, the global CSS chrome, and the
small HTML components (match header, insight chips). See STYLEGUIDE.md for
the rationale. Chart tokens live in ``src/visuals.py`` and mirror these.
"""
import html

import streamlit as st

# Color tokens; roles documented in STYLEGUIDE.md §2. Mirrored in visuals.py.
ACCENT = "#2563eb"
ACCENT_SOFT = "#eff4ff"
INK = "#0f172a"
MUTED = "#64748b"
HAIRLINE = "#e9edf3"
SURFACE = "#ffffff"
CANVAS = "#fbfcfe"
BODY = "#334155"

FONT_STACK = (
    "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, "
    "Helvetica, Arial, sans-serif"
)


def apply_custom_style():
    """Inject the global CSS. Call once, right after ``set_page_config``."""
    st.markdown(
        f"""
        <style>
        html, body, [class*="css"] {{ font-family: {FONT_STACK}; }}
        .stApp {{ background-color: {CANVAS}; }}
        .block-container {{
            padding-top: 2.2rem;
            padding-bottom: 3rem;
            max-width: 1400px;
        }}

        h1, h2, h3 {{
            color: {INK};
            font-weight: 650;
            letter-spacing: -0.015em;
        }}
        h4, h5, h6 {{
            color: {INK};
            font-weight: 600;
            letter-spacing: -0.01em;
        }}
        /* #### markdown headers render as small uppercase caption labels */
        h4 {{
            font-size: 0.72rem !important;
            font-weight: 600 !important;
            letter-spacing: 0.09em !important;
            text-transform: uppercase;
            color: {MUTED} !important;
        }}
        p {{ color: {BODY}; }}

        [data-testid="stSidebar"] {{
            background-color: {SURFACE};
            border-right: 1px solid {HAIRLINE};
        }}
        [data-testid="stSidebar"] > div {{ padding-top: 1.4rem; }}

        hr {{
            border: none;
            border-top: 1px solid {HAIRLINE};
            margin: 1rem 0;
        }}

        [data-testid="stMetric"] {{
            background-color: {SURFACE};
            border: 1px solid {HAIRLINE};
            border-radius: 10px;
            padding: 0.85rem 1rem;
        }}
        [data-testid="stMetricLabel"] {{
            text-transform: uppercase;
            font-size: 0.72rem !important;
            letter-spacing: 0.06em;
            color: {MUTED} !important;
        }}
        [data-testid="stMetricValue"] {{
            color: {INK} !important;
            font-size: 1.6rem !important;
            font-weight: 650;
            letter-spacing: -0.02em;
            font-variant-numeric: tabular-nums;
        }}

        .insight-item {{
            background-color: {SURFACE};
            border: 1px solid {HAIRLINE};
            border-left: 2px solid {ACCENT};
            border-radius: 7px;
            padding: 0.7rem 0.9rem;
            margin-bottom: 0.55rem;
            font-size: 0.86rem;
            line-height: 1.5;
            color: {BODY};
        }}
        .insight-item b {{ color: {INK}; font-weight: 600; }}

        .match-header {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            border-bottom: 1px solid {HAIRLINE};
            padding-bottom: 0.8rem;
            margin-bottom: 1.4rem;
        }}
        .match-header .mh-title {{
            font-size: 1.55rem;
            font-weight: 650;
            letter-spacing: -0.02em;
            color: {INK};
        }}
        .match-header .mh-title .vs {{ color: {MUTED}; font-weight: 400; }}
        .match-header .mh-meta {{
            font-size: 0.8rem;
            color: {MUTED};
            font-variant-numeric: tabular-nums;
            text-align: right;
        }}

        label, [data-testid="stWidgetLabel"] label {{
            font-size: 0.78rem !important;
            font-weight: 600 !important;
            color: {MUTED} !important;
        }}

        [data-testid="stTable"] table {{
            border-collapse: separate;
            border-spacing: 0;
            border: 1px solid {HAIRLINE};
            border-radius: 8px;
            overflow: hidden;
            font-variant-numeric: tabular-nums;
        }}
        [data-testid="stTable"] thead th {{
            background-color: {CANVAS} !important;
            text-transform: uppercase;
            font-size: 0.72rem !important;
            font-weight: 600 !important;
            letter-spacing: 0.05em;
            color: {MUTED} !important;
            border-bottom: 1px solid {HAIRLINE} !important;
        }}
        [data-testid="stTable"] tbody td {{
            font-size: 0.84rem !important;
            border-bottom: 1px solid {HAIRLINE} !important;
            color: {BODY} !important;
        }}
        [data-testid="stTable"] tbody tr:last-child td {{ border-bottom: none !important; }}

        [data-baseweb="tab-list"] {{ background: transparent; gap: 1.2rem; }}
        [data-baseweb="tab"] {{
            background: transparent !important;
            text-transform: uppercase;
            font-size: 0.72rem !important;
            font-weight: 600 !important;
            letter-spacing: 0.08em;
            color: {MUTED} !important;
        }}
        [data-baseweb="tab"][aria-selected="true"] {{ color: {ACCENT} !important; }}
        [data-baseweb="tab-highlight"] {{ background-color: {ACCENT} !important; height: 2px; }}

        [data-testid="stExpander"] {{
            border: 1px solid {HAIRLINE};
            border-radius: 10px;
        }}

        #MainMenu {{ visibility: hidden; }}
        footer {{ visibility: hidden; }}
        [data-testid="stDecoration"] {{ display: none; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_match_header(home, away, meta):
    """Slim flex card: 'HOME vs AWAY' left, muted meta right.

    All inputs are HTML-escaped here; callers pass raw strings.
    """
    home_e = html.escape(str(home))
    away_e = html.escape(str(away))
    meta_e = html.escape(str(meta))
    st.markdown(
        f"""
        <div class="match-header">
          <div class="mh-title">{home_e} <span class="vs">vs</span> {away_e}</div>
          <div class="mh-meta">{meta_e}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_insight(text):
    """Escape ``text``, re-introduce ``**bold**`` as <b>, return chip HTML.

    Render with ``st.markdown(..., unsafe_allow_html=True)``.
    """
    escaped = html.escape(str(text))
    # Re-introduce bold from the original markdown markers (now escaped-safe).
    while "**" in escaped:
        escaped = escaped.replace("**", "<b>", 1)
        escaped = escaped.replace("**", "</b>", 1)
    return f'<div class="insight-item">• {escaped}</div>'
