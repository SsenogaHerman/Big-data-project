"""Home page of the Patent Intelligence Dashboard.

This is the main entry point and landing page showing high-level statistics,
patent trends, and top countries.
"""

import streamlit as st
from utils.data_loader import (
    load_database_stats,
    load_patent_trends,
    load_top_countries
)
from utils.charts import create_line_chart, create_bar_chart
from utils.styling import (
    apply_custom_css,
    render_footer,
    render_metric_card,
    render_page_header,
    render_section_header
)
from config import COUNTRY_CODE_TO_NAME
from pipeline.exceptions import DatabaseError

# Page configuration
st.set_page_config(
    page_title="Patent Intelligence Dashboard",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply custom styling
apply_custom_css()

# Title
render_page_header(
    "Patent Intelligence Dashboard",
    "Explore USPTO patent activity across contributors, geographies, sectors, and emerging technology classes."
)

# First-run notice
if 'first_load' not in st.session_state:
    st.session_state.first_load = True
    st.info("""
    ℹ️ **First-time loading**: The initial load may take 30-60 seconds as we query the database 
    and build the cache. Subsequent visits will be much faster (cached for 1 hour).
    """)

# Sidebar
with st.sidebar:
    st.header("Settings")
    st.markdown("### Year Range")
    year_range = st.slider(
        "Select year range",
        min_value=2000,
        max_value=2023,
        value=(2010, 2023)
    )
    
    st.markdown("---")
    st.markdown("### About")
    st.info("""
    This dashboard provides interactive visualizations of patent data including:
    - Database statistics
    - Technology trends
    - Emerging technologies
    - Geographic analysis
    """)

# Load data with error handling
try:
    with st.spinner("Loading database statistics and patent trends... (first load may take 30-60 seconds)"):
        stats = load_database_stats()
        trends = load_patent_trends(year_range[0], year_range[1])
        countries = load_top_countries(10)
        # Map country codes to full names
        countries['country_name'] = countries['country'].map(COUNTRY_CODE_TO_NAME)
except DatabaseError as e:
    st.error(f"❌ Database Error: {e}")
    st.info("Please ensure the database file exists at the configured path.")
    st.stop()
except Exception as e:
    st.error(f"❌ Error loading data: {e}")
    st.info("Please check the application logs for details.")
    st.stop()

# KPI Cards
render_section_header("Key Metrics", "Snapshot of the mapped patent database.")
col1, col2, col3, col4 = st.columns(4)

with col1:
    render_metric_card("Total Patents", f"{stats['patents']:,}", "Granted and mapped records")

with col2:
    render_metric_card("Total Inventors", f"{stats['inventors']:,}", "Unique inventor entities")

with col3:
    render_metric_card("Total Companies", f"{stats['companies']:,}", "Assignee organizations")

with col4:
    render_metric_card("Total Locations", f"{stats['locations']:,}", "Geographic records")

# Patent Trends Chart
render_section_header("Patent Filing Trends", f"Annual filings from {year_range[0]} to {year_range[1]}.")
if not trends.empty:
    fig = create_line_chart(
        trends,
        x='year',
        y='patent_count',
        title=f"Patent Filings ({year_range[0]}-{year_range[1]})",
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("⚠️ No data available for the selected year range.")
    st.info("Try adjusting the year range filter in the sidebar.")
# Top Countries Chart
render_section_header("Top Countries", "Leading countries by patent count.")
if not countries.empty:
    fig = create_bar_chart(
        countries,
        x='patent_count',
        y='country_name',  # Use full country names
        title="Top 10 Countries",
        orientation='h',
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("⚠️ No country data available.")
# Database Statistics Table
render_section_header("Database Statistics", "Record counts across entity and relationship tables.")
col1, col2 = st.columns(2)

with col1:
    st.markdown("### Entity Tables")
    entity_stats = {
        'Table': ['Patents', 'Inventors', 'Companies', 'Locations'],
        'Records': [
            f"{stats['patents']:,}",
            f"{stats['inventors']:,}",
            f"{stats['companies']:,}",
            f"{stats['locations']:,}"
        ]
    }
    st.table(entity_stats)

with col2:
    st.markdown("### Relationship Tables")
    rel_stats = {
        'Table': ['Patent-Inventors', 'Patent-Companies'],
        'Records': [
            f"{stats.get('patent_inventors', 0):,}",
            f"{stats.get('patent_companies', 0):,}"
        ]
    }
    st.table(rel_stats)

# Footer
render_footer()
