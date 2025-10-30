"""
Reading Time Explorer page - HMD movement-based analysis
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.unified_loader import UnifiedDataLoader
from scripts.analyze_reading_time_hmd import analyze_reading_time_with_hmd
from utils.cache_manager import add_cache_controls
import math


# Create cached wrapper for the analysis function
@st.cache_data(ttl=3600)
def analyze_reading_time_cached(participant: str, session: str, movement_threshold: float = 0.15):
    """Cached wrapper around analyze_reading_time_with_hmd"""
    return analyze_reading_time_with_hmd(participant, session, movement_threshold)


def calculate_distance(pos1, pos2):
    """Calculate 3D Euclidean distance"""
    if not pos1 or not pos2:
        return 0

    if isinstance(pos1, dict):
        x1, y1, z1 = pos1.get('x', 0), pos1.get('y', 0), pos1.get('z', 0)
    else:
        x1, y1, z1 = pos1[0], pos1[1], pos1[2]

    if isinstance(pos2, dict):
        x2, y2, z2 = pos2.get('x', 0), pos2.get('y', 0), pos2.get('z', 0)
    else:
        x2, y2, z2 = pos2[0], pos2[1], pos2[2]

    return math.sqrt((x2-x1)**2 + (y2-y1)**2 + (z2-z1)**2)


def show():
    """Display reading time explorer page"""

    st.markdown('<p class="main-header">⏱️ Reading Time Explorer</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">HMD Movement-Based Memorization Analysis</p>', unsafe_allow_html=True)

    # Add cache controls to sidebar
    add_cache_controls()

    st.info("""
    **How it works:** Reading/memorization time is detected by tracking when the participant's
    headset (HMD) position moves significantly after seeing a sequence. This indicates they've
    finished reading and are starting to move toward the task area.
    """)

    # Participant and threshold selection
    col1, col2 = st.columns([2, 1])

    with col1:
        participants = ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR6', 'FAR7', 'FAR8']
        selected_participant = st.selectbox(
            "Select Participant:",
            participants,
            key='rt_participant_selector'
        )

    with col2:
        movement_threshold = st.slider(
            "Movement Threshold (m):",
            min_value=0.05,
            max_value=0.50,
            value=0.20,
            step=0.05,
            help="Distance HMD must move to be considered 'done reading'"
        )

    # Load sessions
    loader = UnifiedDataLoader()
    sessions = loader.get_sessions(selected_participant)

    if not sessions:
        st.error(f"No sessions found for {selected_participant}")
        return

    st.markdown("---")

    # Analyze all sessions
    st.subheader(f"📊 Reading Time Across All Sessions")

    with st.spinner('Analyzing reading times...'):
        session_results = []

        for session in sessions:
            reading_times = analyze_reading_time_cached(
                selected_participant,
                session,
                movement_threshold
            )

            if reading_times:
                times = [rt['reading_time'] for rt in reading_times]
                session_results.append({
                    'Session': session,
                    'Session Number': int(session[1:]) if session[1:].isdigit() else 0,
                    'Avg Reading Time': sum(times) / len(times),
                    'Min Reading Time': min(times),
                    'Max Reading Time': max(times),
                    'Checks': len(times),
                    'Std Dev': (sum((x - sum(times)/len(times))**2 for x in times) / len(times))**0.5 if len(times) > 1 else 0
                })

    if not session_results:
        st.warning("No reading time data could be extracted. Try adjusting the movement threshold.")
        return

    df = pd.DataFrame(session_results).sort_values('Session Number')

    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        total_checks = df['Checks'].sum()
        st.metric("Total Checks Tracked", int(total_checks))

    with col2:
        avg_reading = (df['Avg Reading Time'] * df['Checks']).sum() / df['Checks'].sum()
        st.metric("Overall Avg Reading", f"{avg_reading:.1f}s")

    with col3:
        fastest = df['Min Reading Time'].min()
        st.metric("Fastest Reading", f"{fastest:.1f}s")

    with col4:
        slowest = df['Max Reading Time'].max()
        st.metric("Slowest Reading", f"{slowest:.1f}s")

    st.markdown("---")

    # Visualizations
    col1, col2 = st.columns(2)

    with col1:
        # Average reading time progression
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=df['Session'],
            y=df['Avg Reading Time'],
            mode='lines+markers',
            name='Avg Reading Time',
            line=dict(color='#1f77b4', width=3),
            marker=dict(size=10),
            error_y=dict(
                type='data',
                array=df['Std Dev'],
                visible=True
            )
        ))

        fig.update_layout(
            title="Average Reading Time per Session",
            xaxis_title="Session",
            yaxis_title="Reading Time (seconds)",
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Distribution of reading times
        fig = go.Figure()

        fig.add_trace(go.Box(
            x=df['Session'],
            y=df['Avg Reading Time'],
            name='Reading Time Distribution',
            marker_color='lightblue'
        ))

        fig.update_layout(
            title="Reading Time Distribution",
            xaxis_title="Session",
            yaxis_title="Reading Time (seconds)",
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)

    # Detailed session table
    st.subheader("📋 Session Details")

    display_df = df[['Session', 'Checks', 'Avg Reading Time', 'Min Reading Time', 'Max Reading Time', 'Std Dev']].copy()
    display_df['Avg Reading Time'] = display_df['Avg Reading Time'].apply(lambda x: f"{x:.1f}s")
    display_df['Min Reading Time'] = display_df['Min Reading Time'].apply(lambda x: f"{x:.1f}s")
    display_df['Max Reading Time'] = display_df['Max Reading Time'].apply(lambda x: f"{x:.1f}s")
    display_df['Std Dev'] = display_df['Std Dev'].apply(lambda x: f"{x:.1f}s")

    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.markdown("---")

    # Early vs Late comparison
    st.subheader("📈 Early vs Late Sessions")

    if len(df) >= 6:
        early_sessions = df.head(3)
        late_sessions = df.tail(3)

        early_avg = (early_sessions['Avg Reading Time'] * early_sessions['Checks']).sum() / early_sessions['Checks'].sum()
        late_avg = (late_sessions['Avg Reading Time'] * late_sessions['Checks']).sum() / late_sessions['Checks'].sum()

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Early Sessions (1-3)", f"{early_avg:.1f}s")

        with col2:
            st.metric("Late Sessions (Last 3)", f"{late_avg:.1f}s")

        with col3:
            change = late_avg - early_avg
            pct_change = (change / early_avg * 100) if early_avg > 0 else 0
            st.metric("Change", f"{change:.1f}s", delta=f"{pct_change:.1f}%")

        # Comparison visualization
        fig = go.Figure()

        fig.add_trace(go.Bar(
            x=['Early Sessions', 'Late Sessions'],
            y=[early_avg, late_avg],
            marker_color=['#1f77b4', '#ff7f0e'],
            text=[f"{early_avg:.1f}s", f"{late_avg:.1f}s"],
            textposition='outside'
        ))

        fig.update_layout(
            title="Reading Time Comparison",
            yaxis_title="Average Reading Time (seconds)",
            height=400,
            showlegend=False
        )

        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("Need at least 6 sessions for early/late comparison")

    # Threshold sensitivity analysis
    with st.expander("🔧 Threshold Sensitivity Analysis"):
        st.write("See how different movement thresholds affect reading time detection:")

        thresholds = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.50]
        test_session = sessions[0] if sessions else None

        if test_session:
            threshold_results = []

            for thresh in thresholds:
                rt = analyze_reading_time_cached(selected_participant, test_session, thresh)
                if rt:
                    times = [r['reading_time'] for r in rt]
                    threshold_results.append({
                        'Threshold (m)': thresh,
                        'Detections': len(times),
                        'Avg Time (s)': sum(times) / len(times),
                        'Min (s)': min(times),
                        'Max (s)': max(times)
                    })

            if threshold_results:
                thresh_df = pd.DataFrame(threshold_results)
                st.dataframe(thresh_df, use_container_width=True, hide_index=True)

                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=thresh_df['Threshold (m)'],
                    y=thresh_df['Avg Time (s)'],
                    mode='lines+markers',
                    name='Avg Reading Time'
                ))
                fig.update_layout(
                    xaxis_title="Movement Threshold (m)",
                    yaxis_title="Average Reading Time (s)",
                    height=300
                )
                st.plotly_chart(fig, use_container_width=True)
