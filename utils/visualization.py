"""
Visualization Utilities - Shared plotting functions

Consolidates common visualization patterns across pages to ensure consistency
and reduce code duplication.
"""
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
from typing import List, Optional, Dict
import config


def create_session_progression_chart(
    df: pd.DataFrame,
    metric_col: str,
    title: str,
    yaxis_title: str,
    participant_col: str = 'participant',
    session_col: str = 'session',
    height: int = config.DEFAULT_PLOT_HEIGHT
) -> go.Figure:
    """
    Create standardized line chart showing metric progression across sessions

    Args:
        df: DataFrame with session data
        metric_col: Column name for the metric to plot
        title: Chart title
        yaxis_title: Y-axis label
        participant_col: Column name for participant ID
        session_col: Column name for session ID
        height: Plot height in pixels

    Returns:
        Plotly Figure object
    """
    fig = go.Figure()

    # Get unique participants
    participants = df[participant_col].unique()

    # Sort sessions numerically
    sorted_df = df.copy()
    sorted_df['session_num'] = sorted_df[session_col].str.extract(r'(\d+)').astype(int)
    sorted_df = sorted_df.sort_values('session_num')

    # Create a trace for each participant
    for idx, participant in enumerate(participants):
        p_df = sorted_df[sorted_df[participant_col] == participant]

        color = config.PARTICIPANT_COLORS[idx % len(config.PARTICIPANT_COLORS)]

        fig.add_trace(go.Scatter(
            x=p_df[session_col],
            y=p_df[metric_col],
            name=participant,
            mode='lines+markers',
            line=dict(color=color, width=2),
            marker=dict(size=8)
        ))

    # Get sorted session list for x-axis
    sorted_sessions = sorted_df[session_col].unique().tolist()

    fig.update_layout(
        title=title,
        xaxis_title="Session",
        yaxis_title=yaxis_title,
        xaxis={'categoryorder': 'array', 'categoryarray': sorted_sessions},
        height=height,
        hovermode='x unified',
        showlegend=True
    )

    return fig


