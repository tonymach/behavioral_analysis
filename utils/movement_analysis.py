"""
Movement Analysis Utilities - Consolidated movement calculation functions

This module consolidates duplicate movement analysis code from:
- metrics_playground.py
- longitudinal_report.py
- movement_3d.py

Single source of truth for movement calculations.
"""
import numpy as np
from typing import List, Dict, Optional, Tuple
from core.unified_loader import UnifiedDataLoader


def calculate_path_length(position_events: List[Dict]) -> float:
    """
    Calculate total distance traveled from position events

    Args:
        position_events: List of position dicts with 'x', 'y', 'z' keys

    Returns:
        Total distance in meters
    """
    if len(position_events) < 2:
        return 0.0

    total_distance = 0.0
    for i in range(1, len(position_events)):
        prev_pos = position_events[i-1]
        curr_pos = position_events[i]

        if prev_pos and curr_pos:
            dx = curr_pos.get('x', 0) - prev_pos.get('x', 0)
            dy = curr_pos.get('y', 0) - prev_pos.get('y', 0)
            dz = curr_pos.get('z', 0) - prev_pos.get('z', 0)

            distance = np.sqrt(dx**2 + dy**2 + dz**2)
            total_distance += distance

    return total_distance


def extract_positions(events: List[Dict], position_key: str = 'HMDPos') -> List[Tuple[float, float, float, float]]:
    """
    Extract position data from Type 9 (DeviceStats) events

    Args:
        events: List of event dictionaries
        position_key: Key to extract ('HMDPos', 'DevicePos', etc.)

    Returns:
        List of (x, y, z, time) tuples
    """
    positions = []

    for event in events:
        if event.get('Type') == 9:  # DEVICE_STATS
            data = event.get('Data', {})
            pos = data.get(position_key)

            if pos and isinstance(pos, dict):
                x = pos.get('x', 0)
                y = pos.get('y', 0)
                z = pos.get('z', 0)
                time = event.get('RelativeTime', 0)

                positions.append((x, y, z, time))

    return positions


def extract_position_dicts(events: List[Dict], position_key: str = 'HMDPos') -> List[Dict]:
    """
    Extract position data as list of dicts (for calculate_path_length)

    Args:
        events: List of event dictionaries
        position_key: Key to extract ('HMDPos', 'DevicePos', etc.)

    Returns:
        List of position dicts with 'x', 'y', 'z' keys
    """
    positions = []

    for event in events:
        if event.get('Type') == 9:  # DEVICE_STATS
            data = event.get('Data', {})
            pos = data.get(position_key)

            if pos and isinstance(pos, dict):
                positions.append(pos)

    return positions


def parse_task_sequences(events: List[Dict]) -> List[Tuple[float, Dict]]:
    """
    Parse Type 10 (TaskUpdate) events to extract task configuration

    Args:
        events: List of event dictionaries

    Returns:
        List of (start_time, task_dict) tuples where task_dict maps task_id -> {control_type, start_time}
    """
    type_10_events = [e for e in events if e.get('Type') == 10]
    sequences = []

    for event in type_10_events:
        start_time = event.get('RelativeTime', 0)
        data = event.get('Data', {})

        if 'Tasks' in data:
            tasks = data['Tasks']
            task_dict = {}

            for task_idx, task in enumerate(tasks):
                if isinstance(task, dict):
                    bath_shape = task.get('BirdBathShape')
                    task_dict[task_idx + 1] = {
                        'control_type': 'inverted' if bath_shape == 0 else 'direct',
                        'start_time': start_time
                    }

            sequences.append((start_time, task_dict))

    # Sort by start time for efficient lookup
    sequences.sort(key=lambda x: x[0])

    return sequences


