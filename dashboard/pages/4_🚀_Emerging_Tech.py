"""Emerging Technologies page (Q17) showing high-growth CPC classes.

This page identifies and visualizes rapidly growing technology areas.
"""

import streamlit as st
import sys
from pathlib import Path
import pandas as pd

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from dashboard.utils.data_loader import load_emerging_tech
from dashboard.utils.charts import create_pie_chart, create_histogram
from dashboard.utils.styling import (
    apply_custom_css,
    render_footer,
    render_page_header,
    render_section_header
)
from dashboard.config import CPC_SECTIONS
from pipeline.exceptions import DatabaseError

# Apply custom styling
apply_custom_css()

# Page title
render_page_header(
    "Emerging Technologies",
    "Identify high-growth CPC classes using patent volume and year-over-year growth thresholds.",
    "Growth Signals"
)

# Sidebar
with st.sidebar:
    st.header("Settings")
    
    st.markdown("### Growth Threshold")
    growth_threshold = st.select_slider(
        "Minimum YoY growth rate (%)",
        options=[10, 20, 50, 100],
        value=20
    )
    
    st.markdown("### Minimum Patents")
    min_patents = st.select_slider(
        "Minimum patent count",
        options=[50, 100, 200, 500],
        value=100
    )
    
    st.markdown("### Year Filter")
    year = st.selectbox(
        "Select year (or latest)",
        options=["Latest"] + list(range(2023, 2014, -1)),
        index=0
    )
    year_param = None if year == "Latest" else year
    
    st.markdown("### CPC Section Filter")
    # Load data to get available sections
    try:
        temp_data = load_emerging_tech(growth_threshold, min_patents, year_param)
        available_sections = temp_data['cpc_section'].unique().tolist() if not temp_data.empty else []
    except:
        available_sections = []
    
    if available_sections:
        selected_sections = st.multiselect(
            "Select CPC sections",
            options=available_sections,
            default=available_sections
        )
    else:
        selected_sections = []
    
    st.markdown("---")
    st.markdown("### About")
    st.info("""
    This page identifies emerging technologies with high year-over-year growth rates.
    Adjust filters to customize the analysis.
    """)

# Load data with error handling
try:
    with st.spinner("Loading data..."):
        emerging_data = load_emerging_tech(growth_threshold, min_patents, year_param)
except DatabaseError as e:
    st.error(f"❌ Database Error: {e}")
    st.info("Please ensure the database file exists at the configured path.")
    st.stop()
except Exception as e:
    st.error(f"❌ Error loading data: {e}")
    st.info("Please check the application logs for details.")
    st.stop()

# Filter by selected CPC sections
if selected_sections and not emerging_data.empty:
    emerging_data = emerging_data[emerging_data['cpc_section'].isin(selected_sections)]

# Emerging Technologies Table
render_section_header("Top 20 Emerging Technology Classes", "CPC classes matching the selected growth and volume filters.")

if not emerging_data.empty:
    # Prepare display data
    display_data = emerging_data.head(20).copy()
    
    # Add CPC section names
    display_data['cpc_section_name'] = display_data['cpc_section'].map(CPC_SECTIONS)
    
    # Format numbers
    display_data['patent_count_fmt'] = display_data['patent_count'].apply(lambda x: f"{x:,}")
    display_data['prev_year_count_fmt'] = display_data['prev_year_count'].apply(lambda x: f"{x:,}")
    
    # Color code growth rates
    def color_growth_rate(val):
        if pd.isna(val):
            return ""
        if val >= 50:
            return f"background-color: #2ca02c; color: white;"  # Green
        elif val >= 20:
            return f"background-color: #90ee90;"  # Light green
        elif val < 0:
            return f"background-color: #ffcccb;"  # Light red
        return ""
    
    table_data = display_data[['cpc_class', 'cpc_section_name', 'year', 'patent_count_fmt', 'prev_year_count_fmt', 'yoy_growth_rate']].rename(columns={
        'cpc_class': 'CPC Class',
        'cpc_section_name': 'Section',
        'year': 'Year',
        'patent_count_fmt': 'Patent Count',
        'prev_year_count_fmt': 'Previous Year',
        'yoy_growth_rate': 'YoY Growth (%)'
    })

    # Display styled table
    styled_df = table_data.style.map(
        color_growth_rate,
        subset=['YoY Growth (%)']
    )
    
    st.dataframe(
        styled_df,
        use_container_width=True,
        hide_index=True
    )
else:
    st.warning("⚠️ No emerging technologies found with the selected filters.")
    st.info("Try lowering the growth threshold or minimum patents filter.")

# CPC Section Distribution Pie Chart
render_section_header("Distribution Across CPC Sections", "Share of emerging classes by CPC section.")

if not emerging_data.empty:
    # Aggregate by CPC section
    section_dist = emerging_data.groupby('cpc_section').size().reset_index(name='count')
    section_dist['section_name'] = section_dist['cpc_section'].map(CPC_SECTIONS)
    
    fig = create_pie_chart(
        section_dist,
        names='section_name',
        values='count',
        title="Emerging Technologies by CPC Section",
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("⚠️ No data available for section distribution.")

# Growth Rate Histogram
render_section_header("Growth Rate Distribution", "Spread of year-over-year growth rates.")

if not emerging_data.empty:
    fig = create_histogram(
        emerging_data,
        x='yoy_growth_rate',
        title="Distribution of YoY Growth Rates",
        nbins=20,
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("⚠️ No data available for growth rate distribution.")

# Footer
render_footer()
