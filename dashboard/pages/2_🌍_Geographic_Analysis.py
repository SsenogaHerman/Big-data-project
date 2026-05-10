"""Geographic Analysis page showing patent distribution by country.

This page displays a world map, country rankings, and detailed geographic data.
"""

import streamlit as st
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from dashboard.utils.data_loader import load_top_countries
from dashboard.utils.charts import create_choropleth_map, create_bar_chart
from dashboard.utils.styling import (
    apply_custom_css,
    render_footer,
    render_page_header,
    render_section_header
)
from dashboard.config import COUNTRY_CODE_TO_NAME
from pipeline.exceptions import DatabaseError

# Apply custom styling
apply_custom_css()

# Page title
render_page_header(
    "Geographic Analysis",
    "Review patent distribution across countries and drill into selected regions.",
    "Location Intelligence"
)

# Sidebar
with st.sidebar:
    st.header("Settings")
    st.markdown("### Country Filter")
    
    # Load countries for filter
    try:
        all_countries = load_top_countries(50)
        country_list = ["All Countries"] + all_countries['country'].tolist()
    except:
        country_list = ["All Countries"]
    
    selected_country = st.selectbox(
        "Select a country",
        options=country_list,
        index=0
    )
    
    st.markdown("---")
    st.markdown("### About")
    st.info("""
    This page shows patent distribution across countries.
    Use the country filter to focus on specific regions.
    """)

# Load data with error handling
try:
    with st.spinner("Loading data..."):
        countries = load_top_countries(50)
        # Map country codes to full names for choropleth
        countries['country_name'] = countries['country'].map(COUNTRY_CODE_TO_NAME)
        # Keep original code for filtering, use name for display
        countries['country_code'] = countries['country']
except DatabaseError as e:
    st.error(f"❌ Database Error: {e}")
    st.info("Please ensure the database file exists at the configured path.")
    st.stop()
except Exception as e:
    st.error(f"❌ Error loading data: {e}")
    st.info("Please check the application logs for details.")
    st.stop()

# Filter data if specific country selected
if selected_country != "All Countries":
    countries = countries[countries['country_code'] == selected_country]

# World Map
render_section_header("Global Patent Distribution", "Country-level patent counts on a world map.")

if not countries.empty:
    fig = create_choropleth_map(
        countries,
        locations='country_name',  # Use full country names
        z='patent_count',
        title="Patent Counts by Country",
        height=500
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("⚠️ No data available for the selected country.")

# Top Countries Bar Chart
render_section_header("Top Countries", "Highest patent counts among the selected country set.")

if not countries.empty:
    top_15 = countries.head(15)
    fig = create_bar_chart(
        top_15,
        x='patent_count',
        y='country_name',  # Use full country names
        title="Top 15 Countries",
        orientation='h',
        height=500
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("⚠️ No country data available.")

# Country Details Table
render_section_header("Country Details", "Tabular view of country patent totals.")

if not countries.empty:
    st.dataframe(
        countries[['country_code', 'country_name', 'patent_count']].rename(columns={
            'country_code': 'Code',
            'country_name': 'Country',
            'patent_count': 'Patent Count'
        }),
        use_container_width=True,
        hide_index=True
    )
else:
    st.warning("⚠️ No country data available.")

# Footer
render_footer()