def create_multi_metric_grid(
    df: pd.DataFrame,
    metrics: List[Dict[str, str]],
    participant_col: str = 'participant',
    session_col: str = 'session',
    rows: int = 2,
    cols: int = 2,
    height: int = 800
) -> go.Figure:
    """
    Create grid of subplots showing multiple metrics

    Args:
        df: DataFrame with session data
        metrics: List of dicts with keys 'col', 'title', 'yaxis'
        participant_col: Column name for participant ID
        session_col: Column name for session ID
        rows: Number of subplot rows
        cols: Number of subplot columns
        height: Total plot height in pixels

    Returns:
        Plotly Figure object with subplots
    """
    # Create subplots
    fig = make_subplots(
        rows=rows,
        cols=cols,
        subplot_titles=[m['title'] for m in metrics],
        vertical_spacing=0.12,
        horizontal_spacing=0.1
    )

    # Sort sessions
    sorted_df = df.copy()
    sorted_df['session_num'] = sorted_df[session_col].str.extract(r'(\d+)').astype(int)
    sorted_df = sorted_df.sort_values('session_num')
    sorted_sessions = sorted_df[session_col].unique().tolist()

    participants = df[participant_col].unique()

    # Add traces for each metric
    for idx, metric in enumerate(metrics):
        row = (idx // cols) + 1
        col = (idx % cols) + 1

        for p_idx, participant in enumerate(participants):
            p_df = sorted_df[sorted_df[participant_col] == participant]

            color = config.PARTICIPANT_COLORS[p_idx % len(config.PARTICIPANT_COLORS)]

            fig.add_trace(
                go.Scatter(
                    x=p_df[session_col],
                    y=p_df[metric['col']],
                    name=participant,
                    mode='lines+markers',
                    line=dict(color=color),
                    showlegend=(idx == 0),  # Only show legend for first subplot
                    legendgroup=participant  # Group by participant
                ),
                row=row,
                col=col
            )

        # Update axis labels
        fig.update_xaxes(
            title_text="Session",
            categoryorder='array',
            categoryarray=sorted_sessions,
            row=row,
            col=col
        )
        fig.update_yaxes(
            title_text=metric['yaxis'],
            row=row,
            col=col
        )

    fig.update_layout(
        height=height,
        hovermode='x unified',
        showlegend=True
    )

    return fig


def create_box_plot(
    df: pd.DataFrame,
    metric_col: str,
    group_col: str,
    title: str,
    yaxis_title: str,
    height: int = config.DEFAULT_PLOT_HEIGHT
) -> go.Figure:
    """
    Create box plot for metric distribution by group

    Args:
        df: DataFrame with data
        metric_col: Column name for metric values
        group_col: Column name for grouping
        title: Chart title
        yaxis_title: Y-axis label
        height: Plot height in pixels

    Returns:
        Plotly Figure object
    """
    fig = px.box(
        df,
        x=group_col,
        y=metric_col,
        title=title,
        color=group_col
    )

    fig.update_layout(
        yaxis_title=yaxis_title,
        xaxis_title=group_col.capitalize(),
        height=height,
        showlegend=False
    )

    return fig


def create_scatter_with_trendline(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    xaxis_title: str,
    yaxis_title: str,
    color_col: Optional[str] = None,
    size_col: Optional[str] = None,
    height: int = config.DEFAULT_PLOT_HEIGHT
) -> go.Figure:
    """
    Create scatter plot with optional trendline

    Args:
        df: DataFrame with data
        x_col: Column name for x-axis
        y_col: Column name for y-axis
        title: Chart title
        xaxis_title: X-axis label
        yaxis_title: Y-axis label
        color_col: Optional column for color coding
        size_col: Optional column for marker size
        height: Plot height in pixels

    Returns:
        Plotly Figure object
    """
    fig = px.scatter(
        df,
        x=x_col,
        y=y_col,
        color=color_col,
        size=size_col,
        title=title,
        trendline="ols"  # Ordinary least squares trendline
    )

    fig.update_layout(
        xaxis_title=xaxis_title,
        yaxis_title=yaxis_title,
        height=height
    )

    return fig


def create_comparison_bars(
    df: pd.DataFrame,
    category_col: str,
    value_col: str,
    title: str,
    yaxis_title: str,
    color_map: Optional[Dict] = None,
    height: int = config.DEFAULT_PLOT_HEIGHT
) -> go.Figure:
    """
    Create bar chart for category comparisons

    Args:
        df: DataFrame with data
        category_col: Column name for categories (x-axis)
        value_col: Column name for values (y-axis)
        title: Chart title
        yaxis_title: Y-axis label
        color_map: Optional dict mapping categories to colors
        height: Plot height in pixels

    Returns:
        Plotly Figure object
    """
    fig = go.Figure()

    categories = df[category_col].unique()

    for category in categories:
        cat_data = df[df[category_col] == category]
        color = color_map.get(category) if color_map else None

        fig.add_trace(go.Bar(
            x=cat_data[category_col],
            y=cat_data[value_col],
            name=category,
            marker_color=color
        ))

    fig.update_layout(
        title=title,
        yaxis_title=yaxis_title,
        xaxis_title=category_col.replace('_', ' ').title(),
        height=height
    )

    return fig


def create_error_bar_chart(
    df: pd.DataFrame,
    x_col: str,
    y_mean_col: str,
    y_std_col: str,
    title: str,
    yaxis_title: str,
    group_col: Optional[str] = None,
    height: int = config.DEFAULT_PLOT_HEIGHT
) -> go.Figure:
    """
    Create line chart with error bars

    Args:
        df: DataFrame with data
        x_col: Column name for x-axis (typically session)
        y_mean_col: Column name for mean values
        y_std_col: Column name for standard deviation
        title: Chart title
        yaxis_title: Y-axis label
        group_col: Optional column for grouping (multiple lines)
        height: Plot height in pixels

    Returns:
        Plotly Figure object
    """
    fig = go.Figure()

    if group_col:
        groups = df[group_col].unique()
        for idx, group in enumerate(groups):
            group_df = df[df[group_col] == group]
            color = config.PARTICIPANT_COLORS[idx % len(config.PARTICIPANT_COLORS)]

            fig.add_trace(go.Scatter(
                x=group_df[x_col],
                y=group_df[y_mean_col],
                error_y=dict(
                    type='data',
                    array=group_df[y_std_col],
                    visible=True
                ),
                name=group,
                mode='lines+markers',
                line=dict(color=color)
            ))
    else:
        fig.add_trace(go.Scatter(
            x=df[x_col],
            y=df[y_mean_col],
            error_y=dict(
                type='data',
                array=df[y_std_col],
                visible=True
            ),
            mode='lines+markers'
        ))

    # Sort x-axis if sessions
    if 'session' in x_col.lower() or x_col == 'session':
        sorted_x = sorted(df[x_col].unique(), key=lambda x: int(x[1:]) if isinstance(x, str) and x.startswith('I') else x)
        fig.update_xaxes(categoryorder='array', categoryarray=sorted_x)

    fig.update_layout(
        title=title,
        xaxis_title=x_col.replace('_', ' ').title(),
        yaxis_title=yaxis_title,
        height=height,
        hovermode='x unified'
    )

    return fig


def create_heatmap(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    z_col: str,
    title: str,
    colorscale: str = 'RdYlGn',
    height: int = config.DEFAULT_PLOT_HEIGHT
) -> go.Figure:
    """
    Create heatmap visualization

    Args:
        df: DataFrame with data
        x_col: Column for x-axis
        y_col: Column for y-axis
        z_col: Column for color values
        title: Chart title
        colorscale: Plotly colorscale name
        height: Plot height in pixels

    Returns:
        Plotly Figure object
    """
    # Pivot data for heatmap
    pivot_df = df.pivot(index=y_col, columns=x_col, values=z_col)

    fig = go.Figure(data=go.Heatmap(
        z=pivot_df.values,
        x=pivot_df.columns,
        y=pivot_df.index,
        colorscale=colorscale,
        hovertemplate='%{x}<br>%{y}<br>Value: %{z}<extra></extra>'
    ))

    fig.update_layout(
        title=title,
        xaxis_title=x_col.replace('_', ' ').title(),
        yaxis_title=y_col.replace('_', ' ').title(),
        height=height
    )

    return fig
