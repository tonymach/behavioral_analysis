"""
Event processing module for extracting key events and sequences.
Updated to support 6-digit sequence-based gameplay with control adaptation.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple

# Event type constants (moved from old config.event_types)
class EventType:
    """Event type enumeration"""
    SESSION_START = 2
    SESSION_END = 3
    OBJECT_MOVE_START = 4
    OBJECT_MOVE = 5
    OBJECT_MOVE_END = 6
    DEVICE_STATS = 9
    TASK_UPDATE = 10
    CORRECT_PLACEMENT = 11
    INCORRECT_PLACEMENT = 12
    SCORE_CHANGE = 13
    MULTIPLIER_CHANGE = 14
    BUTTON_PRESS = 18
    SEQUENCE_CHECK = 18  # Same as BUTTON_PRESS
    RED_BUTTON_PRESS = 18  # Same as BUTTON_PRESS
    BIRD_SPAWN = 20  # Example value

# Event type groups
TASK_EVENTS = [EventType.TASK_UPDATE, EventType.CORRECT_PLACEMENT, EventType.INCORRECT_PLACEMENT]
PERFORMANCE_EVENTS = [EventType.SCORE_CHANGE, EventType.MULTIPLIER_CHANGE]
SEQUENCE_EVENTS = [EventType.BUTTON_PRESS, EventType.SEQUENCE_CHECK]
CONTROL_EVENTS = [EventType.BIRD_SPAWN]
from core.sequence_tracker import SequenceTracker
from core.data_structures import SequenceAttempt, StationCompletion


class EventProcessor:
    """Process and extract meaningful event sequences from raw event data."""

    def __init__(self, events_df: pd.DataFrame):
        """
        Initialize EventProcessor with event data for 6-digit sequence game.

        Args:
            events_df: DataFrame containing event data
        """
        self.events = events_df
        self._menu_presses = None
        self._task_events = None
        self._sequence_tracker = None
        self._sequences = None
        self._control_events = None

    def get_menu_button_presses(self) -> pd.DataFrame:
        """
        Extract all menu check events (Type 18 with CurrentTasks).

        Returns:
            DataFrame of menu check events
        """
        if self._menu_presses is None:
            # Filter for Type 18 events with CurrentTasks
            type_18_events = self.events[self.events['Type'] == 18].copy()

            # Check for CurrentTasks in Data field
            menu_checks = []
            for _, row in type_18_events.iterrows():
                if isinstance(row.get('Data'), dict):
                    # Type 18 with CurrentTasks is a menu check (sequence display)
                    if 'CurrentTasks' in row['Data']:
                        menu_checks.append(row)

            self._menu_presses = pd.DataFrame(menu_checks)

        return self._menu_presses

    def get_task_events(self) -> pd.DataFrame:
        """
        Extract all task-related events.

        Returns:
            DataFrame of task events (updates, placements, etc.)
        """
        if self._task_events is None:
            self._task_events = self.events[
                self.events['Type'].isin(TASK_EVENTS)
            ].copy()

        return self._task_events


    def get_sequences(self) -> List[SequenceAttempt]:
        """
        Extract all 6-digit sequences from event data.

        Returns:
            List of SequenceAttempt objects
        """
        if self._sequences is None:
            if self._sequence_tracker is None:
                self._sequence_tracker = SequenceTracker(self.events)
            self._sequences = self._sequence_tracker.extract_sequences()

        return self._sequences

    def get_station_completions(self) -> List[StationCompletion]:
        """
        Extract all station completions across all sequences.

        Returns:
            List of StationCompletion objects
        """
        sequences = self.get_sequences()
        all_completions = []

        for seq in sequences:
            all_completions.extend(seq.completions)

        return all_completions

    def get_control_events(self) -> pd.DataFrame:
        """
        Extract all control-related events (bird spawns, control type changes).

        Returns:
            DataFrame of control events
        """
        if self._control_events is None:
            self._control_events = self.events[
                self.events['Type'].isin(CONTROL_EVENTS)
            ].copy()

        return self._control_events

    def get_sequence_checks(self) -> pd.DataFrame:
        """
        Extract all sequence check events (when user checks the 6-digit sequence).

        Returns:
            DataFrame of sequence check events
        """
        # Get explicit sequence check events
        sequence_checks = self.events[
            self.events['Type'] == EventType.SEQUENCE_CHECK
        ].copy()

        # Also get menu presses during active sequences
        sequences = self.get_sequences()
        menu_presses = self.get_menu_button_presses()

        # Filter menu presses that occur during sequences
        check_events = []
        for seq in sequences:
            seq_menu = menu_presses[
                (menu_presses['RelativeTime'] >= seq.sequence_hide_time) &
                (menu_presses['RelativeTime'] <= (seq.end_time if seq.end_time else float('inf')))
            ]
            check_events.append(seq_menu)

        if check_events:
            all_checks = pd.concat([sequence_checks] + check_events, ignore_index=True)
            return all_checks.sort_values('RelativeTime').reset_index(drop=True)

        return sequence_checks

    def get_red_button_presses(self) -> pd.DataFrame:
        """
        Extract all red button press events that start sequences.

        Returns:
            DataFrame of red button press events
        """
        return self.events[
            self.events['Type'] == EventType.RED_BUTTON_PRESS
        ].copy()

    def analyze_control_adaptation(self) -> Dict[str, Dict]:
        """
        Analyze performance under different control conditions.

        Returns:
            Dictionary with control adaptation metrics
        """
        sequences = self.get_sequences()

        direct_performances = []
        inverted_performances = []

        for seq in sequences:
            control_perf = seq.get_control_performance()
            if control_perf['direct']['count'] > 0:
                direct_performances.append(control_perf['direct'])
            if control_perf['inverted']['count'] > 0:
                inverted_performances.append(control_perf['inverted'])

        return {
            'direct': {
                'total_attempts': sum(p['count'] for p in direct_performances),
                'avg_success_rate': np.mean([p['success_rate'] for p in direct_performances]) if direct_performances else 0,
                'avg_completion_time': np.mean([p['avg_time'] for p in direct_performances]) if direct_performances else 0,
                'avg_efficiency': np.mean([p['avg_efficiency'] for p in direct_performances]) if direct_performances else 0
            },
            'inverted': {
                'total_attempts': sum(p['count'] for p in inverted_performances),
                'avg_success_rate': np.mean([p['success_rate'] for p in inverted_performances]) if inverted_performances else 0,
                'avg_completion_time': np.mean([p['avg_time'] for p in inverted_performances]) if inverted_performances else 0,
                'avg_efficiency': np.mean([p['avg_efficiency'] for p in inverted_performances]) if inverted_performances else 0
            },
            'adaptation_ratio': (
                (np.mean([p['success_rate'] for p in inverted_performances]) /
                 np.mean([p['success_rate'] for p in direct_performances]))
                if direct_performances and inverted_performances else 0
            )
        }

    def get_multiplier_progression(self) -> pd.DataFrame:
        """
        Track multiplier values over time.

        Returns:
            DataFrame with time and multiplier values
        """
        sequences = self.get_sequences()
        progressions = []

        for seq in sequences:
            for i, completion in enumerate(seq.completions):
                if completion.complete_time:
                    multiplier = self._sequence_tracker.calculate_multiplier_at_time(
                        completion.complete_time, seq
                    )
                    progressions.append({
                        'sequence_id': seq.sequence_id,
                        'time': completion.complete_time,
                        'position': i + 1,
                        'multiplier': multiplier,
                        'checked_before': completion.checked_before,
                        'success': completion.success
                    })

        return pd.DataFrame(progressions) if progressions else pd.DataFrame()