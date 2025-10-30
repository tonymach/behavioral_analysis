"""
Utility functions for loading and processing data for dashboard
"""

import sys
from pathlib import Path
from typing import List, Dict, Optional
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.unified_loader import UnifiedDataLoader
import streamlit as st


@st.cache_data(ttl=3600)
def get_all_participants_summary() -> pd.DataFrame:
    """
    Load summary data for all participants.
    Returns DataFrame with first/last session comparisons.
    """
    loader = UnifiedDataLoader()
    participants = [p for p in loader.get_participants() if p != 'FAR5']

    summary_data = []

    for participant in participants:
        info = loader.get_participant_info(participant)

        if not info['available'] or not info['sessions']:
            continue

        # Get first and last sessions
        first_session = info['sessions'][0]
        last_session = info['sessions'][-1]

        # Load events for both
        first_events = loader.load_events(participant, first_session)
        last_events = loader.load_events(participant, last_session)

        # Calculate metrics
        first_metrics = calculate_session_metrics(first_events)
        last_metrics = calculate_session_metrics(last_events)

        summary_data.append({
            'Participant': participant,
            'Format': info['format'].replace('Format', ''),
            'Sessions': len(info['sessions']),
            'First Session': first_session,
            'Last Session': last_session,
            'Initial Score': first_metrics['score'],
            'Final Score': last_metrics['score'],
            'Initial Efficiency': first_metrics['efficiency'],
            'Final Efficiency': last_metrics['efficiency'],
            'Initial Multiplier': first_metrics['avg_multiplier'],
            'Final Multiplier': last_metrics['avg_multiplier'],
            'Score Change': last_metrics['score'] - first_metrics['score'],
            'Efficiency Change': last_metrics['efficiency'] - first_metrics['efficiency'],
            'Multiplier Change': last_metrics['avg_multiplier'] - first_metrics['avg_multiplier'],
        })

    return pd.DataFrame(summary_data)


def calculate_session_metrics(events: List[Dict]) -> Dict:
    """Calculate metrics for a single session."""

    # Extract sequences (Type 18 with CurrentTasks)
    sequences = []
    for event in events:
        if event.get('Type') == 18:
            data = event.get('Data', {})
            if isinstance(data, dict) and 'CurrentTasks' in data:
                sequences.append(data)

    # Get final score
    score = 0
    for event in events:
        if event.get('Type') == 13:  # SCORE_CHANGE
            data = event.get('Data', {})
            score = data.get('Score', 0)

    # Calculate max possible score
    max_possible = len(sequences) * 21  # 6 tasks * 1-6 multiplier

    # Calculate efficiency
    efficiency = (score / max_possible * 100) if max_possible > 0 else 0

    # Calculate average max multiplier reached
    multipliers = []

    # Extract sequence times from events
    sequence_times = []
    for event in events:
        if event.get('Type') == 18:
            data = event.get('Data', {})
            if isinstance(data, dict) and 'CurrentTasks' in data:
                sequence_times.append(event.get('RelativeTime', 0))

    for i in range(len(sequence_times)):
        start_time = sequence_times[i]
        end_time = sequence_times[i+1] if i+1 < len(sequence_times) else float('inf')

        max_mult = 1
        for event in events:
            event_time = event.get('RelativeTime', 0)
            if start_time <= event_time < end_time:
                if event.get('Type') == 14:  # MULTIPLIER_CHANGE
                    data = event.get('Data', {})
                    # Try both field names (NewMultiplier for XDF, RecallMultiplier for others)
                    mult = data.get('NewMultiplier', data.get('RecallMultiplier', 1))
                    max_mult = max(max_mult, mult)

        multipliers.append(max_mult)

    avg_multiplier = sum(multipliers) / len(multipliers) if multipliers else 1

    return {
        'score': score,
        'efficiency': efficiency,
        'avg_multiplier': avg_multiplier,
        'sequences': len(sequences),
        'max_possible': max_possible
    }


def load_participant_progression(participant: str) -> pd.DataFrame:
    """
    Load progression data for a single participant across all sessions.
    Returns DataFrame with per-session metrics.
    """
    loader = UnifiedDataLoader()
    sessions = loader.get_sessions(participant)

    progression_data = []

    for session in sessions:
        events = loader.load_events(participant, session)

        if not events:
            continue

        metrics = calculate_session_metrics(events)

        progression_data.append({
            'Session': session,
            'Session Number': int(session[1:]) if session[1:].isdigit() else 0,
            'Score': metrics['score'],
            'Efficiency': metrics['efficiency'],
            'Avg Multiplier': metrics['avg_multiplier'],
            'Sequences': metrics['sequences'],
            'Max Possible': metrics['max_possible']
        })

    df = pd.DataFrame(progression_data)
    df = df.sort_values('Session Number')

    return df


def get_sequence_details(participant: str, session: str) -> List[Dict]:
    """
    Get detailed sequence check information for a session.
    Returns list of dictionaries with sequence check details including
    how many tasks were completed before checking.
    """
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    sequences = []

    # Track task completions (Type 10 = task completion)
    task_completions = []
    for event in events:
        if event.get('Type') == 10:  # TASK_COMPLETE
            task_completions.append(event.get('RelativeTime', 0))

    for i, event in enumerate(events):
        if event.get('Type') == 18:
            data = event.get('Data', {})
            if isinstance(data, dict) and 'CurrentTasks' in data:
                current_tasks = data['CurrentTasks']

                # Extract sequence
                sequence = []
                for task in current_tasks:
                    if isinstance(task, dict) and 'TaskID' in task:
                        sequence.append(task['TaskID'])

                if len(sequence) == 6:
                    check_time = event.get('RelativeTime', 0)

                    # Find previous menu check time (or session start)
                    prev_check_time = 0
                    if sequences:
                        prev_check_time = sequences[-1]['time']

                    # Count task completions between previous check and this check
                    tasks_completed = sum(1 for t in task_completions if prev_check_time < t <= check_time)

                    sequences.append({
                        'index': len(sequences),
                        'sequence': sequence,
                        'time': check_time,
                        'tasks_before_check': tasks_completed,
                        'score': data.get('CurrentScore', 0)
                    })

    return sequences
