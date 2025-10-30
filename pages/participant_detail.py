"""
Participant Deep Dive page - Detailed single participant analysis
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from .data_utils import load_participant_progression, get_sequence_details


def show():
    """Display participant detail page"""

    st.markdown('<p class="main-header">👤 Participant Deep Dive</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Detailed session-by-session analysis</p>', unsafe_allow_html=True)

    # Participant selector
    participants = ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR6', 'FAR7', 'FAR8']

    selected_participant = st.selectbox(
        "Select Participant:",
        participants,
        key='participant_selector'
    )

    # Load progression data
    with st.spinner(f'Loading data for {selected_participant}...'):
        df = load_participant_progression(selected_participant)

    if df.empty:
        st.error(f"No data available for {selected_participant}")
        return

    # Key metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Sessions", len(df))
    with col2:
        score_change = df.iloc[-1]['Score'] - df.iloc[0]['Score']
        st.metric("Score Change", f"{score_change:+.0f}", delta=f"{score_change:+.0f}")
    with col3:
        eff_change = df.iloc[-1]['Efficiency'] - df.iloc[0]['Efficiency']
        st.metric("Efficiency Change", f"{eff_change:+.1f}%", delta=f"{eff_change:+.1f}pp")
    with col4:
        mult_change = df.iloc[-1]['Avg Multiplier'] - df.iloc[0]['Avg Multiplier']
        st.metric("Multiplier Change", f"{mult_change:+.1f}", delta=f"{mult_change:+.1f}")

    st.markdown("---")

    # Session progression charts
    st.subheader("📈 Session Progression")

    # Create subplots
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Score Over Time', 'Efficiency Over Time',
                       'Average Multiplier Over Time', 'Sequence Checks per Session'),
        vertical_spacing=0.12,
        horizontal_spacing=0.1
    )

    # Score
    fig.add_trace(
        go.Scatter(
            x=df['Session'],
            y=df['Score'],
            mode='lines+markers',
            name='Score',
            line=dict(color='#1f77b4', width=3),
            marker=dict(size=8)
        ),
        row=1, col=1
    )

    # Efficiency
    fig.add_trace(
        go.Scatter(
            x=df['Session'],
            y=df['Efficiency'],
            mode='lines+markers',
            name='Efficiency (%)',
            line=dict(color='#2ca02c', width=3),
            marker=dict(size=8)
        ),
        row=1, col=2
    )

    # Multiplier
    fig.add_trace(
        go.Scatter(
            x=df['Session'],
            y=df['Avg Multiplier'],
            mode='lines+markers',
            name='Avg Multiplier',
            line=dict(color='#ff7f0e', width=3),
            marker=dict(size=8)
        ),
        row=2, col=1
    )

    # Sequences
    fig.add_trace(
        go.Bar(
            x=df['Session'],
            y=df['Sequences'],
            name='Sequences',
            marker_color='#d62728'
        ),
        row=2, col=2
    )

    fig.update_xaxes(title_text="Session", row=2, col=1)
    fig.update_xaxes(title_text="Session", row=2, col=2)
    fig.update_yaxes(title_text="Score", row=1, col=1)
    fig.update_yaxes(title_text="Efficiency (%)", row=1, col=2)
    fig.update_yaxes(title_text="Multiplier", row=2, col=1)
    fig.update_yaxes(title_text="Count", row=2, col=2)

    fig.update_layout(height=700, showlegend=False)

    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Detailed session analysis
    st.subheader("🔍 Session Details")

    selected_session = st.selectbox(
        "Select Session to Examine:",
        df['Session'].tolist(),
        key='session_selector'
    )

    # Get sequence details for selected session
    sequences = get_sequence_details(selected_participant, selected_session)

    if sequences:
        st.write(f"**Found {len(sequences)} sequence checks in {selected_session}**")

        # Display sequences
        col1, col2 = st.columns([3, 2])

        with col1:
            st.write("**Sequence Checks Timeline:**")

            # Create dataframe for display
            seq_df = pd.DataFrame([{
                'Check #': s['index'] + 1,
                'Time (s)': f"{s['time']:.1f}",
                'Tasks Done': s['tasks_before_check'],
                'Sequence': ' → '.join(map(str, s['sequence'])),
                'Score': s['score']
            } for s in sequences])

            st.dataframe(seq_df, use_container_width=True, hide_index=True)

        with col2:
            st.write("**Memory Performance:**")

            # Tasks completed before checking
            tasks_before_check = [s['tasks_before_check'] for s in sequences]

            if tasks_before_check:
                avg_tasks = sum(tasks_before_check) / len(tasks_before_check)

                fig = go.Figure()
                fig.add_trace(go.Histogram(
                    x=tasks_before_check,
                    nbinsx=7,
                    marker_color='lightgreen',
                    name='Tasks Before Check'
                ))
                fig.update_layout(
                    xaxis_title="Tasks Completed Before Checking",
                    yaxis_title="Frequency",
                    height=300,
                    showlegend=False,
                    xaxis=dict(range=[-0.5, 6.5], dtick=1)
                )
                st.plotly_chart(fig, use_container_width=True)

                st.metric("Avg Tasks Before Check", f"{avg_tasks:.1f} / 6")
            else:
                st.info("No task completion data available")

    else:
        st.warning(f"No sequence data found for {selected_session}")

    st.markdown("---")

    # Session comparison
    st.subheader("📊 Session Comparison")

    # Allow multi-select for comparison
    sessions_to_compare = st.multiselect(
        "Select sessions to compare:",
        df['Session'].tolist(),
        default=[df['Session'].iloc[0], df['Session'].iloc[-1]] if len(df) >= 2 else [df['Session'].iloc[0]],
        key='session_compare'
    )

    if len(sessions_to_compare) >= 2:
        comparison_df = df[df['Session'].isin(sessions_to_compare)]

        # Create comparison charts
        fig = make_subplots(
            rows=1, cols=3,
            subplot_titles=('Score', 'Efficiency (%)', 'Avg Multiplier')
        )

        for i, metric in enumerate(['Score', 'Efficiency', 'Avg Multiplier'], 1):
            fig.add_trace(
                go.Bar(
                    x=comparison_df['Session'],
                    y=comparison_df[metric],
                    name=metric,
                    text=comparison_df[metric].round(1),
                    textposition='outside'
                ),
                row=1, col=i
            )

        fig.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    # Data export
    st.markdown("---")
    st.subheader("💾 Export Data")

    csv = df.to_csv(index=False)
    st.download_button(
        label=f"Download {selected_participant} Data as CSV",
        data=csv,
        file_name=f"{selected_participant}_progression.csv",
        mime="text/csv"
    )
