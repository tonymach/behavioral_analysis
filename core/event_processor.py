"""
Event processing module for extracting key events and sequences.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple

from config.event_types import EventType, TASK_EVENTS, PERFORMANCE_EVENTS


class EventProcessor:
    """Process and extract meaningful event sequences from raw event data."""

    def __init__(self, events_df: pd.DataFrame):
        """
        Initialize EventProcessor with event data.

        Args:
            events_df: DataFrame containing event data
        """
        self.events = events_df
        self._menu_presses = None
        self._task_events = None
        self._object_manipulations = None

    def get_menu_button_presses(self) -> pd.DataFrame:
        """
        Extract all menu button press events.

        Returns:
            DataFrame of menu button press events
        """
        if self._menu_presses is None:
            # Filter for button press events
            button_presses = self.events[self.events['Type'] == EventType.BUTTON_PRESS].copy()

            # Check if MenuButton was pressed in the Data field
            menu_presses = []
            for _, row in button_presses.iterrows():
                if isinstance(row['Data'], dict):
                    # Check for menu button in various possible locations
                    if row['Data'].get('MenuButton', 0) > 0.5:
                        menu_presses.append(row)
                    elif row['Data'].get('button') == 'menu':
                        menu_presses.append(row)

            self._menu_presses = pd.DataFrame(menu_presses)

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

    def get_object_manipulations(self) -> List[Dict]:
        """
        Extract complete object manipulation sequences.

        Returns:
            List of manipulation sequences with start, moves, and end
        """
        if self._object_manipulations is not None:
            return self._object_manipulations

        manipulations = []

        # Get start and end events
        starts = self.events[self.events['Type'] == EventType.OBJECT_MOVE_START]
        ends = self.events[self.events['Type'] == EventType.OBJECT_MOVE_END]

        # Match starts with ends
        for _, start_event in starts.iterrows():
            start_time = start_event['RelativeTime']

            # Find the next end event
            next_ends = ends[ends['RelativeTime'] > start_time]
            if len(next_ends) > 0:
                end_event = next_ends.iloc[0]
                end_time = end_event['RelativeTime']

                # Get all move events between start and end
                move_events = self.events[
                    (self.events['Type'] == EventType.OBJECT_MOVE) &
                    (self.events['RelativeTime'] >= start_time) &
                    (self.events['RelativeTime'] <= end_time)
                ]

                manipulation = {
                    'start_time': start_time,
                    'end_time': end_time,
                    'duration': end_time - start_time,
                    'num_moves': len(move_events),
                    'start_event': start_event,
                    'end_event': end_event,
                    'move_events': move_events
                }

                # Extract object information if available
                if isinstance(start_event['Data'], dict):
                    manipulation['object_name'] = start_event['Data'].get('ObjectName', 'unknown')

                manipulations.append(manipulation)

        self._object_manipulations = manipulations
        return manipulations

    def get_trials(self) -> List[Dict]:
        """
        Extract trial sequences (from task update to placement).

        Returns:
            List of trial dictionaries
        """
        trials = []
        task_updates = self.events[self.events['Type'] == EventType.TASK_UPDATE]

        for i, (_, task_event) in enumerate(task_updates.iterrows()):
            trial_start = task_event['RelativeTime']

            # Find next task update or session end
            if i < len(task_updates) - 1:
                trial_end = task_updates.iloc[i + 1]['RelativeTime']
            else:
                trial_end = self.events['RelativeTime'].iloc[-1]

            # Get all events in this trial
            trial_events = self.events[
                (self.events['RelativeTime'] >= trial_start) &
                (self.events['RelativeTime'] < trial_end)
            ]

            # Check for placement events
            correct_placements = trial_events[
                trial_events['Type'] == EventType.CORRECT_PLACEMENT
            ]
            incorrect_placements = trial_events[
                trial_events['Type'] == EventType.INCORRECT_PLACEMENT
            ]

            trial = {
                'trial_num': i + 1,
                'start_time': trial_start,
                'end_time': trial_end,
                'duration': trial_end - trial_start,
                'num_correct': len(correct_placements),
                'num_incorrect': len(incorrect_placements),
                'success': len(correct_placements) > 0,
                'events': trial_events
            }

            trials.append(trial)

        return trials

    def calculate_inter_event_intervals(self, event_type: EventType) -> np.ndarray:
        """
        Calculate intervals between consecutive events of the same type.

        Args:
            event_type: Type of event to analyze

        Returns:
            Array of inter-event intervals in seconds
        """
        event_times = self.events[
            self.events['Type'] == event_type
        ]['RelativeTime'].values

        if len(event_times) < 2:
            return np.array([])

        return np.diff(event_times)

    def get_event_sequences(self, sequence_types: List[EventType],
                           max_gap: float = 10.0) -> List[List]:
        """
        Find sequences of specific event types occurring within a time window.

        Args:
            sequence_types: List of event types to look for
            max_gap: Maximum time gap between events in sequence

        Returns:
            List of event sequences
        """
        sequences = []
        relevant_events = self.events[self.events['Type'].isin(sequence_types)]

        if len(relevant_events) == 0:
            return sequences

        current_sequence = []
        last_time = None

        for _, event in relevant_events.iterrows():
            if last_time is None or (event['RelativeTime'] - last_time) <= max_gap:
                current_sequence.append(event)
                last_time = event['RelativeTime']
            else:
                if current_sequence:
                    sequences.append(current_sequence)
                current_sequence = [event]
                last_time = event['RelativeTime']

        if current_sequence:
            sequences.append(current_sequence)

        return sequences

    def get_performance_windows(self, window_size: float = 60.0) -> pd.DataFrame:
        """
        Calculate performance metrics in sliding windows.

        Args:
            window_size: Size of window in seconds

        Returns:
            DataFrame with windowed performance metrics
        """
        windows = []
        max_time = self.events['RelativeTime'].max()

        for start_time in np.arange(0, max_time, window_size / 2):  # 50% overlap
            end_time = start_time + window_size

            window_events = self.events[
                (self.events['RelativeTime'] >= start_time) &
                (self.events['RelativeTime'] < end_time)
            ]

            if len(window_events) == 0:
                continue

            correct = len(window_events[window_events['Type'] == EventType.CORRECT_PLACEMENT])
            incorrect = len(window_events[window_events['Type'] == EventType.INCORRECT_PLACEMENT])
            total_placements = correct + incorrect

            window_data = {
                'start_time': start_time,
                'end_time': end_time,
                'center_time': (start_time + end_time) / 2,
                'num_events': len(window_events),
                'num_correct': correct,
                'num_incorrect': incorrect,
                'success_rate': correct / total_placements if total_placements > 0 else np.nan
            }

            windows.append(window_data)

        return pd.DataFrame(windows)