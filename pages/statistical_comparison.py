"""
Statistical Comparison page - Side-by-side participant comparison
"""

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from .data_utils import load_participant_progression


def show():
    """Display statistical comparison page"""

    st.markdown('<p class="main-header">🔬 Statistical Comparison</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Side-by-side participant metrics comparison</p>', unsafe_allow_html=True)

    # Participant selection
    participants = ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR6', 'FAR7', 'FAR8']

    col1, col2 = st.columns(2)

    with col1:
        participant_a = st.selectbox(
            "Select First Participant:",
            participants,
            key='comp_participant_a'
        )

    with col2:
        remaining = [p for p in participants if p != participant_a]
        participant_b = st.selectbox(
            "Select Second Participant:",
            remaining,
            key='comp_participant_b'
        )

    # Optional third participant
    add_third = st.checkbox("Add third participant?", key='add_third')

    participant_c = None
    if add_third:
        remaining = [p for p in participants if p not in [participant_a, participant_b]]
        participant_c = st.selectbox(
            "Select Third Participant:",
            remaining,
            key='comp_participant_c'
        )

    selected_participants = [participant_a, participant_b]
    if participant_c:
        selected_participants.append(participant_c)

    st.markdown("---")

    # Load data for all selected participants
    data_dict = {}

    with st.spinner('Loading participant data...'):
        for p in selected_participants:
            df = load_participant_progression(p)
            if not df.empty:
                data_dict[p] = df

    if len(data_dict) < 2:
        st.error("Need at least 2 participants with data")
        return

    # Summary comparison
    st.subheader("📊 Summary Comparison")

    summary_data = []
    for p, df in data_dict.items():
        summary_data.append({
            'Participant': p,
            'Sessions': len(df),
            'Initial Score': df.iloc[0]['Score'],
            'Final Score': df.iloc[-1]['Score'],
            'Score Δ': df.iloc[-1]['Score'] - df.iloc[0]['Score'],
            'Initial Eff%': df.iloc[0]['Efficiency'],
            'Final Eff%': df.iloc[-1]['Efficiency'],
            'Eff Δ': df.iloc[-1]['Efficiency'] - df.iloc[0]['Efficiency'],
            'Avg Mult': df['Avg Multiplier'].mean()
        })

    summary_df = pd.DataFrame(summary_data)

    # Format for display
    display_summary = summary_df.copy()
    for col in ['Initial Eff%', 'Final Eff%', 'Eff Δ']:
        display_summary[col] = display_summary[col].apply(lambda x: f"{x:.1f}%")
    for col in ['Score Δ']:
        display_summary[col] = display_summary[col].apply(lambda x: f"{x:+.0f}")
    display_summary['Avg Mult'] = display_summary['Avg Mult'].apply(lambda x: f"{x:.2f}")

    st.dataframe(display_summary, use_container_width=True, hide_index=True)

    st.markdown("---")

    # Metric selection for comparison
    st.subheader("📈 Metric Comparison")

    metric_options = ['Score', 'Efficiency', 'Avg Multiplier', 'Sequences']
    selected_metrics = st.multiselect(
        "Select metrics to compare:",
        metric_options,
        default=['Score', 'Efficiency'],
        key='metric_select'
    )

    if not selected_metrics:
        st.warning("Please select at least one metric")
        return

    # Create comparison plots
    num_metrics = len(selected_metrics)
    num_cols = 2 if num_metrics > 1 else 1
    num_rows = (num_metrics + 1) // 2

    fig = make_subplots(
        rows=num_rows,
        cols=num_cols,
        subplot_titles=selected_metrics,
        vertical_spacing=0.15
    )

    colors = ['#1f77b4', '#ff7f0e', '#2ca02c']

    for idx, metric in enumerate(selected_metrics):
        row = (idx // 2) + 1
        col = (idx % 2) + 1

        for p_idx, (p, df) in enumerate(data_dict.items()):
            fig.add_trace(
                go.Scatter(
                    x=df['Session'],
                    y=df[metric],
                    mode='lines+markers',
                    name=p,
                    line=dict(color=colors[p_idx % 3], width=2),
                    marker=dict(size=6),
                    legendgroup=p,
                    showlegend=(idx == 0)
                ),
                row=row,
                col=col
            )

        fig.update_xaxes(title_text="Session", row=row, col=col)
        fig.update_yaxes(title_text=metric, row=row, col=col)

    fig.update_layout(height=400 * num_rows)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Distribution comparison
    st.subheader("📦 Distribution Comparison")

    box_metric = st.selectbox(
        "Select metric for distribution:",
        metric_options,
        key='box_metric'
    )

    fig = go.Figure()

    for p, df in data_dict.items():
        fig.add_trace(go.Box(
            y=df[box_metric],
            name=p,
            boxmean='sd'
        ))

    fig.update_layout(
        yaxis_title=box_metric,
        height=400
    )

    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Correlation analysis
    st.subheader("🔗 Correlation Analysis")

    col1, col2 = st.columns(2)

    with col1:
        x_metric = st.selectbox("X-axis metric:", metric_options, index=0, key='x_metric')

    with col2:
        y_metric = st.selectbox("Y-axis metric:", metric_options, index=1, key='y_metric')

    if x_metric != y_metric:
        fig = go.Figure()

        for p, df in data_dict.items():
            fig.add_trace(go.Scatter(
                x=df[x_metric],
                y=df[y_metric],
                mode='markers',
                name=p,
                marker=dict(size=10)
            ))

        fig.update_layout(
            xaxis_title=x_metric,
            yaxis_title=y_metric,
            height=500
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Please select different metrics for X and Y axes")

    # Normalized comparison (0-1 scale)
    with st.expander("📏 Normalized Comparison (0-1 scale)"):
        st.write("All metrics scaled to 0-1 range for easier comparison across different units")

        fig = go.Figure()

        for p, df in data_dict.items():
            for metric in selected_metrics:
                values = df[metric].values
                min_val = values.min()
                max_val = values.max()

                if max_val > min_val:
                    normalized = (values - min_val) / (max_val - min_val)
                else:
                    normalized = values * 0

                fig.add_trace(go.Scatter(
                    x=df['Session'],
                    y=normalized,
                    mode='lines',
                    name=f"{p} - {metric}",
                    line=dict(width=2)
                ))

        fig.update_layout(
            xaxis_title="Session",
            yaxis_title="Normalized Value (0-1)",
            height=500
        )

        st.plotly_chart(fig, use_container_width=True)
