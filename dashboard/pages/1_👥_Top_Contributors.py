"""Top Contributors page showing rankings of inventors and companies.

This page displays sortable tables and charts of the most prolific
patent contributors.
"""

import streamlit as st
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from dashboard.utils.data_loader import load_top_inventors, load_top_companies
from dashboard.utils.charts import create_bar_chart
from dashboard.utils.styling import (
    apply_custom_css,
    render_footer,
    render_page_header,
    render_section_header
)
from pipeline.exceptions import DatabaseError

# Apply custom styling
apply_custom_css()

# Page title
render_page_header(
    "Top Contributors",
    "Compare the most prolific inventors and companies in the mapped patent dataset.",
    "Contributor Rankings"
)

# Sidebar
with st.sidebar:
    st.header("Settings")
    st.markdown("### Number of Results")
    n = st.select_slider(
        "Select number of top contributors",
        options=[10, 20, 50, 100],
        value=20
    )
    
    st.markdown("---")
    st.markdown("### About")
    st.info("""
    This page shows rankings of inventors and companies by patent count.
    Use the slider to adjust the number of results displayed.
    """)

# Load data with error handling
try:
    with st.spinner(f"Loading top {n} inventors and companies... (first load may take 10-20 seconds)"):
        inventors = load_top_inventors(n)
        companies = load_top_companies(n)
except DatabaseError as e:
    st.error(f"❌ Database Error: {e}")
    st.info("Please ensure the database file exists at the configured path.")
    st.stop()
except Exception as e:
    st.error(f"❌ Error loading data: {e}")
    st.info("Please check the application logs for details.")
    st.stop()

# Top Inventors Section
render_section_header(f"Top {n} Inventors", "Ranked by patent count.")

if not inventors.empty:
    # Display table
    st.dataframe(
        inventors[['name', 'patent_count']],
        use_container_width=True,
        hide_index=True
    )
    
    # Display bar chart using the same N value
    render_section_header(f"Top {min(n, len(inventors))} Inventors Chart")
    fig = create_bar_chart(
        inventors,
        x='patent_count',
        y='name',
        title=f"Top {min(n, len(inventors))} Inventors",
        orientation='h',
        height=max(400, min(n, len(inventors)) * 25)  # Dynamic height
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("⚠️ No inventor data available.")

# Top Companies Section
render_section_header(f"Top {n} Companies", "Ranked by patent count.")

if not companies.empty:
    # Display table
    st.dataframe(
        companies[['name', 'patent_count']],
        use_container_width=True,
        hide_index=True
    )
    
    # Display bar chart using the same N value
    render_section_header(f"Top {min(n, len(companies))} Companies Chart")
    fig = create_bar_chart(
        companies,
        x='patent_count',
        y='name',
        title=f"Top {min(n, len(companies))} Companies",
        orientation='h',
        height=max(400, min(n, len(companies)) * 25)  # Dynamic height
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("⚠️ No company data available.")

# Footer
render_footer()
