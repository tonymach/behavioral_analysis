"""
Data Extraction Utilities - Extract detailed information from event streams

This module extracts granular details not covered by basic movement_analysis:
- Sequence configurations (bird colors, stations, complexity)
- Task-level placement details
- Pickup/drop correction detection
- Color code mappings
"""
from typing import List, Dict, Optional, Tuple
import pandas as pd


# Color code mapping
COLOR_MAP = {
    0: 'Red',
    1: 'Blue',
    2: 'Yellow',
    3: 'Green'
}


def get_color_name(color_code: int) -> str:
    """Convert color code to name"""
    return COLOR_MAP.get(color_code, f'Unknown({color_code})')


def extract_sequence_details(events: List[Dict]) -> pd.DataFrame:
    """
    Extract full sequence configurations from Type 10 (TaskUpdate) events

    Args:
        events: List of event dictionaries

    Returns:
        DataFrame with columns: sequence_num, start_time, task_id, station,
        bird_color, control_type, num_birds, scenario
    """
    type_10_events = [e for e in events if e.get('Type') == 10]

    rows = []
    for seq_idx, event in enumerate(type_10_events, 1):
        start_time = event.get('RelativeTime', 0)
        data = event.get('Data', {})
        if not isinstance(data, dict):
            continue
        tasks = data.get('Tasks', [])

        for task_idx, task in enumerate(tasks, 1):
            if not isinstance(task, dict):
                continue

            rows.append({
                'sequence_num': seq_idx,
                'start_time': start_time,
                'task_id': task_idx,
                'station': task.get('CorrectNestIndex', -1),
                'bird_color_code': task.get('CorrectBirdColor', -1),
                'bird_color': get_color_name(task.get('CorrectBirdColor', -1)),
                'control_type': 'inverted' if task.get('BirdBathShape') == 0 else 'direct',
                'num_birds': task.get('NumberOfBirds', 1),
                'scenario': task.get('Scenario', -1)
            })

    return pd.DataFrame(rows)


def extract_task_placements(events: List[Dict]) -> pd.DataFrame:
    """
    Map each placement event to its task details

    Args:
        events: List of event dictionaries

    Returns:
        DataFrame with columns: placement_time, task_id, correct, station,
        bird_color, control_type, num_birds
    """
    # Get sequence details first
    sequences_df = extract_sequence_details(events)

    # Get placement events
    placements = [e for e in events if e.get('Type') in [11, 12]]

    rows = []
    for placement in placements:
        placement_time = placement.get('RelativeTime', 0)
        placement_data = placement.get('Data', {})
        task_id = placement_data.get('TaskID')

        if task_id is None:
            continue

        # Find matching task configuration
        # Get closest sequence before this placement
        matching_seq = sequences_df[
            (sequences_df['start_time'] <= placement_time) &
            (sequences_df['task_id'] == task_id)
        ].sort_values('start_time').tail(1)

        if matching_seq.empty:
            continue

        task_info = matching_seq.iloc[0]

        rows.append({
            'placement_time': placement_time,
            'task_id': task_id,
            'correct': placement.get('Type') == 11,
            'sequence_num': task_info['sequence_num'],
            'station': task_info['station'],
            'bird_color_code': task_info['bird_color_code'],
            'bird_color': task_info['bird_color'],
            'control_type': task_info['control_type'],
            'num_birds': task_info['num_birds']
        })

    return pd.DataFrame(rows)


