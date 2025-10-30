"""
Movement Quality Analysis - Advanced kinematics and movement patterns
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from core.unified_loader import UnifiedDataLoader
from utils.session_sorting import sort_sessions_numerically
from utils.cache_manager import add_cache_controls


def quaternion_to_euler(qx, qy, qz, qw):
    """Convert quaternion to euler angles (roll, pitch, yaw) in degrees"""
    rot = R.from_quat([qx, qy, qz, qw])
    return rot.as_euler('xyz', degrees=True)


def calculate_angular_velocity(rotations, timestamps):
    """Calculate angular velocity from rotation data"""
    if len(rotations) < 2:
        return []

    velocities = []
    for i in range(1, len(rotations)):
        dt = timestamps[i] - timestamps[i-1]
        if dt > 0:
            # Convert quaternions to rotation objects
            r1 = R.from_quat(rotations[i-1])
            r2 = R.from_quat(rotations[i])

            # Calculate relative rotation
            rel_rot = r1.inv() * r2

            # Get rotation vector (axis-angle representation)
            rotvec = rel_rot.as_rotvec()

            # Angular velocity magnitude (degrees/sec)
            ang_vel = np.linalg.norm(rotvec) * (180 / np.pi) / dt
            velocities.append(ang_vel)
        else:
            velocities.append(0)

    return velocities


@st.cache_data(ttl=3600)
def analyze_torso_rotations(participant: str, session: str):
    """Analyze torso rotation velocity while holding vs not holding birds"""
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        return {'error': 'No events found'}

    # Get device stats (Type 9) for HMD rotation
    device_stats = [e for e in events if e.get('Type') == 9]

    if not device_stats:
        return {'error': f'No device stats (Type 9) found. Total events: {len(events)}'}

    # Get object move events to know when holding birds
    move_start = [e for e in events if e.get('Type') == 4]
    move_end = [e for e in events if e.get('Type') == 6]

    # Build holding intervals
    holding_intervals = []
    for start in move_start:
        start_time = start.get('RelativeTime')
        # Find corresponding end
        ends = [e for e in move_end if e.get('RelativeTime') > start_time]
        if ends:
            end_time = ends[0].get('RelativeTime')
            holding_intervals.append((start_time, end_time))

    # Calculate rotation velocities
    rotations = []
    timestamps = []
    holding_status = []

    for stat in device_stats:
        time = stat.get('RelativeTime')
        data = stat.get('Data', {})
        quat = data.get('HMDRotation') if isinstance(data, dict) else None

        if quat and len(quat) == 4:
            rotations.append(quat)
            timestamps.append(time)

            # Check if holding during this time
            is_holding = any(start <= time <= end for start, end in holding_intervals)
            holding_status.append(is_holding)

    if not rotations:
        # Debug: show what keys are available
        sample_keys = list(device_stats[0].keys()) if device_stats else []
        return {'error': f'No HMDRotation field in device stats. Found {len(device_stats)} device stats with keys: {sample_keys}'}

    # Calculate angular velocities
    ang_vels = calculate_angular_velocity(rotations, timestamps)

    if not ang_vels:
        return {'error': f'Could not calculate angular velocities. Rotations: {len(rotations)}'}

    # Split by holding status
    holding_vels = [v for v, h in zip(ang_vels, holding_status[1:]) if h]
    not_holding_vels = [v for v, h in zip(ang_vels, holding_status[1:]) if not h]

    return {
        'participant': participant,
        'session': session,
        'avg_rotation_holding': np.mean(holding_vels) if holding_vels else 0,
        'avg_rotation_not_holding': np.mean(not_holding_vels) if not_holding_vels else 0,
        'max_rotation_holding': np.max(holding_vels) if holding_vels else 0,
        'max_rotation_not_holding': np.max(not_holding_vels) if not_holding_vels else 0,
    }


@st.cache_data(ttl=3600)
def analyze_approach_angles(participant: str, session: str):
    """Analyze approach angles to stations (direct vs lateral)"""
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        return None

    # Get placement events and their positions
    placements = [e for e in events if e.get('Type') in [11, 12]]
    device_stats = [e for e in events if e.get('Type') == 9]

    approach_angles = []

    for placement in placements:
        placement_time = placement.get('RelativeTime')
        station_pos = placement.get('StationPosition')

        if not station_pos or len(station_pos) != 3:
            continue

        # Get HMD position 2 seconds before placement
        pre_stats = [s for s in device_stats if placement_time - 2 <= s.get('RelativeTime') < placement_time]

        if pre_stats:
            start_data = pre_stats[0].get('Data', {})
            end_data = pre_stats[-1].get('Data', {})
            start_pos = start_data.get('HMDPosition') if isinstance(start_data, dict) else None
            end_pos = end_data.get('HMDPosition') if isinstance(end_data, dict) else None

            if start_pos and end_pos and len(start_pos) == 3 and len(end_pos) == 3:
                # Calculate movement vector
                move_vec = np.array(end_pos) - np.array(start_pos)

                # Calculate vector to station
                to_station = np.array(station_pos) - np.array(end_pos)

                # Calculate angle between movement and target
                if np.linalg.norm(move_vec) > 0.01 and np.linalg.norm(to_station) > 0.01:
                    move_vec_norm = move_vec / np.linalg.norm(move_vec)
                    to_station_norm = to_station / np.linalg.norm(to_station)

                    dot_product = np.dot(move_vec_norm, to_station_norm)
                    angle = np.arccos(np.clip(dot_product, -1.0, 1.0)) * (180 / np.pi)
                    approach_angles.append(angle)

    if not approach_angles:
        return None

    return {
        'participant': participant,
        'session': session,
        'avg_approach_angle': np.mean(approach_angles),
        'direct_approaches': sum(1 for a in approach_angles if a < 30),  # Within 30 degrees
        'lateral_approaches': sum(1 for a in approach_angles if a >= 30),
        'total_approaches': len(approach_angles)
    }


@st.cache_data(ttl=3600)
def analyze_memory_reversals(participant: str, session: str):
    """Detect path corrections / memory reversals"""
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        return None

    # Get task updates for target locations
    task_updates = [e for e in events if e.get('Type') == 10]
    placements = [e for e in events if e.get('Type') in [11, 12]]
    device_stats = [e for e in events if e.get('Type') == 9]

    reversals = []

    for i, placement in enumerate(placements[:-1]):
        placement_time = placement.get('RelativeTime')

        # Find next task update after this placement
        next_updates = [u for u in task_updates if u.get('RelativeTime') > placement_time]
        if not next_updates:
            continue

        next_update = next_updates[0]
        sequence = next_update.get('TaskSequence', [])

        if not sequence:
            continue

        # Get target station position
        target_station = sequence[0]  # First in sequence is next target
        target_id = target_station.get('StationID')

        # Find this station's position from previous placements
        target_placements = [p for p in placements if p.get('StationID') == target_id]
        if not target_placements:
            continue

        target_pos = target_placements[0].get('StationPosition')
        if not target_pos or len(target_pos) != 3:
            continue

        # Get movement after placement (first 2 seconds)
        movement_stats = [s for s in device_stats if placement_time < s.get('RelativeTime') <= placement_time + 2]

        if len(movement_stats) < 10:  # Need enough samples
            continue

        # Calculate initial heading
        start_data = movement_stats[0].get('Data', {})
        mid_data = movement_stats[len(movement_stats)//4].get('Data', {})
        start_pos = start_data.get('HMDPosition') if isinstance(start_data, dict) else None
        mid_pos = mid_data.get('HMDPosition') if isinstance(mid_data, dict) else None

        if not start_pos or not mid_pos or len(start_pos) != 3 or len(mid_pos) != 3:
            continue

        # Initial movement vector
        initial_vec = np.array(mid_pos) - np.array(start_pos)

        # Vector to target
        to_target = np.array(target_pos) - np.array(start_pos)

        # Calculate initial heading error
        if np.linalg.norm(initial_vec) > 0.1 and np.linalg.norm(to_target) > 0.1:
            initial_vec_norm = initial_vec / np.linalg.norm(initial_vec)
            to_target_norm = to_target / np.linalg.norm(to_target)

            dot_product = np.dot(initial_vec_norm, to_target_norm)
            heading_error = np.arccos(np.clip(dot_product, -1.0, 1.0)) * (180 / np.pi)

            # Check for significant direction changes (potential reversals)
            positions = []
            for s in movement_stats:
                data = s.get('Data', {})
                pos = data.get('HMDPosition') if isinstance(data, dict) else None
                if pos:
                    positions.append(pos)
            if len(positions) > 2:
                path_length = sum(np.linalg.norm(np.array(positions[i+1]) - np.array(positions[i]))
                                 for i in range(len(positions)-1))

                direct_distance = np.linalg.norm(np.array(positions[-1]) - np.array(positions[0]))

                # Path efficiency ratio (1.0 = straight line)
                efficiency = direct_distance / path_length if path_length > 0 else 1.0

                reversals.append({
                    'heading_error': heading_error,
                    'path_efficiency': efficiency,
                    'is_reversal': heading_error > 90  # More than 90 degrees off = reversal
                })

    if not reversals:
        return None

    return {
        'participant': participant,
        'session': session,
        'total_trips': len(reversals),
        'reversal_count': sum(1 for r in reversals if r['is_reversal']),
        'reversal_rate': sum(1 for r in reversals if r['is_reversal']) / len(reversals) * 100,
        'avg_heading_error': np.mean([r['heading_error'] for r in reversals]),
        'avg_path_efficiency': np.mean([r['path_efficiency'] for r in reversals])
    }


@st.cache_data(ttl=3600)
def analyze_head_stabilization(participant: str, session: str):
    """Analyze head roll stability (vestibular control / postural stability)"""
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        return None

    # Get device stats for HMD rotation
    device_stats = [e for e in events if e.get('Type') == 9]

    if not device_stats:
        return None

    # Get object move events to know when holding birds
    move_start = [e for e in events if e.get('Type') == 4]
    move_end = [e for e in events if e.get('Type') == 6]

    # Build holding intervals
    holding_intervals = []
    for start in move_start:
        start_time = start.get('RelativeTime')
        ends = [e for e in move_end if e.get('RelativeTime') > start_time]
        if ends:
            end_time = ends[0].get('RelativeTime')
            holding_intervals.append((start_time, end_time))

    # Extract roll angles
    roll_data = []
    timestamps = []

    for stat in device_stats:
        time = stat.get('RelativeTime')
        data = stat.get('Data', {})
        quat = data.get('HMDRotation') if isinstance(data, dict) else None

        if quat and len(quat) == 4:
            # Convert quaternion to Euler angles
            roll, pitch, yaw = quaternion_to_euler(quat[0], quat[1], quat[2], quat[3])

            # Check if holding
            is_holding = any(start <= time <= end for start, end in holding_intervals)

            roll_data.append({
                'time': time,
                'roll': roll,
                'pitch': pitch,
                'yaw': yaw,
                'holding': is_holding
            })
            timestamps.append(time)

    if not roll_data:
        return None

    # Calculate metrics
    rolls = [d['roll'] for d in roll_data]
    rolls_holding = [d['roll'] for d in roll_data if d['holding']]
    rolls_not_holding = [d['roll'] for d in roll_data if not d['holding']]

    return {
        'participant': participant,
        'session': session,
        'roll_data': roll_data,
        'roll_variance': np.var(rolls),
        'roll_std': np.std(rolls),
        'mean_abs_roll': np.mean(np.abs(rolls)),
        'max_roll': np.max(np.abs(rolls)),
        'roll_variance_holding': np.var(rolls_holding) if rolls_holding else 0,
        'roll_variance_not_holding': np.var(rolls_not_holding) if rolls_not_holding else 0,
        'mean_abs_roll_holding': np.mean(np.abs(rolls_holding)) if rolls_holding else 0,
        'mean_abs_roll_not_holding': np.mean(np.abs(rolls_not_holding)) if rolls_not_holding else 0,
    }


@st.cache_data(ttl=3600)
def analyze_head_stabilization_longitudinal_v2(participants: list):
    """Analyze head stabilization trends across all sessions for multiple participants (v2 with session name fix)"""
    from core.unified_loader import UnifiedDataLoader
    from utils.session_sorting import sort_sessions_numerically

    loader = UnifiedDataLoader()
    all_results = []

    for participant in participants:
        sessions = loader.get_sessions(participant)
        sessions = sort_sessions_numerically(sessions)

        # Filter out non-standard session names that might cause issues
        sessions = [s for s in sessions if s.startswith('I') or s.isdigit()]

        for idx, session in enumerate(sessions):
            result = analyze_head_stabilization(participant, session)
            if result:
                # Try to extract session number, fallback to index
                try:
                    session_num = int(session.replace('I', ''))
                except ValueError:
                    session_num = idx + 1

                all_results.append({
                    'Participant': participant,
                    'Session': session,
                    'Session_Num': session_num,
                    'Roll_Std': result['roll_std'],
                    'Mean_Abs_Roll': result['mean_abs_roll'],
                    'Max_Roll': result['max_roll'],
                    'Roll_Variance_Holding': result['roll_variance_holding'],
                    'Roll_Variance_Not_Holding': result['roll_variance_not_holding'],
                })

    return pd.DataFrame(all_results) if all_results else None


@st.cache_data(ttl=3600)
def analyze_error_timing(participant: str, session: str):
    """Analyze when incorrect placements (Type 12) occur during gameplay"""
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        return None

    # Get placements and sequences
    placements = [e for e in events if e.get('Type') in [11, 12]]
    task_updates = [e for e in events if e.get('Type') == 10]

    if not placements or not task_updates:
        return None

    # Build sequences from Type 10 events
    sequences = []
    for event in task_updates:
        start_time = event.get('RelativeTime', 0)
        data = event.get('Data', {})

        if 'Tasks' in data:
            tasks = data['Tasks']
            task_dict = {}

            for task_idx, task in enumerate(tasks):
                if isinstance(task, dict):
                    bird_count = task.get('NumberOfBirds', 1)
                    bath_shape = task.get('BirdBathShape', 1)

                    control_type = 'Direct' if bath_shape == 1 else 'Inverted'

                    task_dict[task_idx + 1] = {
                        'control_type': control_type,
                        'bird_count': bird_count
                    }

            sequences.append((start_time, task_dict))

    sequences.sort(key=lambda x: x[0])

    # Session duration
    session_start = events[0].get('RelativeTime', 0)
    session_end = events[-1].get('RelativeTime', 0)
    session_duration = session_end - session_start

    # Analyze errors
    error_data = []
    correct_data = []

    for placement in placements:
        placement_time = placement.get('RelativeTime', 0)
        is_error = placement.get('Type') == 12
        task_id = placement.get('Data', {}).get('TaskID')

        # Find which sequence this belongs to
        closest_seq = None
        seq_idx = None
        for idx, (seq_start_time, seq_tasks) in enumerate(reversed(sequences)):
            if seq_start_time <= placement_time:
                closest_seq = (seq_start_time, seq_tasks)
                seq_idx = len(sequences) - 1 - idx
                break

        if closest_seq and task_id in closest_seq[1]:
            task_info = closest_seq[1][task_id]

            # Calculate position in session (percentage)
            session_pct = ((placement_time - session_start) / session_duration * 100) if session_duration > 0 else 0

            data_point = {
                'time': placement_time,
                'session_pct': session_pct,
                'task_id': task_id,
                'control_type': task_info['control_type'],
                'bird_count': task_info['bird_count'],
                'sequence_idx': seq_idx,
                'is_error': is_error
            }

            if is_error:
                error_data.append(data_point)
            else:
                correct_data.append(data_point)

    return {
        'errors': error_data,
        'correct': correct_data,
        'total_errors': len(error_data),
        'total_correct': len(correct_data),
        'error_rate': len(error_data) / len(placements) * 100 if placements else 0,
        'session_duration': session_duration
    }


st.set_page_config(page_title="Movement Quality Analysis", page_icon="🎯", layout="wide")

st.title("🎯 Movement Quality Analysis")
st.markdown("Advanced kinematics: rotations, approach patterns, memory reversals, and movement smoothness")

# Add cache controls to sidebar
add_cache_controls()

# Participant and session selection
loader = UnifiedDataLoader()
all_participants = loader.get_participants()

col1, col2 = st.columns(2)

with col1:
    selected_participant = st.selectbox("Select Participant", all_participants)

with col2:
    if selected_participant:
        sessions = loader.get_sessions(selected_participant)
        sessions = sort_sessions_numerically(sessions)
        selected_session = st.selectbox("Select Session", sessions)

if st.button("🚀 Analyze Movement Quality", type="primary"):
    if not selected_participant or not selected_session:
        st.error("Please select both participant and session")
    else:
        with st.spinner("Analyzing movement patterns..."):

            # Run all analyses
            rotation_results = analyze_torso_rotations(selected_participant, selected_session)
            approach_results = analyze_approach_angles(selected_participant, selected_session)
            reversal_results = analyze_memory_reversals(selected_participant, selected_session)
            error_results = analyze_error_timing(selected_participant, selected_session)
            head_stab_results = analyze_head_stabilization(selected_participant, selected_session)

            # Display results in tabs
            tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
                "Torso Rotations",
                "Approach Patterns",
                "Memory Reversals",
                "Error Patterns",
                "Head Stabilization",
                "Summary"
            ])

            with tab1:
                st.subheader("Rotation Velocity: Holding vs Not Holding Birds")

                if rotation_results and 'error' in rotation_results:
                    st.error(f"⚠️ {rotation_results['error']}")
                elif rotation_results:
                    col1, col2 = st.columns(2)

                    with col1:
                        st.metric("Avg Rotation (Holding)",
                                 f"{rotation_results['avg_rotation_holding']:.1f}°/s")
                        st.metric("Max Rotation (Holding)",
                                 f"{rotation_results['max_rotation_holding']:.1f}°/s")

                    with col2:
                        st.metric("Avg Rotation (Not Holding)",
                                 f"{rotation_results['avg_rotation_not_holding']:.1f}°/s")
                        st.metric("Max Rotation (Not Holding)",
                                 f"{rotation_results['max_rotation_not_holding']:.1f}°/s")

                    # Bar chart comparison
                    fig = go.Figure()
                    fig.add_trace(go.Bar(
                        x=['Holding Bird', 'Not Holding'],
                        y=[rotation_results['avg_rotation_holding'],
                           rotation_results['avg_rotation_not_holding']],
                        marker_color=['lightcoral', 'lightblue']
                    ))

                    fig.update_layout(
                        title="Average Torso Rotation Velocity",
                        yaxis_title="Angular Velocity (°/s)",
                        height=400
                    )

                    st.plotly_chart(fig, use_container_width=True)

                    st.info("**Insight:** Lower rotation velocity while holding suggests more careful, controlled movements")
                else:
                    st.warning("No rotation data available")

            with tab2:
                st.subheader("Station Approach Patterns")

                if approach_results:
                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.metric("Avg Approach Angle",
                                 f"{approach_results['avg_approach_angle']:.1f}°")
                    with col2:
                        st.metric("Direct Approaches",
                                 f"{approach_results['direct_approaches']}")
                    with col3:
                        st.metric("Lateral Approaches",
                                 f"{approach_results['lateral_approaches']}")

                    # Pie chart
                    fig = go.Figure(data=[go.Pie(
                        labels=['Direct (<30°)', 'Lateral (≥30°)'],
                        values=[approach_results['direct_approaches'],
                               approach_results['lateral_approaches']],
                        marker_colors=['lightgreen', 'lightyellow']
                    )])

                    fig.update_layout(
                        title="Approach Strategy Distribution",
                        height=400
                    )

                    st.plotly_chart(fig, use_container_width=True)

                    st.info("**Insight:** More direct approaches suggest better spatial planning and confidence")
                else:
                    st.warning("No approach data available")

            with tab3:
                st.subheader("Memory Reversals & Path Corrections")

                if reversal_results:
                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.metric("Reversal Rate",
                                 f"{reversal_results['reversal_rate']:.1f}%")
                    with col2:
                        st.metric("Avg Heading Error",
                                 f"{reversal_results['avg_heading_error']:.1f}°")
                    with col3:
                        st.metric("Avg Path Efficiency",
                                 f"{reversal_results['avg_path_efficiency']:.2f}")

                    col1, col2 = st.columns(2)

                    with col1:
                        # Reversal count
                        fig = go.Figure()
                        fig.add_trace(go.Bar(
                            x=['Correct Direction', 'Reversals'],
                            y=[reversal_results['total_trips'] - reversal_results['reversal_count'],
                               reversal_results['reversal_count']],
                            marker_color=['lightgreen', 'lightcoral']
                        ))

                        fig.update_layout(
                            title="Path Initiation Accuracy",
                            yaxis_title="Number of Trips",
                            height=350
                        )

                        st.plotly_chart(fig, use_container_width=True)

                    with col2:
                        # Efficiency gauge
                        fig = go.Figure(go.Indicator(
                            mode="gauge+number",
                            value=reversal_results['avg_path_efficiency'] * 100,
                            domain={'x': [0, 1], 'y': [0, 1]},
                            title={'text': "Path Efficiency"},
                            gauge={
                                'axis': {'range': [None, 100]},
                                'bar': {'color': "darkblue"},
                                'steps': [
                                    {'range': [0, 50], 'color': "lightcoral"},
                                    {'range': [50, 75], 'color': "lightyellow"},
                                    {'range': [75, 100], 'color': "lightgreen"}
                                ],
                                'threshold': {
                                    'line': {'color': "red", 'width': 4},
                                    'thickness': 0.75,
                                    'value': 90
                                }
                            }
                        ))

                        fig.update_layout(height=350)
                        st.plotly_chart(fig, use_container_width=True)

                    st.info("**Insight:** High reversal rate suggests working memory challenges - starting movement before knowing the correct target location")
                else:
                    st.warning("No reversal data available")

            with tab4:
                st.subheader("❌ Error Patterns & Learning Curve")

                if error_results and error_results['total_errors'] > 0:
                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.metric("Total Errors", error_results['total_errors'])

                    with col2:
                        st.metric("Error Rate", f"{error_results['error_rate']:.1f}%")

                    with col3:
                        st.metric("Correct Placements", error_results['total_correct'])

                    st.markdown("---")

                    # Error timing in session
                    st.markdown("### When Do Errors Occur?")

                    error_df = pd.DataFrame(error_results['errors'])
                    correct_df = pd.DataFrame(error_results['correct'])

                    if not error_df.empty:
                        # Histogram: Error distribution across session
                        fig = go.Figure()

                        fig.add_trace(go.Histogram(
                            x=error_df['session_pct'],
                            name='Errors',
                            marker_color='red',
                            opacity=0.7,
                            nbinsx=10
                        ))

                        fig.update_layout(
                            title="Error Distribution Across Session Timeline",
                            xaxis_title="Session Progress (%)",
                            yaxis_title="Error Count",
                            height=350,
                            bargap=0.1
                        )

                        st.plotly_chart(fig, use_container_width=True)

                        # Errors by control type
                        st.markdown("### Errors by Control Type")

                        control_errors = error_df['control_type'].value_counts()
                        control_total = pd.concat([error_df, correct_df])['control_type'].value_counts()

                        error_rates = {}
                        for control in control_errors.index:
                            error_rates[control] = (control_errors[control] / control_total[control] * 100) if control in control_total else 0

                        fig2 = go.Figure()

                        fig2.add_trace(go.Bar(
                            x=list(error_rates.keys()),
                            y=list(error_rates.values()),
                            marker_color=['blue' if c == 'Direct' else 'red' for c in error_rates.keys()],
                            text=[f"{v:.1f}%" for v in error_rates.values()],
                            textposition='outside'
                        ))

                        fig2.update_layout(
                            title="Error Rate by Control Type",
                            xaxis_title="Control Type",
                            yaxis_title="Error Rate (%)",
                            height=350,
                            showlegend=False
                        )

                        st.plotly_chart(fig2, use_container_width=True)

                        # Task position analysis
                        st.markdown("### Which Tasks in Sequence Trigger Errors?")

                        task_id_errors = error_df['task_id'].value_counts().sort_index()

                        fig3 = go.Figure()

                        fig3.add_trace(go.Bar(
                            x=task_id_errors.index,
                            y=task_id_errors.values,
                            marker_color='red',
                            text=task_id_errors.values,
                            textposition='outside'
                        ))

                        fig3.update_layout(
                            title="Errors by Task Position (1-6)",
                            xaxis_title="Task # in Sequence",
                            yaxis_title="Error Count",
                            height=300,
                            xaxis=dict(tickmode='linear', tick0=1, dtick=1)
                        )

                        st.plotly_chart(fig3, use_container_width=True)

                        st.info("**Interpretation:** If errors spike at later tasks (4-6), suggests working memory overload.")

                else:
                    st.success("✅ No errors in this session - perfect performance!")

            with tab5:
                st.subheader("Head Stabilization (Vestibular Control)")

                if head_stab_results:
                    # Metrics overview
                    st.markdown("### Roll Stability Metrics")
                    st.markdown("*Measuring how level the head stays during VR task (lower = more stable)*")

                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.metric("Roll Std Dev", f"{head_stab_results['roll_std']:.2f}°",
                                 help="Standard deviation of head tilt - lower is better")
                    with col2:
                        st.metric("Mean Abs Roll", f"{head_stab_results['mean_abs_roll']:.2f}°",
                                 help="Average deviation from level - lower is better")
                    with col3:
                        st.metric("Max Roll", f"{head_stab_results['max_roll']:.2f}°",
                                 help="Maximum head tilt observed")

                    st.markdown("---")

                    # Roll over time
                    st.markdown("### Roll Angle Timeline")

                    roll_df = pd.DataFrame(head_stab_results['roll_data'])

                    fig = go.Figure()

                    # Color by holding status
                    holding_df = roll_df[roll_df['holding']]
                    not_holding_df = roll_df[~roll_df['holding']]

                    fig.add_trace(go.Scatter(
                        x=not_holding_df['time'],
                        y=not_holding_df['roll'],
                        mode='lines',
                        name='Not Holding',
                        line=dict(color='lightblue', width=1),
                        opacity=0.6
                    ))

                    fig.add_trace(go.Scatter(
                        x=holding_df['time'],
                        y=holding_df['roll'],
                        mode='lines',
                        name='Holding Bird',
                        line=dict(color='coral', width=1),
                        opacity=0.8
                    ))

                    # Add zero reference line
                    fig.add_hline(y=0, line_dash="dash", line_color="gray",
                                 annotation_text="Level (0°)")

                    fig.update_layout(
                        title="Head Roll Angle Over Session",
                        xaxis_title="Time (s)",
                        yaxis_title="Roll Angle (°)",
                        height=400,
                        hovermode='x unified'
                    )

                    st.plotly_chart(fig, use_container_width=True)

                    # Distribution comparison
                    st.markdown("### Roll Distribution: Holding vs Not Holding")

                    col1, col2 = st.columns(2)

                    with col1:
                        st.metric("Roll Std (Not Holding)",
                                 f"{np.sqrt(head_stab_results['roll_variance_not_holding']):.2f}°")
                        st.metric("Mean Abs Roll (Not Holding)",
                                 f"{head_stab_results['mean_abs_roll_not_holding']:.2f}°")

                    with col2:
                        st.metric("Roll Std (Holding)",
                                 f"{np.sqrt(head_stab_results['roll_variance_holding']):.2f}°")
                        st.metric("Mean Abs Roll (Holding)",
                                 f"{head_stab_results['mean_abs_roll_holding']:.2f}°")

                    # Histogram
                    fig2 = go.Figure()

                    fig2.add_trace(go.Histogram(
                        x=not_holding_df['roll'],
                        name='Not Holding',
                        marker_color='lightblue',
                        opacity=0.7,
                        nbinsx=30
                    ))

                    fig2.add_trace(go.Histogram(
                        x=holding_df['roll'],
                        name='Holding Bird',
                        marker_color='coral',
                        opacity=0.7,
                        nbinsx=30
                    ))

                    fig2.update_layout(
                        title="Roll Angle Distribution",
                        xaxis_title="Roll Angle (°)",
                        yaxis_title="Count",
                        barmode='overlay',
                        height=350
                    )

                    st.plotly_chart(fig2, use_container_width=True)

                    st.info("""**Interpretation:**