def process_session_movements(participant: str, session: str) -> Optional[Dict]:
    """
    Process a single session to extract movement metrics by control type

    This is the consolidated version of process_single_session() from
    metrics_playground.py and longitudinal_report.py

    Args:
        participant: Participant ID
        session: Session ID

    Returns:
        Dict with movement metrics or None if processing failed
    """
    try:
        loader = UnifiedDataLoader()
        events = loader.load_events(participant, session)
        if not events:
            return None

        # Parse task sequences
        sequences = parse_task_sequences(events)

        # Get movement and placement events
        movement_events = [e for e in events if e.get('Type') == 9]
        placements = sorted([e for e in events if e.get('Type') in [11, 12]],
                           key=lambda x: x.get('RelativeTime', 0))

        # Initialize accumulators
        hmd_direct = []
        hmd_inverted = []
        controller_direct = []
        controller_inverted = []
        direct_count = 0
        inverted_count = 0

        # Process each placement
        for i, placement in enumerate(placements):
            placement_time = placement.get('RelativeTime', 0)
            placement_data = placement.get('Data', {})

            task_id = placement_data.get('TaskID')
            if task_id is None:
                continue

            # Find closest preceding sequence
            closest_seq = None
            for seq_start_time, seq_tasks in reversed(sequences):
                if seq_start_time <= placement_time:
                    closest_seq = (seq_start_time, seq_tasks)
                    break

            if closest_seq is None:
                continue

            _, seq_tasks = closest_seq
            if task_id not in seq_tasks:
                continue

            task = seq_tasks[task_id]
            control_type = task['control_type']

            # Get movement events for this task
            prev_time = placements[i-1].get('RelativeTime', 0) if i > 0 else closest_seq[0]
            task_movements = [e for e in movement_events
                             if prev_time <= e.get('RelativeTime', 0) <= placement_time]

            # Extract positions
            hmd_positions = [e.get('Data', {}).get('HMDPos') for e in task_movements]
            controller_positions = [e.get('Data', {}).get('DevicePos') for e in task_movements]

            # Calculate path lengths
            hmd_path = calculate_path_length([p for p in hmd_positions if p])
            controller_path = calculate_path_length([p for p in controller_positions if p])

            # Accumulate by control type
            if control_type == 'direct':
                hmd_direct.append(hmd_path)
                controller_direct.append(controller_path)
                direct_count += 1
            else:
                hmd_inverted.append(hmd_path)
                controller_inverted.append(controller_path)
                inverted_count += 1

        return {
            'participant': participant,
            'session': session,
            'hmd_path_direct': np.mean(hmd_direct) if hmd_direct else np.nan,
            'hmd_path_inverted': np.mean(hmd_inverted) if hmd_inverted else np.nan,
            'controller_path_direct': np.mean(controller_direct) if controller_direct else np.nan,
            'controller_path_inverted': np.mean(controller_inverted) if controller_inverted else np.nan,
            'task_counts_direct': direct_count,
            'task_counts_inverted': inverted_count,
            'session_duration': 20.0  # Fixed: all gameplay sessions are 20 minutes
        }

    except Exception as e:
        print(f"Error processing {participant}/{session}: {e}")
        return None


def calculate_movement_velocity(positions: List[Tuple[float, float, float, float]]) -> List[float]:
    """
    Calculate velocity between consecutive position samples

    Args:
        positions: List of (x, y, z, time) tuples

    Returns:
        List of velocity values in m/s
    """
    if len(positions) < 2:
        return []

    velocities = []
    for i in range(1, len(positions)):
        x1, y1, z1, t1 = positions[i-1]
        x2, y2, z2, t2 = positions[i]

        dt = t2 - t1
        if dt > 0:
            distance = np.sqrt((x2-x1)**2 + (y2-y1)**2 + (z2-z1)**2)
            velocity = distance / dt
            velocities.append(velocity)
        else:
            velocities.append(0.0)

    return velocities


def calculate_movement_acceleration(velocities: List[float], timestamps: List[float]) -> List[float]:
    """
    Calculate acceleration from velocity data

    Args:
        velocities: List of velocity values in m/s
        timestamps: List of timestamps for each velocity sample

    Returns:
        List of acceleration values in m/s²
    """
    if len(velocities) < 2:
        return []

    accelerations = []
    for i in range(1, len(velocities)):
        dt = timestamps[i] - timestamps[i-1]
        if dt > 0:
            dv = velocities[i] - velocities[i-1]
            acceleration = dv / dt
            accelerations.append(acceleration)
        else:
            accelerations.append(0.0)

    return accelerations


def detect_stops(velocities: List[float], threshold: float = 0.05) -> List[bool]:
    """
    Detect when participant stops moving

    Args:
        velocities: List of velocity values in m/s
        threshold: Velocity threshold below which is considered stopped (m/s)

    Returns:
        List of booleans indicating stopped state
    """
    return [v < threshold for v in velocities]


def calculate_total_distance(positions: List[Tuple[float, float, float, float]]) -> float:
    """
    Calculate total distance traveled from position tuples

    Args:
        positions: List of (x, y, z, time) tuples

    Returns:
        Total distance in meters
    """
    if len(positions) < 2:
        return 0.0

    total_distance = 0.0
    for i in range(1, len(positions)):
        x1, y1, z1, _ = positions[i-1]
        x2, y2, z2, _ = positions[i]

        distance = np.sqrt((x2-x1)**2 + (y2-y1)**2 + (z2-z1)**2)
        total_distance += distance

    return total_distance


