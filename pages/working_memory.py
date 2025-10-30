"""
Working Memory Analysis - Ticker Tape of Station Completion Patterns
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.unified_loader import UnifiedDataLoader
from utils.cache_manager import add_cache_controls


@st.cache_data(ttl=3600)
def analyze_memory_sequences(participant: str, session: str):
    """
    Analyze working memory performance by tracking station completion patterns
    and menu checks (Type 18 events)
    """
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        return None

    # Get Type 10 (TaskUpdate) events - these define the sequences
    type_10_events = [e for e in events if e.get('Type') == 10]

    # Get Type 18 (ButtonPress/MenuCheck) events
    menu_checks = [e for e in events if e.get('Type') == 18]

    # Get Type 11/12 (Placements) events
    placements = sorted([e for e in events if e.get('Type') in [11, 12]],
                       key=lambda x: x.get('RelativeTime', 0))

    # Build sequences from Type 10 events
    sequences = []
    for event in type_10_events:
        start_time = event.get('RelativeTime', 0)
        data = event.get('Data', {})

        if 'Tasks' in data:
            tasks = data['Tasks']
            task_dict = {}

            for task_idx, task in enumerate(tasks):
                if isinstance(task, dict):
                    bird_count = task.get('NumberOfBirds', 1)
                    bath_shape = task.get('BirdBathShape', 1)
                    scenario = task.get('Scenario', 0)

                    control_type = 'Direct' if bath_shape == 1 else 'Inverted'
                    complexity = bird_count + (0 if bath_shape == 1 else 1)

                    task_dict[task_idx + 1] = {
                        'control_type': control_type,
                        'bird_count': bird_count,
                        'complexity': complexity,
                        'scenario': scenario,
                        'start_time': start_time
                    }

            sequences.append((start_time, task_dict))

    sequences.sort(key=lambda x: x[0])

    # Build ticker tape: track each placement and menu check
    ticker_tape = []
    stations_since_check = 0
    current_sequence_idx = 0
    last_check_time = 0

    # Merge placements and menu checks, sorted by time
    all_events = []

    for placement in placements:
        all_events.append({
            'time': placement.get('RelativeTime', 0),
            'type': 'placement',
            'is_correct': placement.get('Type') == 11,
            'task_id': placement.get('Data', {}).get('TaskID'),
            'event': placement
        })

    for check in menu_checks:
        all_events.append({
            'time': check.get('RelativeTime', 0),
            'type': 'check',
            'event': check
        })

    all_events.sort(key=lambda x: x['time'])

    # Process ticker tape
    for item in all_events:
        if item['type'] == 'check':
            ticker_tape.append({
                'type': 'CHECK',
                'time': item['time'],
                'stations_completed': stations_since_check,
                'time_since_last_check': item['time'] - last_check_time,
                'control_type': None,
                'complexity': None,
                'is_correct': None,
                'sequence_id': None
            })
            stations_since_check = 0
            last_check_time = item['time']

        elif item['type'] == 'placement':
            task_id = item.get('task_id')
            placement_time = item['time']

            # Find which sequence this belongs to
            closest_seq = None
            seq_id = None
            for idx, (seq_start_time, seq_tasks) in enumerate(reversed(sequences)):
                if seq_start_time <= placement_time:
                    closest_seq = (seq_start_time, seq_tasks)
                    seq_id = len(sequences) - 1 - idx  # Convert reversed index to forward index
                    break

            if closest_seq and task_id in closest_seq[1]:
                task_info = closest_seq[1][task_id]

                ticker_tape.append({
                    'type': 'STATION',
                    'time': placement_time,
                    'task_id': task_id,
                    'control_type': task_info['control_type'],
                    'bird_count': task_info['bird_count'],
                    'complexity': task_info['complexity'],
                    'scenario': task_info['scenario'],
                    'is_correct': item['is_correct'],
                    'time_since_last_check': placement_time - last_check_time,
                    'sequence_id': seq_id
                })

                if item['is_correct']:
                    stations_since_check += 1

    return {
        'ticker_tape': ticker_tape,
        'total_checks': len([t for t in ticker_tape if t['type'] == 'CHECK']),
        'total_stations': len([t for t in ticker_tape if t['type'] == 'STATION']),
        'sequences': sequences
    }


@st.cache_data(ttl=3600)
def analyze_longitudinal_triggers(participant: str):
    """Analyze what station types trigger menu checks across all sessions"""
    loader = UnifiedDataLoader()
    sessions = loader.get_sessions(participant)

    session_data = []

    for session in sessions:
        result = analyze_memory_sequences(participant, session)
        if not result:
            continue

        ticker = result['ticker_tape']

        # Count stations per sequence (to filter out completed sequences)
        sequence_completion_counts = {}
        for item in ticker:
            if item['type'] == 'STATION' and item.get('sequence_id') is not None:
                seq_id = item['sequence_id']
                sequence_completion_counts[seq_id] = sequence_completion_counts.get(seq_id, 0) + 1

        # Track station types before each check (FILTER: exclude completed sequences)
        triggers = []
        for i, item in enumerate(ticker):
            if item['type'] == 'CHECK' and i > 0:
                # Look at previous station
                prev_item = ticker[i-1]
                if prev_item['type'] == 'STATION':
                    # FILTER: Only count if sequence wasn't completed (< 6 stations)
                    seq_id = prev_item.get('sequence_id')
                    stations_in_seq = sequence_completion_counts.get(seq_id, 0) if seq_id is not None else 0

                    if stations_in_seq < 6:  # Not a completed sequence
                        triggers.append({
                            'control_type': prev_item['control_type'],
                            'bird_count': prev_item['bird_count'],
                            'complexity': prev_item['complexity']
                        })

        # Count frequency of each trigger type
        control_triggers = {}
        complexity_triggers = {}
        bird_triggers = {}

        for trigger in triggers:
            # Control type
            control = trigger['control_type']
            control_triggers[control] = control_triggers.get(control, 0) + 1

            # Complexity
            comp = trigger['complexity']
            complexity_triggers[comp] = complexity_triggers.get(comp, 0) + 1

            # Bird count
            birds = trigger['bird_count']
            bird_triggers[birds] = bird_triggers.get(birds, 0) + 1

        session_data.append({
            'session': session,
            'total_checks': result['total_checks'],
            'control_direct': control_triggers.get('Direct', 0),
            'control_inverted': control_triggers.get('Inverted', 0),
            'complexity_1': complexity_triggers.get(1, 0),
            'complexity_2': complexity_triggers.get(2, 0),
            'complexity_3': complexity_triggers.get(3, 0),
            'complexity_4': complexity_triggers.get(4, 0),
            'birds_1': bird_triggers.get(1, 0),
            'birds_2': bird_triggers.get(2, 0),
            'birds_3': bird_triggers.get(3, 0)
        })

    df = pd.DataFrame(session_data)

    # Sort sessions numerically (I1, I2, I3... I10, I11...)
    if not df.empty:
        df['session_num'] = df['session'].str.extract(r'(\d+)').astype(int)
        df = df.sort_values('session_num').drop('session_num', axis=1)

    return df


@st.cache_data(ttl=3600)
def analyze_group_level():
    """Analyze working memory patterns across all participants"""
    loader = UnifiedDataLoader()
    participants = loader.get_participants()

    all_participant_data = []

    for participant in participants:
        sessions = loader.get_sessions(participant)

        for session in sessions:
            result = analyze_memory_sequences(participant, session)
            if not result:
                continue

            ticker = result['ticker_tape']

            # Calculate metrics
            stations = [t for t in ticker if t['type'] == 'STATION']
            checks = [t for t in ticker if t['type'] == 'CHECK']

            total_stations = len(stations)
            total_checks = len(checks)

            avg_stations_per_check = total_stations / total_checks if total_checks > 0 else total_stations

            # Count stations per sequence (to filter out completed sequences)
            sequence_completion_counts = {}
            for item in ticker:
                if item['type'] == 'STATION' and item.get('sequence_id') is not None:
                    seq_id = item['sequence_id']
                    sequence_completion_counts[seq_id] = sequence_completion_counts.get(seq_id, 0) + 1

            # Analyze what triggers checks (FILTER: exclude completed sequences)
            triggers = []
            for i, item in enumerate(ticker):
                if item['type'] == 'CHECK' and i > 0:
                    prev_item = ticker[i-1]
                    if prev_item['type'] == 'STATION':
                        # FILTER: Only count if sequence wasn't completed (< 6 stations)
                        seq_id = prev_item.get('sequence_id')
                        stations_in_seq = sequence_completion_counts.get(seq_id, 0) if seq_id is not None else 0

                        if stations_in_seq < 6:  # Not a completed sequence
                            triggers.append({
                                'control_type': prev_item['control_type'],
                                'bird_count': prev_item['bird_count'],
                                'complexity': prev_item['complexity']
                            })

            # Count trigger types
            direct_triggers = len([t for t in triggers if t['control_type'] == 'Direct'])
            inverted_triggers = len([t for t in triggers if t['control_type'] == 'Inverted'])

            # Average complexity of triggers
            avg_trigger_complexity = np.mean([t['complexity'] for t in triggers]) if triggers else 0

            all_participant_data.append({
                'participant': participant,
                'session': session,
                'total_stations': total_stations,
                'total_checks': total_checks,
                'avg_stations_per_check': avg_stations_per_check,
                'direct_triggers': direct_triggers,
                'inverted_triggers': inverted_triggers,
                'avg_trigger_complexity': avg_trigger_complexity,
                'total_triggers': len(triggers)
            })

    df = pd.DataFrame(all_participant_data)

    # Sort by participant and session
    if not df.empty:
        df['session_num'] = df['session'].str.extract(r'(\d+)').astype(int)
        df = df.sort_values(['participant', 'session_num']).drop('session_num', axis=1)

    return df


st.set_page_config(page_title="Working Memory Analysis", page_icon="🧠", layout="wide")

st.title("🧠 Working Memory Analysis")
st.markdown("**Ticker Tape:** Track when participants check the sequence vs rely on memory")

# Add cache controls to sidebar
add_cache_controls()

# Participant and session selection
loader = UnifiedDataLoader()
participants = loader.get_participants()

# Mode selection
analysis_mode = st.radio(
    "Analysis Mode",
    ["Single Session (Ticker Tape)", "Longitudinal (Pattern Over Time)", "Group Level (All Participants)"],
    horizontal=True
)

if analysis_mode == "Single Session (Ticker Tape)":
    col1, col2 = st.columns(2)

    with col1:
        selected_participant = st.selectbox("Select Participant", participants)

    with col2:
        if selected_participant:
            sessions = loader.get_sessions(selected_participant)
            selected_session = st.selectbox("Select Session", sessions if sessions else [])

    if st.button("🔍 Analyze Working Memory", type="primary"):
        if selected_participant and selected_session:
            with st.spinner("Analyzing memory patterns..."):
                result = analyze_memory_sequences(selected_participant, selected_session)

                if result:
                    st.session_state['memory_result'] = result
                    st.session_state['current_participant'] = selected_participant
                    st.session_state['current_session'] = selected_session

elif analysis_mode == "Longitudinal (Pattern Over Time)":
    selected_participant_long = st.selectbox("Select Participant", participants, key="longitudinal_participant")

    if st.button("📈 Analyze Longitudinal Pattern", type="primary"):
        if selected_participant_long:
            with st.spinner(f"Analyzing {selected_participant_long} across all sessions..."):
                df = analyze_longitudinal_triggers(selected_participant_long)

                if not df.empty:
                    st.session_state['longitudinal_df'] = df
                    st.session_state['longitudinal_participant_name'] = selected_participant_long

else:  # Group Level mode
    if st.button("👥 Analyze All Participants", type="primary"):
        with st.spinner("Analyzing working memory across all participants..."):
            df = analyze_group_level()

            if not df.empty:
                st.session_state['group_level_df'] = df

# Display results if available
if 'memory_result' in st.session_state:
    result = st.session_state['memory_result']
    ticker = result['ticker_tape']

    st.header(f"📊 Results: {st.session_state['current_participant']} - {st.session_state['current_session']}")

    # Summary metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Stations", result['total_stations'])

    with col2:
        st.metric("Total Menu Checks", result['total_checks'])

    with col3:
        avg_stations = result['total_stations'] / result['total_checks'] if result['total_checks'] > 0 else result['total_stations']
        st.metric("Avg Stations Before Check", f"{avg_stations:.1f}")

    # Ticker Tape Display
    st.header("🎞️ Ticker Tape: Station Completion Pattern")

    # Build ticker tape visualization
    ticker_text = []
    for i, item in enumerate(ticker):
        if item['type'] == 'CHECK':
            ticker_text.append(f"**[MENU CHECK]** ({item['stations_completed']} stations completed)")
        else:
            control = item['control_type']
            birds = item['bird_count']
            complexity = item['complexity']
            result_icon = "✅" if item.get('is_correct', False) else "❌"

            ticker_text.append(
                f"{result_icon} Station {item.get('task_id', '?')}: "
                f"{control} / {birds} bird{'s' if birds > 1 else ''} / "
                f"Complexity {complexity}"
            )

    # Display as expandable sections
    for i, text in enumerate(ticker_text):
        st.markdown(f"{i+1}. {text}")

    # Analysis: Which stations trigger checks?
    st.header("📈 Analysis: What Triggers Menu Checks?")

    st.info("""
    **Filter Applied:** Excludes checks from completed sequences (all 6 tasks done).
    Only counts checks where participant stopped mid-sequence, revealing true memory triggers.
    """)

    tab1, tab2, tab3 = st.tabs(["Check Triggers", "Complexity Analysis", "Time Patterns"])

    with tab1:
        st.subheader("Stations Completed Before Each Check")

        check_events = [t for t in ticker if t['type'] == 'CHECK']
        if check_events:
            check_df = pd.DataFrame(check_events)

            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=list(range(1, len(check_events) + 1)),
                y=check_df['stations_completed'],
                marker_color='lightblue'
            ))

            fig.update_layout(
                title="Stations Completed Between Menu Checks",
                xaxis_title="Check Number",
                yaxis_title="Stations Completed",
                height=400
            )

            st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.subheader("Do Hard Tasks Trigger Checks?")

        # Get stations right before checks
        stations_before_check = []
        for i, item in enumerate(ticker):
            if item['type'] == 'CHECK' and i > 0:
                # Look at previous station
                prev_item = ticker[i-1]
                if prev_item['type'] == 'STATION':
                    stations_before_check.append({
                        'complexity': prev_item['complexity'],
                        'control_type': prev_item['control_type'],
                        'bird_count': prev_item['bird_count']
                    })

        if stations_before_check:
            before_df = pd.DataFrame(stations_before_check)

            st.write("**Stations Immediately Before Menu Checks:**")

            complexity_counts = before_df['complexity'].value_counts().sort_index()

            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=[f"Complexity {c}" for c in complexity_counts.index],
                y=complexity_counts.values,
                marker_color='coral'
            ))

            fig.update_layout(
                title="Complexity of Stations Before Checking",
                xaxis_title="Task Complexity",
                yaxis_title="Count",
                height=400
            )

            st.plotly_chart(fig, use_container_width=True)

            st.dataframe(before_df, use_container_width=True)

    with tab3:
        st.subheader("Time Between Checks")

        check_times = [t['time_since_last_check'] for t in ticker if t['type'] == 'CHECK' and t['time_since_last_check'] > 0]

        if check_times:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=list(range(1, len(check_times) + 1)),
                y=check_times,
                mode='lines+markers',
                line=dict(color='green', width=2),
                marker=dict(size=8)
            ))

            fig.update_layout(
                title="Time Between Menu Checks",
                xaxis_title="Check Number",
                yaxis_title="Time Since Last Check (seconds)",
                height=400
            )

            st.plotly_chart(fig, use_container_width=True)

            avg_time = np.mean(check_times)
            st.metric("Average Time Between Checks", f"{avg_time:.1f}s")

    # Raw data table
    with st.expander("📋 View Raw Ticker Tape Data"):
        ticker_df = pd.DataFrame(ticker)
        st.dataframe(ticker_df, use_container_width=True)

# Display longitudinal results if available
if 'longitudinal_df' in st.session_state:
    df = st.session_state['longitudinal_df']
    participant = st.session_state['longitudinal_participant_name']

    st.header(f"📈 Longitudinal Pattern: {participant}")

    st.markdown("**What station types trigger menu checks across sessions?**")

    # Summary metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        total_checks = df['total_checks'].sum()
        st.metric("Total Menu Checks", total_checks)

    with col2:
        avg_checks_per_session = df['total_checks'].mean()
        st.metric("Avg Checks/Session", f"{avg_checks_per_session:.1f}")

    with col3:
        # Most common trigger complexity
        complexity_totals = {
            1: df['complexity_1'].sum(),
            2: df['complexity_2'].sum(),
            3: df['complexity_3'].sum(),
            4: df['complexity_4'].sum()
        }
        most_common_complexity = max(complexity_totals, key=complexity_totals.get)
        st.metric("Most Trigger Complexity", most_common_complexity)

    st.markdown("---")

    # Tabs for different analyses
    tab1, tab2, tab3, tab4 = st.tabs([
        "Control Type (Direct/Inverted)",
        "Bird Count (1/2/3)",
        "Combined View",
        "Raw Data"
    ])

    with tab1:
        st.subheader("Which Control Type Triggers Checks?")

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=df['session'],
            y=df['control_direct'],
            name="Direct Controls",
            mode='lines+markers',
            line=dict(color='blue', width=3)
        ))

        fig.add_trace(go.Scatter(
            x=df['session'],
            y=df['control_inverted'],
            name="Inverted Controls",
            mode='lines+markers',
            line=dict(color='red', width=3)
        ))

        fig.update_layout(
            title="Menu Checks Triggered by Control Type",
            xaxis_title="Session",
            yaxis_title="Number of Checks Triggered",
            xaxis={'categoryorder': 'array', 'categoryarray': df['session'].tolist()},
            height=400,
            hovermode='x unified'
        )

        st.plotly_chart(fig, use_container_width=True)

        # Summary percentages
        total_direct = df['control_direct'].sum()
        total_inverted = df['control_inverted'].sum()
        total = total_direct + total_inverted

        if total > 0:
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Direct Triggers", f"{total_direct} ({total_direct/total*100:.1f}%)")
            with col2:
                st.metric("Inverted Triggers", f"{total_inverted} ({total_inverted/total*100:.1f}%)")

    with tab2:
        st.subheader("Which Bird Count Triggers Checks?")

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=df['session'],
            y=df['birds_1'],
            name="1 Bird",
            mode='lines+markers',
            line=dict(color='lightblue', width=2)
        ))

        fig.add_trace(go.Scatter(
            x=df['session'],
            y=df['birds_2'],
            name="2 Birds",
            mode='lines+markers',
            line=dict(color='blue', width=2)
        ))

        fig.add_trace(go.Scatter(
            x=df['session'],
            y=df['birds_3'],
            name="3 Birds",
            mode='lines+markers',
            line=dict(color='darkblue', width=2)
        ))

        fig.update_layout(
            title="Menu Checks Triggered by Bird Count",
            xaxis_title="Session",
            yaxis_title="Number of Checks Triggered",
            xaxis={'categoryorder': 'array', 'categoryarray': df['session'].tolist()},
            height=400,
            hovermode='x unified'
        )

        st.plotly_chart(fig, use_container_width=True)

        # Summary percentages
        st.markdown("**Overall Distribution:**")
        cols = st.columns(3)
        for idx, bird_count in enumerate([1, 2, 3]):
            col_name = f'birds_{bird_count}'
            total_birds = df[col_name].sum()
            percentage = (total_birds / total_checks * 100) if total_checks > 0 else 0
            with cols[idx]:
                st.metric(f"{bird_count} Bird(s)", f"{total_birds} ({percentage:.1f}%)")

    with tab3:
        st.subheader("Combined View: Control Type & Bird Count")

        st.markdown("**Both direct/inverted control and bird count patterns**")

        # Summary stats at top
        st.markdown("**Overall Breakdown:**")
        summary_cols = st.columns(5)
        with summary_cols[0]:
            st.metric("Total Checks", total_checks)
        with summary_cols[1]:
            pct_direct = (df['control_direct'].sum() / total_checks * 100) if total_checks > 0 else 0
            st.metric("Direct Control", f"{pct_direct:.1f}%")
        with summary_cols[2]:
            pct_inverted = (df['control_inverted'].sum() / total_checks * 100) if total_checks > 0 else 0
            st.metric("Inverted Control", f"{pct_inverted:.1f}%")
        with summary_cols[3]:
            avg_birds = (df['birds_1'].sum()*1 + df['birds_2'].sum()*2 + df['birds_3'].sum()*3) / total_checks if total_checks > 0 else 0
            st.metric("Avg Bird Count", f"{avg_birds:.2f}")
        with summary_cols[4]:
            most_common_birds = max([(1, df['birds_1'].sum()), (2, df['birds_2'].sum()), (3, df['birds_3'].sum())], key=lambda x: x[1])[0]
            st.metric("Most Common", f"{most_common_birds} bird(s)")

        st.markdown("---")

        # Side-by-side visualizations
        col_left, col_right = st.columns(2)

        with col_left:
            st.markdown("##### Control Type Over Time")
            fig1 = go.Figure()

            fig1.add_trace(go.Scatter(
                x=df['session'],
                y=df['control_direct'],
                name="Direct",
                mode='lines+markers',
                line=dict(color='blue', width=3),
                fill='tozeroy',
                fillcolor='rgba(0,0,255,0.1)'
            ))

            fig1.add_trace(go.Scatter(
                x=df['session'],
                y=df['control_inverted'],
                name="Inverted",
                mode='lines+markers',
                line=dict(color='red', width=3),
                fill='tozeroy',
                fillcolor='rgba(255,0,0,0.1)'
            ))

            fig1.update_layout(
                xaxis_title="Session",
                yaxis_title="Checks Triggered",
                xaxis={'categoryorder': 'array', 'categoryarray': df['session'].tolist()},
                height=400,
                hovermode='x unified',
                showlegend=True
            )

            st.plotly_chart(fig1, use_container_width=True)

        with col_right:
            st.markdown("##### Bird Count Over Time")
            fig2 = go.Figure()

            fig2.add_trace(go.Bar(
                x=df['session'],
                y=df['birds_1'],
                name="1 Bird",
                marker_color='lightblue'
            ))

            fig2.add_trace(go.Bar(
                x=df['session'],
                y=df['birds_2'],
                name="2 Birds",
                marker_color='blue'
            ))

            fig2.add_trace(go.Bar(
                x=df['session'],
                y=df['birds_3'],
                name="3 Birds",
                marker_color='darkblue'
            ))

            fig2.update_layout(
                xaxis_title="Session",
                yaxis_title="Checks Triggered",
                xaxis={'categoryorder': 'array', 'categoryarray': df['session'].tolist()},
                barmode='stack',
                height=400,
                hovermode='x unified',
                showlegend=True
            )

            st.plotly_chart(fig2, use_container_width=True)

    with tab4:
        st.subheader("Raw Session Data")
        st.dataframe(df, use_container_width=True)

# Display group-level results if available
if 'group_level_df' in st.session_state:
    df = st.session_state['group_level_df']

    st.header("👥 Group-Level Working Memory Analysis")

    # Summary metrics
    st.subheader("📊 Overall Summary")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Participants", df['participant'].nunique())

    with col2:
        st.metric("Total Sessions", len(df))

    with col3:
        avg_checks = df['avg_stations_per_check'].mean()
        st.metric("Avg Stations Before Check", f"{avg_checks:.1f}")

    st.markdown("---")

    # Tabs for different analyses
    tab1, tab2, tab3, tab4 = st.tabs([
        "By Participant Comparison",
        "Trigger Patterns",
        "Memory Load Trends",
        "Raw Data"
    ])

    with tab1:
        st.subheader("Working Memory Performance by Participant")

        # Aggregate by participant
        participant_summary = df.groupby('participant').agg({
            'total_checks': 'sum',
            'total_stations': 'sum',
            'avg_stations_per_check': 'mean',
            'avg_trigger_complexity': 'mean'
        }).reset_index()

        # Bar chart: Avg stations before check
        fig1 = px.bar(
            participant_summary,
            x='participant',
            y='avg_stations_per_check',
            title="Average Stations Completed Before Checking Menu",
            labels={'avg_stations_per_check': 'Avg Stations Before Check', 'participant': 'Participant'},
            color='avg_stations_per_check',
            color_continuous_scale='Blues'
        )
        fig1.update_layout(height=400)
        st.plotly_chart(fig1, use_container_width=True)

        st.dataframe(participant_summary, use_container_width=True)

    with tab2:
        st.subheader("What Triggers Menu Checks?")

        # Aggregate trigger data
        trigger_summary = df.groupby('participant').agg({
            'direct_triggers': 'sum',
            'inverted_triggers': 'sum',
            'avg_trigger_complexity': 'mean'
        }).reset_index()

        # Stacked bar: Direct vs Inverted triggers
        fig = go.Figure()

        fig.add_trace(go.Bar(
            x=trigger_summary['participant'],
            y=trigger_summary['direct_triggers'],
            name='Direct Control',
            marker_color='blue'
        ))

        fig.add_trace(go.Bar(
            x=trigger_summary['participant'],
            y=trigger_summary['inverted_triggers'],
            name='Inverted Control',
            marker_color='red'
        ))

        fig.update_layout(
            title="Menu Check Triggers by Control Type",
            xaxis_title="Participant",
            yaxis_title="Number of Triggers",
            barmode='stack',
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)

        # Average trigger complexity
        fig2 = px.bar(
            trigger_summary,
            x='participant',
            y='avg_trigger_complexity',
            title="Average Complexity of Tasks That Trigger Checks",
            labels={'avg_trigger_complexity': 'Avg Complexity', 'participant': 'Participant'},
            color='avg_trigger_complexity',
            color_continuous_scale='Reds'
        )
        fig2.update_layout(height=400)
        st.plotly_chart(fig2, use_container_width=True)

    with tab3:
        st.subheader("Memory Load Over Time")

        # Show progression across sessions for each participant
        fig = px.line(
            df,
            x='session',
            y='avg_stations_per_check',
            color='participant',
            title="Working Memory Capacity Across Sessions",
            labels={'avg_stations_per_check': 'Stations Before Check', 'session': 'Session'},
            markers=True
        )
        fig.update_layout(height=500, hovermode='x unified')
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("**Interpretation:** Higher values = participants can hold more tasks in memory before checking")

    with tab4:
        st.subheader("Raw Data: All Participants & Sessions")
        st.dataframe(df, use_container_width=True)

        # Download button
        csv = df.to_csv(index=False)
        st.download_button(
            label="📥 Download CSV",
            data=csv,
            file_name="working_memory_group_analysis.csv",
            mime="text/csv"
        )

else:
    if analysis_mode == "Single Session (Ticker Tape)" and 'memory_result' not in st.session_state:
        st.info("👆 Select a participant and session, then click 'Analyze Working Memory'")
    elif analysis_mode == "Longitudinal (Pattern Over Time)" and 'longitudinal_df' not in st.session_state:
        st.info("👆 Select a participant, then click 'Analyze Longitudinal Pattern'")
    elif analysis_mode == "Group Level (All Participants)" and 'group_level_df' not in st.session_state:
        st.info("👆 Click 'Analyze All Participants' to see group-level patterns")
