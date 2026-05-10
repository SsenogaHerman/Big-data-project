"""Styling helpers for the Streamlit dashboard.

The functions in this module only render presentation markup and CSS. Data
loading, filtering, and analytics logic remain in the page modules.
"""

import html

import streamlit as st


def apply_custom_css():
    """Apply custom CSS styling to Streamlit app."""
    st.markdown("""
        <style>
        :root {
            --bg: #f6f8fb;
            --surface: #ffffff;
            --surface-soft: #f9fbfd;
            --border: #dde5ef;
            --text: #172033;
            --muted: #637083;
            --primary: #176b87;
            --primary-dark: #0f4c5c;
            --accent: #d97706;
            --success: #15803d;
            --shadow: 0 16px 40px rgba(23, 32, 51, 0.08);
        }

        html, body, [data-testid="stAppViewContainer"] {
            background: var(--bg);
            color: var(--text);
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }

        .block-container {
            max-width: 1240px;
            padding-top: 1.6rem;
            padding-bottom: 2.5rem;
        }

        [data-testid="stSidebar"] {
            background: #0f172a;
            border-right: 1px solid rgba(255, 255, 255, 0.08);
        }

        [data-testid="stSidebar"] * {
            color: #e5eef8;
        }

        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] .stCaptionContainer {
            color: #c7d2df;
        }

        [data-testid="stSidebar"] [data-testid="stAlert"] {
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 8px;
        }

        [data-testid="stSidebar"] [data-testid="stSliderTickBarMin"],
        [data-testid="stSidebar"] [data-testid="stSliderTickBarMax"] {
            color: #c7d2df;
        }

        .dashboard-hero {
            background:
                linear-gradient(135deg, rgba(23, 107, 135, 0.96), rgba(15, 76, 92, 0.94)),
                radial-gradient(circle at top right, rgba(217, 119, 6, 0.35), transparent 36%);
            border: 1px solid rgba(255, 255, 255, 0.22);
            border-radius: 8px;
            padding: 2rem;
            margin: 0.25rem 0 1.5rem;
            box-shadow: var(--shadow);
        }

        .dashboard-eyebrow {
            color: #fbbf24;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.08rem;
            margin-bottom: 0.5rem;
            text-transform: uppercase;
        }

        .dashboard-title {
            color: #ffffff;
            font-size: clamp(2rem, 4vw, 3rem);
            font-weight: 760;
            line-height: 1.05;
            margin: 0;
        }

        .dashboard-subtitle {
            color: #d8e8ef;
            font-size: 1rem;
            line-height: 1.6;
            margin: 0.8rem 0 0;
            max-width: 760px;
        }

        .section-title {
            color: var(--text);
            font-size: 1.35rem;
            font-weight: 720;
            margin: 1.35rem 0 0.75rem;
        }

        .section-caption {
            color: var(--muted);
            font-size: 0.94rem;
            margin: -0.35rem 0 1rem;
        }

        .metric-card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-left: 4px solid var(--primary);
            border-radius: 8px;
            box-shadow: 0 12px 30px rgba(23, 32, 51, 0.07);
            min-height: 118px;
            padding: 1rem 1.05rem;
        }

        .metric-label {
            color: var(--muted);
            font-size: 0.82rem;
            font-weight: 700;
            letter-spacing: 0.04rem;
            text-transform: uppercase;
        }

        .metric-value {
            color: var(--text);
            font-size: 2rem;
            font-weight: 780;
            line-height: 1.15;
            margin-top: 0.55rem;
            overflow-wrap: anywhere;
        }

        .metric-note {
            color: var(--muted);
            font-size: 0.82rem;
            margin-top: 0.45rem;
        }

        div[data-testid="stPlotlyChart"],
        div[data-testid="stDataFrame"],
        div[data-testid="stTable"] {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 8px;
            box-shadow: 0 12px 30px rgba(23, 32, 51, 0.06);
            padding: 0.7rem;
        }

        div[data-testid="stDataFrame"] {
            padding: 0.35rem;
        }

        div[data-testid="stAlert"] {
            border-radius: 8px;
        }

        h1, h2, h3 {
            color: var(--text);
            letter-spacing: 0;
        }

        hr {
            border: none;
            border-top: 1px solid var(--border);
            margin: 1.25rem 0;
        }

        .stButton > button,
        [data-testid="stBaseButton-secondary"] {
            border-radius: 8px;
            border: 1px solid var(--border);
            box-shadow: none;
        }

        .dashboard-footer {
            color: var(--muted);
            font-size: 0.88rem;
            padding: 1rem 0 0.25rem;
            text-align: center;
        }

        @media (max-width: 760px) {
            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
            }

            .dashboard-hero {
                padding: 1.35rem;
            }

            .metric-value {
                font-size: 1.65rem;
            }
        }
        </style>
    """, unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str, eyebrow: str = "Patent Intelligence"):
    """Render the modern dashboard page header."""
    st.markdown(
        f"""
        <section class="dashboard-hero">
            <div class="dashboard-eyebrow">{html.escape(eyebrow)}</div>
            <h1 class="dashboard-title">{html.escape(title)}</h1>
            <p class="dashboard-subtitle">{html.escape(subtitle)}</p>
        </section>
        """,
        unsafe_allow_html=True
    )


def render_section_header(title: str, caption: str = ""):
    """Render a consistent section heading."""
    caption_markup = f'<p class="section-caption">{html.escape(caption)}</p>' if caption else ""
    st.markdown(
        f"""
        <div class="section-title">{html.escape(title)}</div>
        {caption_markup}
        """,
        unsafe_allow_html=True
    )


def render_metric_card(label: str, value: str, note: str = ""):
    """Render a metric in a compact card."""
    note_markup = f'<div class="metric-note">{html.escape(note)}</div>' if note else ""
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{html.escape(label)}</div>
            <div class="metric-value">{html.escape(value)}</div>
            {note_markup}
        </div>
        """,
        unsafe_allow_html=True
    )


def render_footer():
    """Render the shared dashboard footer."""
    st.markdown(
        '<div class="dashboard-footer">Data source: USPTO PatentsView | Built with Streamlit</div>',
        unsafe_allow_html=True
    )