# ============================================================================
# EYE TRACKING EXTRACTION
# ============================================================================

def extract_eye_data(events: List[Dict]) -> List[Tuple[float, float, float, float]]:
    """
    Extract eye gaze position from Type 9 (DeviceStats) events

    Args:
        events: List of event dictionaries

    Returns:
        List of (x, y, z, time) tuples for gaze position
    """
    gaze_positions = []

    for event in events:
        if event.get('Type') == 9:  # DEVICE_STATS
            data = event.get('Data', {})
            gaze = data.get('GazePosition') or data.get('EyePosition')

            if gaze and isinstance(gaze, dict):
                x = gaze.get('x', 0)
                y = gaze.get('y', 0)
                z = gaze.get('z', 0)
                time = event.get('RelativeTime', 0)
                gaze_positions.append((x, y, z, time))

    return gaze_positions


def extract_gaze_targets(events: List[Dict]) -> List[Dict]:
    """
    Extract gaze target information (what they're looking at)

    Args:
        events: List of event dictionaries

    Returns:
        List of dicts with time, target_name, distance
    """
    gaze_targets = []

    for event in events:
        if event.get('Type') == 9:
            data = event.get('Data', {})

            # Check for gaze target info (if available in your data)
            target = data.get('GazeTarget') or data.get('LookingAt')
            if target:
                gaze_targets.append({
                    'time': event.get('RelativeTime', 0),
                    'target': target,
                    'gaze_distance': data.get('GazeDistance', 0)
                })

    return gaze_targets


# ============================================================================
# ROTATION/ORIENTATION EXTRACTION
# ============================================================================

def quaternion_to_euler(qx: float, qy: float, qz: float, qw: float) -> Tuple[float, float, float]:
    """
    Convert quaternion to euler angles (roll, pitch, yaw) in degrees

    Args:
        qx, qy, qz, qw: Quaternion components

    Returns:
        Tuple of (roll, pitch, yaw) in degrees
    """
    # Roll (x-axis rotation)
    sinr_cosp = 2 * (qw * qx + qy * qz)
    cosr_cosp = 1 - 2 * (qx * qx + qy * qy)
    roll = np.arctan2(sinr_cosp, cosr_cosp)

    # Pitch (y-axis rotation)
    sinp = 2 * (qw * qy - qz * qx)
    if abs(sinp) >= 1:
        pitch = np.copysign(np.pi / 2, sinp)
    else:
        pitch = np.arcsin(sinp)

    # Yaw (z-axis rotation)
    siny_cosp = 2 * (qw * qz + qx * qy)
    cosy_cosp = 1 - 2 * (qy * qy + qz * qz)
    yaw = np.arctan2(siny_cosp, cosy_cosp)

    # Convert to degrees
    return (np.degrees(roll), np.degrees(pitch), np.degrees(yaw))


def extract_hmd_rotations(events: List[Dict]) -> List[Tuple[float, float, float, float]]:
    """
    Extract HMD rotation (orientation) from Type 9 events as euler angles

    Args:
        events: List of event dictionaries

    Returns:
        List of (roll, pitch, yaw, time) tuples in degrees
    """
    rotations = []

    for event in events:
        if event.get('Type') == 9:  # DEVICE_STATS
            data = event.get('Data', {})
            rot = data.get('HMDRot')

            if rot and isinstance(rot, dict):
                qx = rot.get('x', 0)
                qy = rot.get('y', 0)
                qz = rot.get('z', 0)
                qw = rot.get('w', 1)

                roll, pitch, yaw = quaternion_to_euler(qx, qy, qz, qw)
                time = event.get('RelativeTime', 0)

                rotations.append((roll, pitch, yaw, time))

    return rotations


def extract_controller_rotations(events: List[Dict]) -> List[Tuple[float, float, float, float]]:
    """
    Extract controller rotation from Type 9 events as euler angles

    Args:
        events: List of event dictionaries

    Returns:
        List of (roll, pitch, yaw, time) tuples in degrees
    """
    rotations = []

    for event in events:
        if event.get('Type') == 9:
            data = event.get('Data', {})
            rot = data.get('DeviceRot')

            if rot and isinstance(rot, dict):
                qx = rot.get('x', 0)
                qy = rot.get('y', 0)
                qz = rot.get('z', 0)
                qw = rot.get('w', 1)

                roll, pitch, yaw = quaternion_to_euler(qx, qy, qz, qw)
                time = event.get('RelativeTime', 0)

                rotations.append((roll, pitch, yaw, time))

    return rotations


