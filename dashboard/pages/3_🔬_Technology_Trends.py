"""Technology Sector Trends page (Q8) showing WIPO sector analysis.

This page displays technology sector trends over time with YoY growth rates.
"""

import streamlit as st
import sys
from pathlib import Path
import pandas as pd

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from dashboard.utils.data_loader import load_sector_trends
from dashboard.utils.charts import create_multi_line_chart, create_bar_chart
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
    "Technology Sector Trends",
    "Track WIPO technology sectors over time and compare recent year-over-year growth.",
    "Sector Analytics"
)

# Sidebar
with st.sidebar:
    st.header("Settings")
    
    st.markdown("### Year Range")
    year_range = st.slider(
        "Select year range",
        min_value=2000,
        max_value=2023,
        value=(2015, 2023)
    )
    
    st.markdown("### Top N Sectors")
    top_n = st.select_slider(
        "Number of sectors to display",
        options=[3, 5, 10, 15],
        value=5
    )
    
    st.markdown("### Sector Filter")
    # Load data to get available sectors
    try:
        temp_data = load_sector_trends(year_range[0], year_range[1], top_n)
        available_sectors = temp_data['wipo_sector_title'].unique().tolist() if not temp_data.empty else []
    except:
        available_sectors = []
    
    if available_sectors:
        selected_sectors = st.multiselect(
            "Select sectors to display",
            options=available_sectors,
            default=available_sectors
        )
    else:
        selected_sectors = []
    
    st.markdown("---")
    st.markdown("### About")
    st.info("""
    This page shows technology sector trends based on WIPO classification.
    Adjust filters to focus on specific sectors and time periods.
    """)

# Load data with error handling
try:
    with st.spinner("Loading data..."):
        sector_data = load_sector_trends(year_range[0], year_range[1], top_n)
except DatabaseError as e:
    st.error(f"❌ Database Error: {e}")
    st.info("Please ensure the database file exists at the configured path.")
    st.stop()
except Exception as e:
    st.error(f"❌ Error loading data: {e}")
    st.info("Please check the application logs for details.")
    st.stop()

# Filter by selected sectors
if selected_sectors and not sector_data.empty:
    sector_data = sector_data[sector_data['wipo_sector_title'].isin(selected_sectors)]

# Sector Trends Multi-Line Chart
render_section_header("Patent Counts by Sector", f"Sector activity from {year_range[0]} to {year_range[1]}.")

if not sector_data.empty:
    fig = create_multi_line_chart(
        sector_data,
        x='year',
        y='patent_count',
        color='wipo_sector_title',
        title=f"Technology Sector Trends ({year_range[0]}-{year_range[1]})",
        height=500
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("⚠️ No data available for the selected filters.")
    st.info("Try adjusting the year range or sector filters in the sidebar.")

# YoY Growth Rates Bar Chart
render_section_header("Year-over-Year Growth Rates", "Latest available annual growth by sector.")

if not sector_data.empty:
    # Get latest year's growth rates
    latest_year = sector_data['year'].max()
    latest_growth = sector_data[sector_data['year'] == latest_year].copy()
    latest_growth = latest_growth.dropna(subset=['yoy_growth_rate'])
    
    if not latest_growth.empty:
        fig = create_bar_chart(
            latest_growth.sort_values('yoy_growth_rate', ascending=True),
            x='yoy_growth_rate',
            y='wipo_sector_title',
            title=f"YoY Growth Rates ({latest_year})",
            orientation='h',
            height=400
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("⚠️ No growth rate data available for the latest year.")
else:
    st.warning("⚠️ No data available for growth rate analysis.")

# Detailed Data Table
render_section_header("Detailed Sector Data", "Formatted sector counts and growth rates.")

if not sector_data.empty:
    # Format the data for display
    display_data = sector_data.copy()
    display_data['patent_count'] = display_data['patent_count'].apply(lambda x: f"{x:,}")
    display_data['yoy_growth_rate'] = display_data['yoy_growth_rate'].apply(
        lambda x: f"{x:.2f}%" if pd.notna(x) else "N/A"
    )
    
    st.dataframe(
        display_data[['wipo_sector_title', 'year', 'patent_count', 'yoy_growth_rate']],
        use_container_width=True,
        hide_index=True
    )
else:
    st.warning("⚠️ No detailed data available.")

# Footer
render_footer()
