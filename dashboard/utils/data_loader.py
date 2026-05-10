"""Data loader module with cached wrappers around AnalyticsEngine.

This module provides cached functions for loading patent analytics data,
minimizing database queries through Streamlit's caching mechanisms.
"""

import streamlit as st
from pathlib import Path
import sys
from typing import Optional, Dict
import pandas as pd

# Add parent directory to path to import pipeline modules
sys.path.append(str(Path(__file__).parent.parent.parent))

from pipeline.analytics import AnalyticsEngine
from dashboard.config import DB_PATH


@st.cache_resource
def get_analytics_engine():
    """Get cached analytics engine instance.
    
    This function creates a singleton AnalyticsEngine instance that is
    shared across all sessions and never expires.
    
    Returns:
        AnalyticsEngine: Cached analytics engine instance
    """
    return AnalyticsEngine(DB_PATH)


@st.cache_data(ttl=3600)
def load_database_stats() -> Dict[str, int]:
    """Load database statistics (cached for 1 hour).
    
    Returns:
        Dict[str, int]: Dictionary with table names and record counts
    """
    engine = get_analytics_engine()
    return engine.get_database_stats()


@st.cache_data(ttl=3600)
def load_patent_trends(start_year: Optional[int] = None, end_year: Optional[int] = None) -> pd.DataFrame:
    """Load patent trends by year (cached for 1 hour).
    
    Args:
        start_year: Optional start year filter (inclusive)
        end_year: Optional end year filter (inclusive)
        
    Returns:
        pd.DataFrame: DataFrame with columns: year, patent_count
    """
    engine = get_analytics_engine()
    return engine.patent_trends_by_year(start_year, end_year)


@st.cache_data(ttl=3600)
def load_top_inventors(n: int = 20) -> pd.DataFrame:
    """Load top N inventors (cached for 1 hour).
    
    Args:
        n: Number of top inventors to return
        
    Returns:
        pd.DataFrame: DataFrame with columns: inventor_id, name, patent_count
    """
    engine = get_analytics_engine()
    return engine.top_inventors(n)


@st.cache_data(ttl=3600)
def load_top_companies(n: int = 20) -> pd.DataFrame:
    """Load top N companies (cached for 1 hour).
    
    Args:
        n: Number of top companies to return
        
    Returns:
        pd.DataFrame: DataFrame with columns: company_id, name, patent_count
    """
    engine = get_analytics_engine()
    return engine.top_companies(n)


@st.cache_data(ttl=3600)
def load_top_countries(n: int = 50) -> pd.DataFrame:
    """Load top N countries (cached for 1 hour).
    
    Args:
        n: Number of top countries to return
        
    Returns:
        pd.DataFrame: DataFrame with columns: country, patent_count
    """
    engine = get_analytics_engine()
    return engine.top_countries(n)


@st.cache_data(ttl=3600)
def load_sector_trends(
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
    top_n: Optional[int] = None
) -> pd.DataFrame:
    """Load technology sector trends (cached for 1 hour).
    
    Args:
        start_year: Optional start year filter (inclusive)
        end_year: Optional end year filter (inclusive)
        top_n: Optional limit to top N sectors by total patent count
        
    Returns:
        pd.DataFrame: DataFrame with columns: wipo_sector_title, year, patent_count, yoy_growth_rate
    """
    engine = get_analytics_engine()
    return engine.technology_sector_trends(start_year, end_year, top_n)


@st.cache_data(ttl=3600)
def load_emerging_tech(
    growth_threshold: float = 20.0,
    min_patents: int = 100,
    year: Optional[int] = None
) -> pd.DataFrame:
    """Load emerging technologies (cached for 1 hour).
    
    Args:
        growth_threshold: Minimum YoY growth rate percentage
        min_patents: Minimum patent count in current year
        year: Optional specific year to analyze
        
    Returns:
        pd.DataFrame: DataFrame with columns: cpc_class, cpc_section, year, patent_count, 
                     prev_year_count, yoy_growth_rate
    """
    engine = get_analytics_engine()
    return engine.emerging_technologies(growth_threshold, min_patents, year)