def calculate_angular_velocity(rotations: List[Tuple[float, float, float, float]]) -> List[float]:
    """
    Calculate angular velocity from rotation data (degrees/second)

    Args:
        rotations: List of (roll, pitch, yaw, time) tuples

    Returns:
        List of angular velocity magnitudes
    """
    if len(rotations) < 2:
        return []

    angular_velocities = []

    for i in range(1, len(rotations)):
        roll1, pitch1, yaw1, t1 = rotations[i-1]
        roll2, pitch2, yaw2, t2 = rotations[i]

        dt = t2 - t1
        if dt > 0:
            # Calculate change in each axis
            d_roll = roll2 - roll1
            d_pitch = pitch2 - pitch1
            d_yaw = yaw2 - yaw1

            # Magnitude of angular change
            angular_change = np.sqrt(d_roll**2 + d_pitch**2 + d_yaw**2)
            angular_vel = angular_change / dt
            angular_velocities.append(angular_vel)
        else:
            angular_velocities.append(0.0)

    return angular_velocities


# ============================================================================
# SCORE & MULTIPLIER EXTRACTION
# ============================================================================

def extract_score_progression(events: List[Dict]) -> 'pd.DataFrame':
    """
    Extract score changes over time from Type 13 (ScoreChange) events

    Args:
        events: List of event dictionaries

    Returns:
        DataFrame with time, score, score_change, multiplier
    """
    import pandas as pd
    
    score_events = [e for e in events if e.get('Type') == 13]

    rows = []
    for event in score_events:
        data = event.get('Data', {})
        rows.append({
            'time': event.get('RelativeTime', 0),
            'score': data.get('Score', 0),
            'score_change': data.get('ScoreChange', 0),
            'multiplier': data.get('RecallMultiplier', 1)
        })

    return pd.DataFrame(rows)


def extract_multiplier_progression(events: List[Dict]) -> 'pd.DataFrame':
    """
    Extract multiplier changes from Type 14 (MultiplierChange) events

    Args:
        events: List of event dictionaries

    Returns:
        DataFrame with time, old_multiplier, new_multiplier
    """
    import pandas as pd
    
    mult_events = [e for e in events if e.get('Type') == 14]

    rows = []
    for event in mult_events:
        data = event.get('Data', {})
        rows.append({
            'time': event.get('RelativeTime', 0),
            'old_multiplier': data.get('OldMultiplier', 0),
            'new_multiplier': data.get('NewMultiplier', 0)
        })

    return pd.DataFrame(rows)


# ============================================================================
# OBJECT MOVEMENT EXTRACTION (Bird positions during transport)
# ============================================================================

def extract_object_positions(events: List[Dict], object_name: Optional[str] = None) -> List[Tuple[float, float, float, float]]:
    """
    Extract bird position during transport from Type 5 (ObjectMove) events

    Args:
        events: List of event dictionaries
        object_name: Optional filter by object name (e.g., 'BlueJay')

    Returns:
        List of (x, y, z, time) tuples
    """
    positions = []

    for event in events:
        if event.get('Type') == 5:  # ObjectMove
            data = event.get('Data', {})
            obj = data.get('ObjectName', '')

            # Filter by object name if specified
            if object_name and object_name not in obj:
                continue

            pos = data.get('Position', data.get('CurrentPosition'))
            if pos and isinstance(pos, dict):
                x = pos.get('x', 0)
                y = pos.get('y', 0)
                z = pos.get('z', 0)
                time = event.get('RelativeTime', 0)
                positions.append((x, y, z, time))

    return positions


# ============================================================================
# REACTION TIME & TEMPORAL METRICS
# ============================================================================

def calculate_reaction_time(events: List[Dict], instruction_event_type: int = 10) -> List[Dict]:
    """
    Calculate reaction time from instruction to first movement

    Args:
        events: List of event dictionaries
        instruction_event_type: Event type that triggers reaction (default Type 10)

    Returns:
        List of dicts with instruction_time, first_movement_time, reaction_time
    """
    instruction_events = [e for e in events if e.get('Type') == instruction_event_type]
    movement_events = [e for e in events if e.get('Type') == 9]

    reaction_times = []

    for inst_event in instruction_events:
        inst_time = inst_event.get('RelativeTime', 0)

        # Find first movement after instruction
        first_movement = None
        for move_event in movement_events:
            move_time = move_event.get('RelativeTime', 0)
            if move_time > inst_time:
                first_movement = move_time
                break

        if first_movement:
            reaction_times.append({
                'instruction_time': inst_time,
                'first_movement_time': first_movement,
                'reaction_time': first_movement - inst_time
            })

    return reaction_times
