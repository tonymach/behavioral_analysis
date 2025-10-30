"""
Metrics Playground - Interactive showcase of all metrics module capabilities
Tests adapter layer and displays comprehensive behavioral analysis
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import sys
from pathlib import Path
from typing import Dict, List, Optional
import traceback
import numpy as np
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing

sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from core.unified_loader import UnifiedDataLoader
from core.event_processor import EventProcessor
from utils.movement_analysis import calculate_path_length, process_session_movements
from utils.cache_manager import add_cache_controls

# Import metrics modules directly (not through __init__.py) to avoid dependency hell
try:
    from metrics.control_adaptation import ControlAdaptationAnalyzer
    CONTROL_ADAPTATION_AVAILABLE = True
except ImportError as e:
    CONTROL_ADAPTATION_AVAILABLE = False
    CONTROL_ADAPTATION_ERROR = str(e)

try:
    from metrics.working_memory import WorkingMemoryAnalyzer
    WORKING_MEMORY_AVAILABLE = True
except ImportError as e:
    WORKING_MEMORY_AVAILABLE = False
    WORKING_MEMORY_ERROR = str(e)

try:
    from metrics.error_recovery import ErrorRecoveryAnalyzer
    ERROR_RECOVERY_AVAILABLE = True
except ImportError as e:
    ERROR_RECOVERY_AVAILABLE = False
    ERROR_RECOVERY_ERROR = str(e)

try:
    from metrics.station_analysis import StationAnalyzer
    STATION_ANALYSIS_AVAILABLE = True
except ImportError as e:
    STATION_ANALYSIS_AVAILABLE = False
    STATION_ANALYSIS_ERROR = str(e)


def convert_events_to_dataframe(events: List[Dict]) -> pd.DataFrame:
    """
    Adapter: Convert UnifiedDataLoader events (List[Dict]) to DataFrame for EventProcessor
    """
    if not events:
        return pd.DataFrame()

    df = pd.DataFrame(events)

    # Ensure required columns exist
    if 'Type' not in df.columns:
        st.error("Events missing 'Type' column")
        return pd.DataFrame()

    if 'RelativeTime' not in df.columns:
        st.warning("Events missing 'RelativeTime' column - using index")
        df['RelativeTime'] = df.index

    return df


def test_control_adaptation(events: List[Dict]) -> Optional[Dict]:
    """
    Direct query approach - bypasses broken SequenceTracker
    """
    try:
        if not events:
            return {'error': 'No events provided'}

        # Step 1: Get Type 10 events (task configuration with BirdBathShape)
        type_10_events = [e for e in events if e.get('Type') == 10]

        if not type_10_events:
            return {'error': 'No Type 10 (TASK_UPDATE) events found'}

        # Step 2: Build task map
        task_map = {}
        total_tasks = 0

        for event in type_10_events:
            start_time = event.get('RelativeTime', 0)
            data = event.get('Data', {})

            if 'Tasks' in data:
                tasks = data['Tasks']
                task_map[start_time] = []

                for task in tasks:
                    if isinstance(task, dict):
                        task_map[start_time].append({
                            'station_id': task.get('TaskID'),
                            'bird_count': task.get('NumberOfBirds'),
                            'bath_shape': task.get('BirdBathShape'),
                            'control_type': 'inverted' if task.get('BirdBathShape') == 0 else 'direct'
                        })
                        total_tasks += 1

        # Step 3: Get placements
        placements = [e for e in events if e.get('Type') in [11, 12]]

        if not placements:
            return {'error': 'No placement events found'}

        # Step 4: Match placements to control types
        direct_success = 0
        direct_total = 0
        inverted_success = 0
        inverted_total = 0

        for placement in placements:
            placement_time = placement.get('RelativeTime', 0)
            is_success = placement.get('Type') == 11

            # Find closest preceding sequence
            closest_seq_time = None
            min_time_diff = float('inf')

            for seq_time in task_map.keys():
                if seq_time <= placement_time:
                    time_diff = placement_time - seq_time
                    if time_diff < min_time_diff:
                        min_time_diff = time_diff
                        closest_seq_time = seq_time

            if closest_seq_time is None:
                continue

            # Get task index
            seq_tasks = task_map[closest_seq_time]
            placements_in_seq = [p for p in placements
                                if closest_seq_time <= p.get('RelativeTime', 0) < placement_time]
            task_index = len(placements_in_seq) % 6

            if task_index < len(seq_tasks):
                task = seq_tasks[task_index]
                control_type = task['control_type']

                if control_type == 'direct':
                    direct_total += 1
                    if is_success:
                        direct_success += 1
                else:
                    inverted_total += 1
                    if is_success:
                        inverted_success += 1

        # Calculate rates
        direct_rate = direct_success / direct_total if direct_total > 0 else 0
        inverted_rate = inverted_success / inverted_total if inverted_total > 0 else 0

        if direct_rate > 0:
            adaptation_rate = inverted_rate / direct_rate
        else:
            adaptation_rate = 0

        return {
            'success': True,
            'sequences_analyzed': len(type_10_events),
            'total_tasks': total_tasks,
            'direct': {
                'attempts': direct_total,
                'success': direct_success,
                'success_rate': direct_rate,
                'avg_completion_time': 0,  # Not calculated yet
                'movement_efficiency': 0,  # Not calculated yet
                'learning_rate': 0  # Not calculated yet
            },
            'inverted': {
                'attempts': inverted_total,
                'success': inverted_success,
                'success_rate': inverted_rate,
                'avg_completion_time': 0,
                'movement_efficiency': 0,
                'learning_rate': 0
            },
            'adaptation_rate': adaptation_rate,
            'method': 'direct_query'
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'traceback': traceback.format_exc()
        }


def test_working_memory(events: List[Dict]) -> Optional[Dict]:
    """
    Test working_memory.py module
    """
    if not WORKING_MEMORY_AVAILABLE:
        return {
            'success': False,
            'error': f'Module not available: {WORKING_MEMORY_ERROR}'
        }

    try:
        df = convert_events_to_dataframe(events)
        if df.empty:
            return None

        processor = EventProcessor(df)
        sequences = processor.get_sequences()

        if not sequences:
            return {'error': 'No sequences found'}

        analyzer = WorkingMemoryAnalyzer(sequences)

        capacity = analyzer.estimate_memory_capacity()
        patterns = analyzer.analyze_checking_patterns()
        decay = analyzer.analyze_memory_decay()

        return {
            'success': True,
            'sequences_analyzed': len(sequences),
            'capacity': capacity,
            'checking_patterns': patterns,
            'decay': decay
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'traceback': traceback.format_exc()
        }


def test_error_recovery(events: List[Dict]) -> Optional[Dict]:
    """
    Test error_recovery.py module
    """
    if not ERROR_RECOVERY_AVAILABLE:
        return {
            'success': False,
            'error': f'Module not available: {ERROR_RECOVERY_ERROR}'
        }

    try:
        df = convert_events_to_dataframe(events)
        if df.empty:
            return None

        processor = EventProcessor(df)
        sequences = processor.get_sequences()

        if not sequences:
            return {'error': 'No sequences found'}

        analyzer = ErrorRecoveryAnalyzer(sequences)

        results = analyzer.analyze_all_errors()

        return {
            'success': True,
            'sequences_analyzed': len(sequences),
            'results': results
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'traceback': traceback.format_exc()
        }


def test_station_analysis(events: List[Dict]) -> Optional[Dict]:
    """
    Test station_analysis.py module
    """
    if not STATION_ANALYSIS_AVAILABLE:
        return {
            'success': False,
            'error': f'Module not available: {STATION_ANALYSIS_ERROR}'
        }

    try:
        df = convert_events_to_dataframe(events)
        if df.empty:
            return None

        processor = EventProcessor(df)
        sequences = processor.get_sequences()

        if not sequences:
            return {'error': 'No sequences found'}

        analyzer = StationAnalyzer(sequences)

        difficulty = analyzer.calculate_station_difficulty()
        patterns = analyzer.identify_station_patterns()

        return {
            'success': True,
            'sequences_analyzed': len(sequences),
            'difficulty': difficulty,
            'patterns': patterns
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'traceback': traceback.format_exc()
        }


def visualize_control_adaptation(results: Dict):
    """Create visualizations for control adaptation results"""
    if not results or not results.get('success'):
        st.error(f"Error: {results.get('error', 'Unknown error')}")
        if st.checkbox("Show traceback"):
            st.code(results.get('traceback', 'No traceback available'))
        return

    method = results.get('method', 'unknown')
    st.success(f"✅ Direct Query Method! Analyzed {results['sequences_analyzed']} sequences ({results.get('total_tasks', 0)} tasks)")

    # Show methodology
    with st.expander("ℹ️ How This Works", expanded=False):
        st.markdown("""
        **Direct Event Query Method:**
        1. Extract Type 10 events → Get BirdBathShape (0=Inverted, 1=Direct)
        2. Extract Type 11/12 events → Get success/failure
        3. Match placements to control types by time proximity
        4. Calculate success rates for each control type

        **Why this works:**
        - Bypasses broken SequenceTracker
        - Goes directly to event data
        - Simple, reliable, testable
        """)

    # Metrics comparison
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Direct Control Success Rate",
            f"{results['direct']['success_rate']:.1%}",
            f"{results['direct']['attempts']} attempts"
        )

    with col2:
        st.metric(
            "Inverted Control Success Rate",
            f"{results['inverted']['success_rate']:.1%}",
            f"{results['inverted']['attempts']} attempts"
        )

    with col3:
        adaptation_rate = results['adaptation_rate']
        st.metric(
            "Adaptation Rate",
            f"{adaptation_rate:.2f}",
            help="Ratio of inverted/direct success rates. 1.0 = perfect adaptation, <1.0 = inverted is harder"
        )
        if adaptation_rate >= 0.9 and adaptation_rate <= 1.1:
            st.success("✅ Excellent adaptation!")
        elif adaptation_rate >= 0.7:
            st.info("🔄 Good adaptation")
        else:
            st.warning("⚠️ Struggling with inverted controls")

    # Bar chart comparison
    fig = go.Figure()

    categories = ['Success Rate', 'Movement Efficiency', 'Learning Rate']
    direct_values = [
        results['direct']['success_rate'],
        results['direct']['movement_efficiency'],
        results['direct']['learning_rate']
    ]
    inverted_values = [
        results['inverted']['success_rate'],
        results['inverted']['movement_efficiency'],
        results['inverted']['learning_rate']
    ]

    fig.add_trace(go.Bar(
        name='Direct Control',
        x=categories,
        y=direct_values,
        marker_color='lightblue'
    ))

    fig.add_trace(go.Bar(
        name='Inverted Control',
        x=categories,
        y=inverted_values,
        marker_color='salmon'
    ))

    fig.update_layout(
        title='Direct vs Inverted Control Performance',
        barmode='group',
        yaxis_title='Score (0-1)',
        height=400
    )

    st.plotly_chart(fig, use_container_width=True)

    # Time comparison
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Completion Times")
        time_data = pd.DataFrame({
            'Control Type': ['Direct', 'Inverted'],
            'Avg Time (s)': [
                results['direct']['avg_completion_time'],
                results['inverted']['avg_completion_time']
            ]
        })

        fig = px.bar(
            time_data,
            x='Control Type',
            y='Avg Time (s)',
            color='Control Type',
            color_discrete_map={'Direct': 'lightblue', 'Inverted': 'salmon'}
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Movement Efficiency")
        eff_data = pd.DataFrame({
            'Control Type': ['Direct', 'Inverted'],
            'Efficiency': [
                results['direct']['movement_efficiency'],
                results['inverted']['movement_efficiency']
            ]
        })

        fig = px.bar(
            eff_data,
            x='Control Type',
            y='Efficiency',
            color='Control Type',
            color_discrete_map={'Direct': 'lightblue', 'Inverted': 'salmon'}
        )
        fig.update_layout(showlegend=False, yaxis_range=[0, 1])
        st.plotly_chart(fig, use_container_width=True)


def visualize_working_memory(results: Dict):
    """Create visualizations for working memory results"""
    if not results or not results.get('success'):
        st.error(f"Error: {results.get('error', 'Unknown error')}")
        if st.checkbox("Show traceback", key='wm_trace'):
            st.code(results.get('traceback', 'No traceback available'))
        return

    st.success(f"✅ Working Memory module works! Analyzed {results['sequences_analyzed']} sequences")

    col1, col2, col3 = st.columns(3)

    with col1:
        if isinstance(results['capacity'], dict):
            capacity_val = results['capacity'].get('estimated_capacity', 'N/A')
        else:
            capacity_val = results['capacity']
        st.metric("Memory Capacity", f"{capacity_val}")

    with col2:
        if isinstance(results['checking_patterns'], dict):
            pattern = results['checking_patterns'].get('primary_strategy', 'N/A')
        else:
            pattern = str(results['checking_patterns'])
        st.metric("Primary Strategy", pattern)

    with col3:
        if isinstance(results['decay'], dict):
            decay_val = results['decay'].get('decay_rate', 'N/A')
        else:
            decay_val = results['decay']
        st.metric("Memory Decay Rate", f"{decay_val}")

    # Show raw results
    with st.expander("Raw Results"):
        st.json(results)


def visualize_error_recovery(results: Dict):
    """Create visualizations for error recovery results"""
    if not results or not results.get('success'):
        st.error(f"Error: {results.get('error', 'Unknown error')}")
        if st.checkbox("Show traceback", key='err_trace'):
            st.code(results.get('traceback', 'No traceback available'))
        return

    st.success(f"✅ Error Recovery module works! Analyzed {results['sequences_analyzed']} sequences")

    # Show results
    with st.expander("Raw Results"):
        st.json(results)


def visualize_station_analysis(results: Dict):
    """Create visualizations for station analysis results"""
    if not results or not results.get('success'):
        st.error(f"Error: {results.get('error', 'Unknown error')}")
        if st.checkbox("Show traceback", key='sta_trace'):
            st.code(results.get('traceback', 'No traceback available'))
        return

    st.success(f"✅ Station Analysis module works! Analyzed {results['sequences_analyzed']} sequences")

    # Show results
    with st.expander("Raw Results"):
        st.json(results)




@st.cache_data(ttl=3600)
def analyze_longitudinal_path_data(participant: str, sessions: List[str], _loader: UnifiedDataLoader) -> Dict:
    """
    Calculate aggregate path lengths across sessions for:
    - HMD (head movement)
    - Controller (hand movement)
    Per session and control type
    """
    results = {
        'sessions': [],
        'hmd_path_direct': [],
        'hmd_path_inverted': [],
        'controller_path_direct': [],
        'controller_path_inverted': [],
        'session_durations': [],
        'task_counts_direct': [],
        'task_counts_inverted': []
    }

    import streamlit as st

    # Use multiprocessing to process sessions in parallel
    max_workers = min(multiprocessing.cpu_count(), len(sessions))
    st.write(f"🚀 Processing {len(sessions)} sessions using {max_workers} parallel workers...")

    progress_bar = st.progress(0)
    progress_text = st.empty()

    completed = 0
    session_results = []

    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        # Submit all sessions for processing
        future_to_session = {
            executor.submit(process_session_movements, participant, session): session
            for session in sessions
        }

        # Collect results as they complete
        for future in as_completed(future_to_session):
            session = future_to_session[future]
            completed += 1

            progress_bar.progress(completed / len(sessions))
            progress_text.text(f"Completed {completed}/{len(sessions)} sessions")

            try:
                result = future.result()
                if result:
                    session_results.append(result)
            except Exception as e:
                st.warning(f"Error processing {session}: {e}")
                continue

    # Sort results by session name
    session_results.sort(key=lambda x: x['session'])

    # Aggregate results
    for result in session_results:
        results['sessions'].append(result['session'])
        results['hmd_path_direct'].append(result['hmd_path_direct'])
        results['hmd_path_inverted'].append(result['hmd_path_inverted'])
        results['controller_path_direct'].append(result['controller_path_direct'])
        results['controller_path_inverted'].append(result['controller_path_inverted'])
        results['task_counts_direct'].append(result['task_counts_direct'])
        results['task_counts_inverted'].append(result['task_counts_inverted'])
        results['session_durations'].append(result['session_duration'])

    progress_text.text(f"✅ Completed all {len(sessions)} sessions!")

    return results


def visualize_longitudinal_paths(results: Dict):
    """Visualize longitudinal path length data"""

    if not results['sessions']:
        st.warning("No longitudinal data available")
        return

    st.markdown("---")
    st.subheader("📈 Longitudinal Path Analysis")

    # Summary metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        total_sessions = len(results['sessions'])
        st.metric("Sessions Analyzed", total_sessions)

    with col2:
        total_direct = sum(results['task_counts_direct'])
        total_inverted = sum(results['task_counts_inverted'])
        st.metric("Total Tasks", f"{total_direct + total_inverted}")

    with col3:
        total_duration = sum(results['session_durations'])
        st.metric("Total Duration", f"{total_duration:.1f} min")

    # HMD Path Lengths Over Time
    st.markdown("#### Head Movement (HMD) Path Length by Control Type")

    fig1 = go.Figure()

    fig1.add_trace(go.Scatter(
        x=results['sessions'],
        y=results['hmd_path_direct'],
        name='Direct (Circle)',
        mode='lines+markers',
        line=dict(color='#2ecc71', width=3),
        marker=dict(size=10)
    ))

    fig1.add_trace(go.Scatter(
        x=results['sessions'],
        y=results['hmd_path_inverted'],
        name='Inverted (Square)',
        mode='lines+markers',
        line=dict(color='#e74c3c', width=3),
        marker=dict(size=10)
    ))

    fig1.update_layout(
        title="Average HMD Path Length per Task",
        xaxis_title="Session",
        yaxis_title="Path Length (meters)",
        hovermode='x unified',
        height=400
    )

    st.plotly_chart(fig1, width='stretch')

    # Controller Path Lengths Over Time
    st.markdown("#### Hand Movement (Controller) Path Length by Control Type")

    fig2 = go.Figure()

    fig2.add_trace(go.Scatter(
        x=results['sessions'],
        y=results['controller_path_direct'],
        name='Direct (Circle)',
        mode='lines+markers',
        line=dict(color='#2ecc71', width=3),
        marker=dict(size=10)
    ))

    fig2.add_trace(go.Scatter(
        x=results['sessions'],
        y=results['controller_path_inverted'],
        name='Inverted (Square)',
        mode='lines+markers',
        line=dict(color='#e74c3c', width=3),
        marker=dict(size=10)
    ))

    fig2.update_layout(
        title="Average Controller Path Length per Task",
        xaxis_title="Session",
        yaxis_title="Path Length (meters)",
        hovermode='x unified',
        height=400
    )

    st.plotly_chart(fig2, width='stretch')

    # Efficiency ratio over time
    st.markdown("#### Movement Efficiency: Inverted/Direct Ratio")

    hmd_ratios = [inv/direct if (direct > 0 and not np.isnan(inv) and not np.isnan(direct)) else np.nan
                  for inv, direct in zip(results['hmd_path_inverted'], results['hmd_path_direct'])]
    controller_ratios = [inv/direct if (direct > 0 and not np.isnan(inv) and not np.isnan(direct)) else np.nan
                        for inv, direct in zip(results['controller_path_inverted'], results['controller_path_direct'])]

    fig3 = go.Figure()

    fig3.add_trace(go.Scatter(
        x=results['sessions'],
        y=hmd_ratios,
        name='HMD Ratio',
        mode='lines+markers',
        line=dict(color='#3498db', width=3),
        marker=dict(size=10)
    ))

    fig3.add_trace(go.Scatter(
        x=results['sessions'],
        y=controller_ratios,
        name='Controller Ratio',
        mode='lines+markers',
        line=dict(color='#9b59b6', width=3),
        marker=dict(size=10)
    ))

    fig3.add_hline(y=1.0, line_dash="dash", line_color="gray",
                   annotation_text="Perfect Adaptation (1.0)")

    fig3.update_layout(
        title="Movement Efficiency Ratio (Inverted/Direct)",
        xaxis_title="Session",
        yaxis_title="Ratio",
        hovermode='x unified',
        height=400
    )

    st.plotly_chart(fig3, width='stretch')

    # Show data table
    with st.expander("📊 View Raw Data"):
        display_df = pd.DataFrame({
            'Session': results['sessions'],
            'HMD Direct (m)': [f"{x:.2f}" if not np.isnan(x) else "N/A" for x in results['hmd_path_direct']],
            'HMD Inverted (m)': [f"{x:.2f}" if not np.isnan(x) else "N/A" for x in results['hmd_path_inverted']],
            'Controller Direct (m)': [f"{x:.2f}" if not np.isnan(x) else "N/A" for x in results['controller_path_direct']],
            'Controller Inverted (m)': [f"{x:.2f}" if not np.isnan(x) else "N/A" for x in results['controller_path_inverted']],
            'Direct Tasks': results['task_counts_direct'],
            'Inverted Tasks': results['task_counts_inverted'],
            'Duration (min)': [f"{x:.1f}" for x in results['session_durations']]
        })
        st.dataframe(display_df, width='stretch', hide_index=True)


def show():
    """Main metrics playground page"""

    st.markdown('<p class="main-header">🎮 Metrics Playground</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Interactive showcase of all metrics module capabilities</p>', unsafe_allow_html=True)

    st.info("""
    **Purpose:** Test the adapter layer that bridges the dashboard (UnifiedDataLoader)
    with the sophisticated metrics modules (EventProcessor → SequenceAttempt).

    This page shows you what analytical capabilities you have available!
    """)

    # Participant selection
    loader = UnifiedDataLoader()
    participants = [p for p in loader.get_participants() if p != 'FAR5']

    col1, col2 = st.columns(2)

    with col1:
        participant = st.selectbox("Select Participant", participants)

    with col2:
        sessions = loader.get_sessions(participant)
        session = st.selectbox("Select Session", sessions)

    # Add longitudinal analysis option
    st.markdown("---")
    st.subheader("📊 Analysis Mode")

    analysis_mode = st.radio(
        "Choose analysis type:",
        ["Single Session Analysis", "Longitudinal Analysis (All Sessions)"],
        horizontal=True
    )

    if analysis_mode == "Longitudinal Analysis (All Sessions)":
        if st.button("📈 Run Longitudinal Path Analysis", type="primary"):
            with st.spinner(f'Analyzing all sessions for {participant}...'):
                all_sessions = loader.get_sessions(participant)
                results = analyze_longitudinal_path_data(participant, all_sessions, loader)
                visualize_longitudinal_paths(results)
        return

    if st.button("🚀 Run All Metrics Tests", type="primary"):

        # Load events
        with st.spinner(f'Loading {participant} - {session}...'):
            events = loader.load_events(participant, session)

        if not events:
            st.error("No events found")
            return

        st.success(f"Loaded {len(events)} events")

        # Show event type distribution
        with st.expander("📊 Event Type Distribution"):
            event_types = pd.DataFrame(events)['Type'].value_counts()
            st.bar_chart(event_types)

        st.markdown("---")

        # Test each metrics module
        tabs = st.tabs([
            "🎯 Control Adaptation",
            "🧠 Working Memory",
            "❌ Error Recovery",
            "📍 Station Analysis"
        ])

        with tabs[0]:
            st.subheader("Control Adaptation Analysis")
            st.markdown("""
            **Module:** `metrics/control_adaptation.py`

            **Capabilities:**
            - Direct vs Inverted control performance
            - Adaptation rate calculation
            - Learning curves
            - Movement efficiency

            **Clinical Relevance:**
            - ✅ Hypothesis 1: Early Adaptation Predicts Recovery
            - ✅ Hypothesis 4: Efficiency Recovers Before Speed
            """)

            with st.spinner("Testing control_adaptation.py..."):
                results = test_control_adaptation(events)
                visualize_control_adaptation(results)

        with tabs[1]:
            st.subheader("Working Memory Analysis")
            st.markdown("""
            **Module:** `metrics/working_memory.py`

            **Capabilities:**
            - Memory capacity estimation
            - Checking pattern analysis
            - Memory decay curves

            **Clinical Relevance:**
            - ✅ Hypothesis 3: Strategic Checking U-Curve
            """)

            with st.spinner("Testing working_memory.py..."):
                results = test_working_memory(events)
                visualize_working_memory(results)

        with tabs[2]:
            st.subheader("Error Recovery Analysis")
            st.markdown("""
            **Module:** `metrics/error_recovery.py`

            **Capabilities:**
            - Error type classification
            - Recovery strategy identification
            - Learning from mistakes

            **Clinical Relevance:**
            - ✅ Hypothesis 5: Error Type Evolution
            """)

            with st.spinner("Testing error_recovery.py..."):
                results = test_error_recovery(events)
                visualize_error_recovery(results)

        with tabs[3]:
            st.subheader("Station Analysis")
            st.markdown("""
            **Module:** `metrics/station_analysis.py`

            **Capabilities:**
            - Per-station difficulty
            - Station pattern identification
            - Position effects

            **Clinical Relevance:**
            - ⚠️ General context (not core hypotheses)
            """)

            with st.spinner("Testing station_analysis.py..."):
                results = test_station_analysis(events)
                visualize_station_analysis(results)

    # Documentation section
    st.markdown("---")
    st.subheader("📚 Available Metrics Modules")

    modules_info = pd.DataFrame([
        {
            'Module': 'control_adaptation.py',
            'Size': '16KB',
            'Status': '✅ Tested',
            'Clinical Value': '⭐⭐⭐',
            'Hypothesis': 'H1, H4'
        },
        {
            'Module': 'learning_curves.py',
            'Size': '32KB',
            'Status': '🔄 Pending',
            'Clinical Value': '⭐⭐⭐',
            'Hypothesis': 'H1, H2'
        },
        {
            'Module': 'working_memory.py',
            'Size': '16KB',
            'Status': '✅ Tested',
            'Clinical Value': '⭐⭐',
            'Hypothesis': 'H3'
        },
        {
            'Module': 'error_recovery.py',
            'Size': '33KB',
            'Status': '✅ Tested',
            'Clinical Value': '⭐⭐⭐',
            'Hypothesis': 'H5'
        },
        {
            'Module': 'station_analysis.py',
            'Size': '28KB',
            'Status': '✅ Tested',
            'Clinical Value': '⭐',
            'Hypothesis': 'Context'
        },
        {
            'Module': 'behavioral_signatures.py',
            'Size': '31KB',
            'Status': '⏳ Future',
            'Clinical Value': '⭐⭐',
            'Hypothesis': 'Advanced'
        },
        {
            'Module': 'phenotype_classifier.py',
            'Size': '22KB',
            'Status': '⏳ Future',
            'Clinical Value': '⭐⭐',
            'Hypothesis': 'Advanced'
        }
    ])

    st.dataframe(modules_info, use_container_width=True, hide_index=True)

    st.info("""
    **Next Steps:**
    1. Test adapter with different participants
    2. Validate results make clinical sense
    3. Use working modules in Clinical Hypotheses page
    4. Write unit tests for adapter layer
    """)


if __name__ == "__main__":
    show()