- **Lower roll variance** = better head stabilization (vestibular control)
- **Values closer to 0°** = head stays more level/upright
- **Increased stability while holding** may indicate compensatory postural control
- Improvement over sessions suggests vestibular adaptation to VR environment""")

                else:
                    st.warning("No head rotation data available")

            with tab6:
                st.subheader("Session Summary")

                summary_data = []

                if rotation_results and 'avg_rotation_holding' in rotation_results:
                    summary_data.append({
                        'Metric': 'Torso Rotation (Holding)',
                        'Value': f"{rotation_results['avg_rotation_holding']:.1f}°/s"
                    })
                    summary_data.append({
                        'Metric': 'Torso Rotation (Not Holding)',
                        'Value': f"{rotation_results['avg_rotation_not_holding']:.1f}°/s"
                    })

                if approach_results:
                    summary_data.append({
                        'Metric': 'Avg Approach Angle',
                        'Value': f"{approach_results['avg_approach_angle']:.1f}°"
                    })
                    summary_data.append({
                        'Metric': 'Direct Approach Rate',
                        'Value': f"{approach_results['direct_approaches'] / approach_results['total_approaches'] * 100:.1f}%"
                    })

                if reversal_results:
                    summary_data.append({
                        'Metric': 'Memory Reversal Rate',
                        'Value': f"{reversal_results['reversal_rate']:.1f}%"
                    })
                    summary_data.append({
                        'Metric': 'Path Efficiency',
                        'Value': f"{reversal_results['avg_path_efficiency']:.2f}"
                    })

                if error_results:
                    summary_data.append({
                        'Metric': 'Error Rate',
                        'Value': f"{error_results['error_rate']:.1f}%"
                    })
                    summary_data.append({
                        'Metric': 'Total Errors',
                        'Value': str(error_results['total_errors'])
                    })

                if head_stab_results:
                    summary_data.append({
                        'Metric': 'Head Roll Stability (Std Dev)',
                        'Value': f"{head_stab_results['roll_std']:.2f}°"
                    })
                    summary_data.append({
                        'Metric': 'Mean Abs Roll Deviation',
                        'Value': f"{head_stab_results['mean_abs_roll']:.2f}°"
                    })

                if summary_data:
                    summary_df = pd.DataFrame(summary_data)
                    st.dataframe(summary_df, use_container_width=True, hide_index=True)
                else:
                    st.warning("No summary data available")