def detect_pickup_corrections(events: List[Dict],
                              task_start_time: float,
                              task_end_time: float,
                              bird_name: Optional[str] = None) -> Dict:
    """
    Detect pickup/drop correction cycles for a specific task

    Args:
        events: List of event dictionaries
        task_start_time: Start time of task window
        task_end_time: End time of task window (placement time)
        bird_name: Optional bird name to filter (e.g., 'BlueJay', 'RedBird')

    Returns:
        Dict with correction_count, pickup_times, drop_times, correction_segments
    """
    # Get ObjectMoveStart and ObjectMoveEnd events in this window
    task_events = [e for e in events
                   if task_start_time <= e.get('RelativeTime', 0) <= task_end_time]

    pickups = []
    drops = []

    for event in task_events:
        event_type = event.get('Type')
        data = event.get('Data', {})
        obj_name = data.get('ObjectName', '')

        # Filter by bird name if specified
        if bird_name and bird_name not in obj_name:
            continue

        rel_time = event.get('RelativeTime', 0)

        if event_type == 4:  # ObjectMoveStart
            pickups.append({
                'time': rel_time,
                'position': data.get('StartPosition', [0, 0, 0]),
                'bird': obj_name
            })
        elif event_type == 6:  # ObjectMoveEnd
            drops.append({
                'time': rel_time,
                'position': data.get('FinalPosition', [0, 0, 0]),
                'duration': data.get('Duration', 0),
                'bird': obj_name
            })

    # Count corrections: any drop followed by another pickup (except final placement)
    # Correction = pickup → drop → pickup (not final)
    correction_count = max(0, len(pickups) - 1)  # -1 because last pickup is final placement

    # Build correction segments
    segments = []
    for i in range(len(drops)):
        if i < len(pickups) - 1:  # Not the last pickup
            segments.append({
                'correction_num': i + 1,
                'pickup_time': pickups[i]['time'],
                'drop_time': drops[i]['time'],
                'next_pickup_time': pickups[i + 1]['time'],
                'pickup_position': pickups[i]['position'],
                'drop_position': drops[i]['position']
            })

    return {
        'correction_count': correction_count,
        'pickup_times': [p['time'] for p in pickups],
        'drop_times': [d['time'] for d in drops],
        'correction_segments': segments,
        'total_pickups': len(pickups),
        'total_drops': len(drops)
    }


def extract_all_task_corrections(events: List[Dict]) -> pd.DataFrame:
    """
    Extract correction counts for all tasks in a session

    Args:
        events: List of event dictionaries

    Returns:
        DataFrame with task-level correction metrics
    """
    placements_df = extract_task_placements(events)

    rows = []
    for idx, row in placements_df.iterrows():
        # Determine task window
        if idx == 0:
            # First task starts at first sequence
            task_start = events[0].get('RelativeTime', 0)
        else:
            # Task starts after previous placement
            task_start = placements_df.iloc[idx - 1]['placement_time']

        task_end = row['placement_time']

        # Detect corrections
        corrections = detect_pickup_corrections(events, task_start, task_end)

        rows.append({
            'task_id': row['task_id'],
            'placement_time': row['placement_time'],
            'bird_color': row['bird_color'],
            'station': row['station'],
            'control_type': row['control_type'],
            'num_birds': row['num_birds'],
            'correct': row['correct'],
            'correction_count': corrections['correction_count'],
            'total_pickups': corrections['total_pickups'],
            'total_drops': corrections['total_drops']
        })

    return pd.DataFrame(rows)


def get_bird_name_from_color(color_code: int) -> str:
    """
    Map color code to Unity bird object name

    Note: This is an approximation - actual bird names may vary
    """
    mapping = {
        0: 'RedBird',
        1: 'BlueJay',
        2: 'Yellowhammer',
        3: 'GreenFinch'
    }
    return mapping.get(color_code, 'UnknownBird')


def extract_session_summary(events: List[Dict]) -> Dict:
    """
    Extract high-level session summary statistics

    Returns dict with counts, durations, configurations, etc.
    """
    sequences_df = extract_sequence_details(events)
    placements_df = extract_task_placements(events)
    corrections_df = extract_all_task_corrections(events)

    return {
        'total_sequences': sequences_df['sequence_num'].nunique(),
        'total_tasks': len(placements_df),
        'correct_placements': placements_df['correct'].sum(),
        'incorrect_placements': (~placements_df['correct']).sum(),
        'accuracy': placements_df['correct'].mean() if len(placements_df) > 0 else 0,
        'total_corrections': corrections_df['correction_count'].sum(),
        'avg_corrections_per_task': corrections_df['correction_count'].mean(),
        'control_type_counts': placements_df['control_type'].value_counts().to_dict(),
        'complexity_counts': placements_df['num_birds'].value_counts().to_dict(),
        'bird_color_counts': placements_df['bird_color'].value_counts().to_dict()
    }
