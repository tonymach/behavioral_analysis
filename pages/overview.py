"""
Overview page - Cross-participant comparison
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from .data_utils import get_all_participants_summary


@st.cache_data(ttl=3600)
def load_overview_data():
    """Load and cache overview data"""
    return get_all_participants_summary()


def show():
    """Display overview page"""

    st.markdown('<p class="main-header">📊 Participant Overview</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Cross-participant comparison of behavioral performance</p>', unsafe_allow_html=True)

    # Load data
    with st.spinner('Loading participant data...'):
        df = load_overview_data()

    if df.empty:
        st.error("No data available")
        return

    # Key metrics at the top
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Participants", len(df))
    with col2:
        st.metric("Total Sessions", int(df['Sessions'].sum()))
    with col3:
        avg_improvement = df['Efficiency Change'].mean()
        st.metric("Avg Efficiency Gain", f"{avg_improvement:.1f}%")
    with col4:
        learners = len(df[df['Efficiency Change'] > 5])
        st.metric("Learners (>5% gain)", learners)

    st.markdown("---")

    # Main comparison table
    st.subheader("📋 Participant Summary Table")

    # Add efficiency definition
    st.info("""
    **Scoring Efficiency Definition:**
    `Efficiency = (Actual Score / Maximum Possible Score) × 100%`

    - **Maximum Possible** = Number of sequence checks × 21 points (6 tasks × max multiplier of 6)
    - **Higher efficiency** = Better optimization of multiplier strategy
    - **Example:** Completing all 6 tasks at multiplier 6 = 36 points (vs. 6 points at multiplier 1)
    """)

    # Format the dataframe for display
    display_df = df[['Participant', 'Format', 'Sessions', 'Initial Efficiency', 'Final Efficiency', 'Efficiency Change']].copy()
    display_df['Initial Efficiency'] = display_df['Initial Efficiency'].round(1).astype(str) + '%'
    display_df['Final Efficiency'] = display_df['Final Efficiency'].round(1).astype(str) + '%'
    display_df['Efficiency Change'] = display_df['Efficiency Change'].apply(
        lambda x: f"+{x:.1f}%" if x >= 0 else f"{x:.1f}%"
    )

    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.markdown("---")

    # Visualizations
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📈 Initial vs Final Efficiency")

        # Scatter plot
        fig = px.scatter(
            df,
            x='Initial Efficiency',
            y='Final Efficiency',
            size='Sessions',
            color='Efficiency Change',
            hover_data=['Participant', 'Format'],
            text='Participant',
            color_continuous_scale='RdYlGn',
            color_continuous_midpoint=0,
            range_color=[-20, 50]  # Set explicit range so negative shows as red
        )

        # Add diagonal line (no change)
        fig.add_trace(go.Scatter(
            x=[0, 100],
            y=[0, 100],
            mode='lines',
            line=dict(color='gray', dash='dash'),
            showlegend=False,
            hoverinfo='skip'
        ))

        fig.update_traces(textposition='top center')
        fig.update_layout(
            xaxis_title="Initial Efficiency (%)",
            yaxis_title="Final Efficiency (%)",
            height=500
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("📊 Efficiency Change by Participant")

        # Bar chart
        df_sorted = df.sort_values('Efficiency Change', ascending=True)

        fig = go.Figure()
        fig.add_trace(go.Bar(
            y=df_sorted['Participant'],
            x=df_sorted['Efficiency Change'],
            orientation='h',
            marker_color=df_sorted['Efficiency Change'].apply(
                lambda x: 'green' if x > 5 else ('red' if x < -5 else 'orange')
            ),
            text=df_sorted['Efficiency Change'].apply(lambda x: f"{x:+.1f}%"),
            textposition='outside'
        ))

        fig.update_layout(
            xaxis_title="Efficiency Change (percentage points)",
            yaxis_title="",
            height=500,
            showlegend=False
        )

        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Score progression
    st.subheader("🎯 Score Progression")

    col1, col2 = st.columns(2)

    with col1:
        # Initial vs Final Score
        fig = px.scatter(
            df,
            x='Initial Score',
            y='Final Score',
            size='Sessions',
            color='Score Change',
            hover_data=['Participant', 'Format'],
            text='Participant',
            color_continuous_scale='Viridis'
        )

        fig.add_trace(go.Scatter(
            x=[0, df['Final Score'].max()],
            y=[0, df['Final Score'].max()],
            mode='lines',
            line=dict(color='gray', dash='dash'),
            showlegend=False,
            hoverinfo='skip'
        ))

        fig.update_traces(textposition='top center')
        fig.update_layout(
            xaxis_title="Initial Score",
            yaxis_title="Final Score",
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Multiplier progression
        fig = px.scatter(
            df,
            x='Initial Multiplier',
            y='Final Multiplier',
            size='Sessions',
            color='Participant',
            hover_data=['Format'],
            text='Participant'
        )

        fig.add_trace(go.Scatter(
            x=[0, 6],
            y=[0, 6],
            mode='lines',
            line=dict(color='gray', dash='dash'),
            showlegend=False,
            hoverinfo='skip'
        ))

        fig.update_traces(textposition='top center')
        fig.update_layout(
            xaxis_title="Initial Avg Multiplier",
            yaxis_title="Final Avg Multiplier",
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Learning patterns classification
    st.subheader("🎓 Learning Pattern Classification")

    def classify_pattern(eff_change):
        if eff_change > 20:
            return "Strong Learner"
        elif eff_change > 5:
            return "Learner"
        elif eff_change < -5:
            return "Decliner"
        elif eff_change < 5 and eff_change > -5:
            return "Stable/Expert"

    df['Pattern'] = df['Efficiency Change'].apply(classify_pattern)

    pattern_counts = df['Pattern'].value_counts()

    fig = px.pie(
        values=pattern_counts.values,
        names=pattern_counts.index,
        title="Distribution of Learning Patterns",
        color_discrete_sequence=px.colors.qualitative.Set2
    )

    fig.update_traces(textposition='inside', textinfo='percent+label')
    st.plotly_chart(fig, use_container_width=True)

    # Show full data table
    with st.expander("📊 View Full Data Table"):
        st.dataframe(df, use_container_width=True, hide_index=True)
