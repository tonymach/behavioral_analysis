"""
Event Frequency Analysis - Longitudinal tally of event types across all participants

REFACTORED: Uses AnalysisRunner, config.py, and eliminates ~100 lines of duplicate code!
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from core.unified_loader import UnifiedDataLoader
from core.analysis_runner import AnalysisRunner, AnalysisMode, create_selection_ui


def count_event_types(participant: str, session: str):
    """Count event types for a single session - matches AnalysisRunner signature"""
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        return None

    event_counts = {}
    for event in events:
        event_type = event.get('Type')
        if event_type:
            event_counts[event_type] = event_counts.get(event_type, 0) + 1

    return {
        'participant': participant,
        'session': session,
        **{f'Type_{k}': event_counts.get(k, 0) for k in config.EVENT_TYPES.keys()}  # Use centralized config!
    }


# NO MORE st.set_page_config() here!

st.title("📈 Event Frequency Analysis")
st.markdown("Longitudinal tally of event types across all participants and sessions")

# Use standardized selection UI
st.sidebar.header("Participant Selection")

# Use AnalysisRunner's standardized UI - ONE LINE!
selection = create_selection_ui(AnalysisMode.CROSS_PARTICIPANT_LONGITUDINAL)

if st.sidebar.button("🚀 Generate Event Frequency Report", type="primary"):
    if not selection['participants']:
        st.error("Please select at least one participant")
    else:
        with st.spinner("Generating event frequency report..."):
            # REPLACES ~80 LINES OF MANUAL LOOP CODE!
            runner = AnalysisRunner()
            df = runner.run(
                analysis_func=count_event_types,  # Already matches signature!
                mode=AnalysisMode.CROSS_PARTICIPANT_LONGITUDINAL,
                participants=selection['participants'],
                sessions=selection['sessions'],
                show_progress=True  # Automatic progress tracking!
            )

            if df.empty:
                st.error("No data generated")
            else:
                st.session_state['event_freq_df'] = df
                st.success(f"✅ Analyzed {len(df)} sessions!")

# Display report if available
if 'event_freq_df' in st.session_state:
    df = st.session_state['event_freq_df']

    # Summary statistics
    st.header("📊 Event Type Summary")

    # Calculate totals
    event_totals = {}
    for event_type in config.EVENT_TYPES.keys():
        col_name = f'Type_{event_type}'
        if col_name in df.columns:
            event_totals[config.EVENT_TYPES[event_type]] = df[col_name].sum()

    # Display as metrics
    cols = st.columns(4)
    for idx, (event_name, total) in enumerate(event_totals.items()):
        with cols[idx % 4]:
            st.metric(event_name, f"{total:,}")

    st.markdown("---")

    # Visualizations
    st.header("📈 Event Frequency Trends")

    tab1, tab2, tab3, tab4 = st.tabs(["Key Events Over Time", "High-Frequency Events", "Per-Participant Breakdown", "Raw Data"])

    with tab1:
        st.subheader("Key Gameplay Events Across Sessions")

        # Key events: TaskUpdate, Placements, Menu Checks
        fig = go.Figure()

        key_events = {
            'Type_10': ('TaskUpdate (Sequences)', 'blue'),
            'Type_11': ('Correct Placements', 'green'),
            'Type_12': ('Incorrect Placements', 'red'),
            'Type_18': ('Menu Checks', 'orange')
        }

        # Get sorted session list for x-axis ordering
        all_sessions_df = df[['session']].copy()
        all_sessions_df['session_num'] = all_sessions_df['session'].str.extract(r'(\d+)').astype(int)
        all_sessions_df = all_sessions_df.drop_duplicates().sort_values('session_num')
        sorted_sessions = all_sessions_df['session'].tolist()

        for participant in sorted(df['participant'].unique()):
            p_df = df[df['participant'] == participant].copy()
            p_df['session_num'] = p_df['session'].str.extract(r'(\d+)').astype(int)
            p_df = p_df.sort_values('session_num')

            for event_col, (event_label, color) in key_events.items():
                if event_col in p_df.columns:
                    fig.add_trace(go.Scatter(
                        x=p_df['session'],
                        y=p_df[event_col],
                        name=f"{participant} - {event_label}",
                        mode='lines+markers',
                        opacity=0.6,
                        line=dict(color=color) if len(df['participant'].unique()) == 1 else {}
                    ))

        fig.update_layout(
            title="Key Event Frequencies Across Sessions",
            xaxis_title="Session",
            yaxis_title="Event Count",
            xaxis={'categoryorder': 'array', 'categoryarray': sorted_sessions},
            height=500,
            hovermode='x unified'
        )

        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.subheader("High-Frequency Events (Movement & Object Tracking)")

        # High-frequency events: DeviceStats, ObjectMove
        fig = go.Figure()

        high_freq_events = {
            'Type_9': ('DeviceStats (~50 Hz)', 'purple'),
            'Type_5': ('ObjectMove (~65 Hz)', 'teal'),
        }

        for participant in sorted(df['participant'].unique()):
            p_df = df[df['participant'] == participant].copy()
            p_df['session_num'] = p_df['session'].str.extract(r'(\d+)').astype(int)
            p_df = p_df.sort_values('session_num')

            for event_col, (event_label, color) in high_freq_events.items():
                if event_col in p_df.columns:
                    fig.add_trace(go.Scatter(
                        x=p_df['session'],
                        y=p_df[event_col],
                        name=f"{participant} - {event_label}",
                        mode='lines+markers',
                        opacity=0.6,
                        line=dict(color=color) if len(df['participant'].unique()) == 1 else {}
                    ))

        fig.update_layout(
            title="High-Frequency Event Counts Across Sessions",
            xaxis_title="Session",
            yaxis_title="Event Count",
            xaxis={'categoryorder': 'array', 'categoryarray': sorted_sessions},
            height=500,
            hovermode='x unified'
        )

        st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.subheader("Per-Participant Event Breakdown")

        # Create stacked bar chart for each participant
        participant_summary = []
        for participant in sorted(df['participant'].unique()):
            p_df = df[df['participant'] == participant]
            summary = {'Participant': participant}
            for event_type, event_name in config.EVENT_TYPES.items():
                col_name = f'Type_{event_type}'
                if col_name in p_df.columns:
                    summary[event_name] = p_df[col_name].sum()
            participant_summary.append(summary)

        summary_df = pd.DataFrame(participant_summary)

        # Create grouped bar chart
        fig = go.Figure()

        for event_name in config.EVENT_TYPES.values():
            if event_name in summary_df.columns:
                fig.add_trace(go.Bar(
                    name=event_name,
                    x=summary_df['Participant'],
                    y=summary_df[event_name]
                ))

        fig.update_layout(
            title="Total Event Counts by Participant",
            xaxis_title="Participant",
            yaxis_title="Event Count",
            barmode='group',
            height=500
        )

        st.plotly_chart(fig, use_container_width=True)

        # Show summary table
        st.dataframe(summary_df, use_container_width=True)

    with tab4:
        st.subheader("Session-Level Event Counts")

        # Rename columns for display
        display_df = df.copy()
        rename_map = {f'Type_{k}': config.EVENT_TYPES[k] for k in config.EVENT_TYPES.keys()}
        display_df = display_df.rename(columns=rename_map)

        st.dataframe(display_df, use_container_width=True)

    # Download button
    st.header("💾 Export Data")

    csv = df.to_csv(index=False)
    st.download_button(
        label="📥 Download Event Frequency Report (CSV)",
        data=csv,
        file_name="event_frequency_report.csv",
        mime="text/csv"
    )

else:
    st.info("👈 Select participants and click 'Generate Event Frequency Report' to begin analysis")
