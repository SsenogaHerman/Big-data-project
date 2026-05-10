"""Chart creation functions using Plotly.

This module provides factory functions for creating consistent, interactive
Plotly visualizations used throughout the dashboard.
"""

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from typing import Optional
from dashboard.config import COLORS, SECTOR_COLORS


CHART_COLOR_SEQUENCE = [
    COLORS['primary'],
    COLORS['secondary'],
    COLORS['success'],
    COLORS['info'],
    COLORS['warning'],
    '#6f42c1',
    '#8c564b',
]


def _apply_common_layout(fig: go.Figure, height: int, hovermode: Optional[str] = None) -> go.Figure:
    """Apply shared visual styling to Plotly figures."""
    fig.update_layout(
        height=height,
        template='plotly_white',
        font=dict(family='Inter, Segoe UI, Arial, sans-serif', color='#172033', size=13),
        title=dict(font=dict(size=18, color='#172033'), x=0.01, xanchor='left'),
        margin=dict(l=24, r=24, t=58, b=34),
        plot_bgcolor='#ffffff',
        paper_bgcolor='#ffffff',
        hovermode=hovermode,
        hoverlabel=dict(bgcolor='#172033', font_size=12, font_color='#ffffff'),
        legend=dict(
            bgcolor='rgba(255,255,255,0)',
            borderwidth=0,
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1
        ),
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor='#e7edf4',
        zeroline=False,
        linecolor='#cbd5e1',
        tickfont=dict(color='#637083')
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor='#e7edf4',
        zeroline=False,
        linecolor='#cbd5e1',
        tickfont=dict(color='#637083')
    )
    return fig


def create_line_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: Optional[str] = None,
    title: str = "",
    height: int = 400
) -> go.Figure:
    """Create an interactive line chart.
    
    Args:
        df: DataFrame with data to plot
        x: Column name for x-axis
        y: Column name for y-axis
        color: Optional column name for color grouping
        title: Chart title
        height: Chart height in pixels
        
    Returns:
        go.Figure: Plotly figure object
    """
    if color:
        fig = px.line(df, x=x, y=y, color=color, title=title, color_discrete_sequence=CHART_COLOR_SEQUENCE)
    else:
        fig = px.line(df, x=x, y=y, title=title, color_discrete_sequence=CHART_COLOR_SEQUENCE)
    
    fig.update_traces(line=dict(width=3), mode='lines+markers', marker=dict(size=7))
    _apply_common_layout(fig, height, hovermode='x unified')
    return fig


def create_bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str = "",
    orientation: str = 'v',
    height: int = 400
) -> go.Figure:
    """Create an interactive bar chart.
    
    Args:
        df: DataFrame with data to plot
        x: Column name for x-axis
        y: Column name for y-axis
        title: Chart title
        orientation: 'v' for vertical, 'h' for horizontal
        height: Chart height in pixels
        
    Returns:
        go.Figure: Plotly figure object
    """
    fig = px.bar(
        df,
        x=x,
        y=y,
        title=title,
        orientation=orientation,
        color_discrete_sequence=[COLORS['primary']]
    )
    
    fig.update_traces(marker_line_width=0, opacity=0.9)
    _apply_common_layout(fig, height)
    return fig


def create_pie_chart(
    df: pd.DataFrame,
    names: str,
    values: str,
    title: str = "",
    height: int = 400
) -> go.Figure:
    """Create an interactive pie chart.
    
    Args:
        df: DataFrame with data to plot
        names: Column name for slice labels
        values: Column name for slice values
        title: Chart title
        height: Chart height in pixels
        
    Returns:
        go.Figure: Plotly figure object
    """
    fig = px.pie(
        df,
        names=names,
        values=values,
        title=title,
        color_discrete_sequence=CHART_COLOR_SEQUENCE
    )
    fig.update_traces(textposition='inside', textinfo='percent+label', marker=dict(line=dict(color='#ffffff', width=2)))
    _apply_common_layout(fig, height)
    return fig


def create_choropleth_map(
    df: pd.DataFrame,
    locations: str,
    z: str,
    title: str = "",
    height: int = 500
) -> go.Figure:
    """Create a world map choropleth.
    
    Args:
        df: DataFrame with data to plot
        locations: Column name for country names
        z: Column name for values to color by
        title: Chart title
        height: Chart height in pixels
        
    Returns:
        go.Figure: Plotly figure object
    """
    fig = px.choropleth(
        df,
        locations=locations,
        locationmode='country names',
        color=z,
        title=title,
        color_continuous_scale=[[0, '#e0f2fe'], [0.5, '#176b87'], [1, '#0f4c5c']]
    )
    
    fig.update_layout(
        height=height,
        template='plotly_white',
        font=dict(family='Inter, Segoe UI, Arial, sans-serif', color='#172033', size=13),
        title=dict(font=dict(size=18, color='#172033'), x=0.01, xanchor='left'),
        margin=dict(l=16, r=16, t=58, b=16),
        paper_bgcolor='#ffffff',
        geo=dict(
            showframe=False,
            showcoastlines=True,
            coastlinecolor='#cbd5e1',
            bgcolor='#ffffff',
            landcolor='#f8fafc',
            projection_type='natural earth'
        )
    )
    return fig


def create_multi_line_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str,
    title: str = "",
    height: int = 400
) -> go.Figure:
    """Create a multi-series line chart with legend toggling.
    
    Args:
        df: DataFrame with data to plot
        x: Column name for x-axis
        y: Column name for y-axis
        color: Column name for series grouping
        title: Chart title
        height: Chart height in pixels
        
    Returns:
        go.Figure: Plotly figure object
    """
    fig = px.line(
        df,
        x=x,
        y=y,
        color=color,
        title=title,
        color_discrete_map=SECTOR_COLORS,
        color_discrete_sequence=CHART_COLOR_SEQUENCE
    )
    
    fig.update_traces(line=dict(width=3), mode='lines+markers', marker=dict(size=6))
    _apply_common_layout(fig, height, hovermode='x unified')
    return fig


def create_histogram(
    df: pd.DataFrame,
    x: str,
    title: str = "",
    nbins: int = 20,
    height: int = 400
) -> go.Figure:
    """Create a histogram with distribution statistics.
    
    Args:
        df: DataFrame with data to plot
        x: Column name for values
        title: Chart title
        nbins: Number of bins
        height: Chart height in pixels
        
    Returns:
        go.Figure: Plotly figure object
    """
    fig = px.histogram(
        df,
        x=x,
        title=title,
        nbins=nbins,
        color_discrete_sequence=[COLORS['primary']]
    )
    
    fig.update_traces(marker_line_width=0, opacity=0.88)
    _apply_common_layout(fig, height)
    return fig
