"""
Sequence tracking module for AR memory game.
Handles 6-digit sequence management, multiplier calculation, and checking behavior.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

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
    BIRD_SPAWN = 20

# Event type groups
SEQUENCE_EVENTS = [EventType.BUTTON_PRESS]
CONTROL_EVENTS = [EventType.BIRD_SPAWN]
from core.data_structures import SequenceAttempt, StationCompletion, BirdSpawn


class SequenceTracker:
    """Track and analyze 6-digit memory sequences."""

    def __init__(self, events_df: pd.DataFrame):
        """
        Initialize sequence tracker with event data.

        Args:
            events_df: DataFrame containing all event data
        """
        self.events = events_df
        self._sequences = None
        self._current_sequence = None
        self._multiplier_history = []

    def extract_sequences(self) -> List[SequenceAttempt]:
        """
        Extract all sequence attempts from event data.

        Returns:
            List of SequenceAttempt objects
        """
        if self._sequences is not None:
            return self._sequences

        sequences = []

        # Find all red button presses or task updates that start sequences
        sequence_starts = self._find_sequence_starts()

        for i, start_event in enumerate(sequence_starts):
            # Create sequence from events
            sequence = self._build_sequence(start_event, i)
            if sequence:
                sequences.append(sequence)

        self._sequences = sequences
        return sequences

    def _find_sequence_starts(self) -> List[pd.Series]:
        """Find all events that start a new sequence."""
        # Type 18 events with CurrentTasks are menu checks (sequence displays)
        menu_checks = []

        type_18_events = self.events[self.events['Type'] == 18]

        for _, row in type_18_events.iterrows():
            if isinstance(row.get('Data'), dict):
                if 'CurrentTasks' in row['Data']:
                    menu_checks.append(row)

        return menu_checks

    def _build_sequence(self, start_event: pd.Series, seq_index: int) -> Optional[SequenceAttempt]:
        """
        Build a complete sequence attempt from events.

        Args:
            start_event: The event that started this sequence (Type 18 with CurrentTasks)
            seq_index: Index of this sequence in the session

        Returns:
            SequenceAttempt object or None if invalid
        """
        start_time = start_event['RelativeTime']

        # Extract sequence digits directly from the Type 18 event
        digits = self._extract_digits(start_event)
        if not digits:
            return None

        # Create sequence object
        sequence = SequenceAttempt(
            sequence_id=f"seq_{seq_index}_{int(start_time)}",
            digits=digits,
            button_press_time=start_time,
            sequence_show_time=start_time,  # Type 18 is when sequence shown
            sequence_hide_time=start_time + 2.0,  # User typically looks for ~2 seconds
            start_execution_time=None,
            end_time=None
        )

        # Find all completions for this sequence
        sequence.completions = self._extract_completions(sequence)

        # Find all sequence checks
        sequence.check_times, sequence.check_positions = self._extract_checks(sequence)

        # Extract scoring events
        sequence.score_changes = self._extract_score_changes(sequence)
        sequence.multiplier_changes = self._extract_multiplier_changes(sequence)

        # Set execution times
        if sequence.completions:
            sequence.start_execution_time = sequence.completions[0].start_time
            sequence.end_time = sequence.completions[-1].complete_time

        return sequence


    def _extract_digits(self, task_event: pd.Series) -> List[int]:
        """Extract the 6-digit sequence from Type 18 menu check event."""
        if not isinstance(task_event.get('Data'), dict):
            return []

        data = task_event['Data']

        # Type 18 events have CurrentTasks array
        current_tasks = data.get('CurrentTasks', [])

        if not current_tasks:
            return []

        # Extract TaskID from each task (this is the sequence)
        sequence = []
        for task in current_tasks:
            if isinstance(task, dict) and 'TaskID' in task:
                sequence.append(task['TaskID'])

        # Should have exactly 6 tasks
        if len(sequence) == 6:
            return sequence

        return []

    def _extract_completions(self, sequence: SequenceAttempt) -> List[StationCompletion]:
        """Extract all station completions for a sequence."""
        completions = []

        # Get events in sequence time window
        sequence_events = self._get_sequence_events(sequence)

        # Find bird spawns and match with completions
        bird_spawns = sequence_events[sequence_events['Type'] == EventType.BIRD_SPAWN]
        placements = sequence_events[
            sequence_events['Type'].isin([EventType.CORRECT_PLACEMENT, EventType.INCORRECT_PLACEMENT])
        ]

        for i, (_, placement) in enumerate(placements.iterrows()):
            # Find associated bird spawn
            spawn = self._find_bird_spawn(placement, bird_spawns)

            # Determine which station and position
            station_id, seq_position = self._determine_station_position(
                placement, sequence.digits, i
            )

            # Find movement events
            movement_data = self._extract_movement_data(placement, sequence_events)

            # Check if sequence was checked before this completion
            checked_before = self._was_checked_before(placement['RelativeTime'], sequence.check_times)

            completion = StationCompletion(
                station_id=station_id,
                sequence_position=seq_position,
                bird_spawn=spawn,
                start_time=movement_data['start_time'],
                grab_time=movement_data['grab_time'],
                complete_time=placement['RelativeTime'],
                success=(placement['Type'] == EventType.CORRECT_PLACEMENT),
                bird_selected=movement_data.get('bird_color'),
                target_nest=movement_data.get('target_nest'),
                movement_duration=movement_data.get('duration', 0),
                movement_distance=movement_data.get('distance', 0),
                movement_efficiency=movement_data.get('efficiency', 1.0),
                checked_before=checked_before,
                errors_before=sum(1 for c in completions if not c.success)
            )

            completions.append(completion)

        return completions

    def _get_sequence_events(self, sequence: SequenceAttempt) -> pd.DataFrame:
        """Get all events within a sequence's timeframe."""
        # Find next sequence start or session end
        next_sequence_time = self._find_next_sequence_time(sequence.button_press_time)

        return self.events[
            (self.events['RelativeTime'] >= sequence.button_press_time) &
            (self.events['RelativeTime'] < next_sequence_time)
        ]

    def _find_next_sequence_time(self, current_time: float) -> float:
        """Find when the next sequence starts."""
        # Look for next Type 18 with CurrentTasks
        future_events = self.events[
            (self.events['Type'] == 18) &
            (self.events['RelativeTime'] > current_time)
        ]

        # Filter for those with CurrentTasks
        future_sequences = []
        for _, event in future_events.iterrows():
            if isinstance(event.get('Data'), dict):
                if 'CurrentTasks' in event['Data']:
                    future_sequences.append(event)

        if future_sequences:
            return future_sequences[0]['RelativeTime']

        # Use session end if no more sequences
        return self.events['RelativeTime'].max()

    def _find_bird_spawn(self, placement: pd.Series, spawns: pd.DataFrame) -> BirdSpawn:
        """Find the bird spawn event associated with a placement."""
        # Find most recent spawn before this placement
        prior_spawns = spawns[spawns['RelativeTime'] < placement['RelativeTime']]

        if len(prior_spawns) > 0:
            spawn_event = prior_spawns.iloc[-1]
            return self._parse_bird_spawn(spawn_event)

        # Create default spawn if not found
        return BirdSpawn(
            station_id=1,
            bird_count=1,
            bird_colors=['unknown'],
            bath_color=None,
            bath_shape='circle',
            control_type='direct',
            spawn_time=placement['RelativeTime']
        )

    def _parse_bird_spawn(self, spawn_event: pd.Series) -> BirdSpawn:
        """Parse bird spawn event into BirdSpawn object."""
        data = spawn_event.get('Data', {})
        if not isinstance(data, dict):
            data = {}

        # Determine control type from bath shape
        bath_shape = data.get('bath_shape', data.get('BathShape', 'circle'))
        control_type = 'direct' if bath_shape == 'circle' else 'inverted'

        return BirdSpawn(
            station_id=data.get('station_id', data.get('StationID', 1)),
            bird_count=data.get('bird_count', data.get('NumBirds', 1)),
            bird_colors=data.get('bird_colors', data.get('BirdColors', ['unknown'])),
            bath_color=data.get('bath_color', data.get('BathColor')),
            bath_shape=bath_shape,
            control_type=control_type,
            spawn_time=spawn_event['RelativeTime']
        )

    def _determine_station_position(self, placement: pd.Series, digits: List[int],
                                   completion_index: int) -> Tuple[int, int]:
        """Determine station ID and sequence position."""
        data = placement.get('Data', {})
        if isinstance(data, dict):
            # Try to get from event data
            station_id = data.get('station_id', data.get('StationID'))
            seq_position = data.get('sequence_position', data.get('SequencePosition'))

            if station_id and seq_position:
                return station_id, seq_position

            # If we have station but not position, infer position
            if station_id:
                # The sequence position is based on completion order
                return station_id, completion_index + 1

        # Fallback: assume sequential completion
        if completion_index < len(digits):
            station_id = digits[completion_index]
            return station_id, completion_index + 1

        return 1, completion_index + 1

    def _extract_movement_data(self, placement: pd.Series, events: pd.DataFrame) -> Dict:
        """Extract movement data related to a placement."""
        placement_time = placement['RelativeTime']

        # Find object move events before this placement
        move_events = events[
            (events['Type'].isin([EventType.OBJECT_MOVE_START, EventType.OBJECT_MOVE, EventType.OBJECT_MOVE_END])) &
            (events['RelativeTime'] <= placement_time)
        ]

        if len(move_events) == 0:
            return {
                'start_time': placement_time - 1.0,
                'grab_time': placement_time - 0.5,
                'duration': 0.5,
                'distance': 0,
                'efficiency': 1.0
            }

        # Find the most recent movement sequence
        move_starts = move_events[move_events['Type'] == EventType.OBJECT_MOVE_START]
        if len(move_starts) > 0:
            last_start = move_starts.iloc[-1]
            start_time = last_start['RelativeTime']

            # Find corresponding end
            move_ends = move_events[
                (move_events['Type'] == EventType.OBJECT_MOVE_END) &
                (move_events['RelativeTime'] > start_time)
            ]

            end_time = move_ends.iloc[0]['RelativeTime'] if len(move_ends) > 0 else placement_time

            # Calculate movement metrics
            move_positions = move_events[
                (move_events['Type'] == EventType.OBJECT_MOVE) &
                (move_events['RelativeTime'] >= start_time) &
                (move_events['RelativeTime'] <= end_time)
            ]

            distance = self._calculate_path_distance(move_positions)
            efficiency = self._calculate_path_efficiency(move_positions)

            return {
                'start_time': start_time - 2.0,  # Assume arrival 2 seconds before grab
                'grab_time': start_time,
                'duration': end_time - start_time,
                'distance': distance,
                'efficiency': efficiency,
                'bird_color': last_start.get('Data', {}).get('ObjectColor', 'unknown'),
                'target_nest': placement.get('Data', {}).get('TargetNest', 'unknown')
            }

        return {
            'start_time': placement_time - 1.0,
            'grab_time': placement_time - 0.5,
            'duration': 0.5,
            'distance': 0,
            'efficiency': 1.0
        }

    def _calculate_path_distance(self, move_events: pd.DataFrame) -> float:
        """Calculate total path distance from movement events."""
        if len(move_events) < 2:
            return 0

        total_distance = 0
        positions = []

        for _, event in move_events.iterrows():
            if isinstance(event['Data'], dict):
                pos = event['Data'].get('Position', {})
                if 'x' in pos and 'y' in pos and 'z' in pos:
                    positions.append([pos['x'], pos['y'], pos['z']])

        if len(positions) < 2:
            return 0

        for i in range(1, len(positions)):
            dist = np.linalg.norm(np.array(positions[i]) - np.array(positions[i-1]))
            total_distance += dist

        return total_distance

    def _calculate_path_efficiency(self, move_events: pd.DataFrame) -> float:
        """Calculate path efficiency (direct path / actual path)."""
        if len(move_events) < 2:
            return 1.0

        positions = []
        for _, event in move_events.iterrows():
            if isinstance(event['Data'], dict):
                pos = event['Data'].get('Position', {})
                if 'x' in pos and 'y' in pos and 'z' in pos:
                    positions.append([pos['x'], pos['y'], pos['z']])

        if len(positions) < 2:
            return 1.0

        # Direct distance
        direct_dist = np.linalg.norm(np.array(positions[-1]) - np.array(positions[0]))

        # Actual distance
        actual_dist = self._calculate_path_distance(move_events)

        if actual_dist == 0:
            return 1.0

        return min(direct_dist / actual_dist, 1.0)

    def _was_checked_before(self, completion_time: float, check_times: List[float]) -> bool:
        """Determine if sequence was checked before this completion."""
        if not check_times:
            return False

        # Find the most recent check before this completion
        recent_checks = [t for t in check_times if t < completion_time]
        if not recent_checks:
            return False

        # If checked within last 10 seconds, consider it checked before
        most_recent = max(recent_checks)
        return (completion_time - most_recent) < 10.0

    def _extract_checks(self, sequence: SequenceAttempt) -> Tuple[List[float], List[int]]:
        """Extract sequence check events."""
        check_times = []
        check_positions = []

        # Get events in sequence window
        sequence_events = self._get_sequence_events(sequence)

        # Look for Type 18 events with CurrentTasks (these are checks during execution)
        # Skip the initial one that started this sequence
        type_18_checks = sequence_events[
            (sequence_events['Type'] == 18) &
            (sequence_events['RelativeTime'] > sequence.sequence_show_time + 0.1)
        ]

        for _, check in type_18_checks.iterrows():
            if isinstance(check.get('Data'), dict):
                if 'CurrentTasks' in check['Data']:
                    check_times.append(check['RelativeTime'])

                    # Determine position based on completions so far
                    completions_before = len([
                        c for c in sequence.completions
                        if c.complete_time and c.complete_time < check['RelativeTime']
                    ])
                    check_positions.append(completions_before + 1)

        return check_times, check_positions

    def _extract_score_changes(self, sequence: SequenceAttempt) -> List[Dict]:
        """Extract score change events for this sequence."""
        sequence_events = self._get_sequence_events(sequence)
        score_changes = sequence_events[sequence_events['Type'] == EventType.SCORE_CHANGE]

        changes = []
        for _, event in score_changes.iterrows():
            if isinstance(event['Data'], dict):
                changes.append(event['Data'])
            else:
                changes.append({'RelativeTime': event['RelativeTime']})

        return changes

    def _extract_multiplier_changes(self, sequence: SequenceAttempt) -> List[Dict]:
        """Extract multiplier change events for this sequence."""
        sequence_events = self._get_sequence_events(sequence)
        mult_changes = sequence_events[sequence_events['Type'] == EventType.MULTIPLIER_CHANGE]

        changes = []
        for _, event in mult_changes.iterrows():
            if isinstance(event['Data'], dict):
                changes.append(event['Data'])
            else:
                changes.append({'RelativeTime': event['RelativeTime']})

        return changes

    def calculate_multiplier_at_time(self, time: float, sequence: SequenceAttempt) -> int:
        """
        Calculate the multiplier value at a given time.

        Args:
            time: Relative time to check
            sequence: The sequence to analyze

        Returns:
            Multiplier value (1-6)
        """
        # Start with multiplier 1
        multiplier = 1

        # Track completions without checking
        for completion in sequence.completions:
            if completion.complete_time and completion.complete_time <= time:
                if not completion.checked_before and completion.success:
                    multiplier = min(multiplier + 1, 6)
                elif completion.checked_before:
                    multiplier = 1

        return multiplier

    def get_checking_patterns(self) -> Dict[str, float]:
        """Analyze checking patterns across all sequences."""
        if not self._sequences:
            self.extract_sequences()

        patterns = {
            'never_check': 0,
            'always_check': 0,
            'strategic_check': 0,
            'panic_check': 0
        }

        for seq in self._sequences:
            if seq.num_checks == 0:
                patterns['never_check'] += 1
            elif seq.num_checks >= seq.num_completed:
                patterns['always_check'] += 1
            elif seq.num_checks > 0 and seq.max_streak >= 3:
                patterns['strategic_check'] += 1
            else:
                patterns['panic_check'] += 1

        # Convert to proportions
        total = sum(patterns.values())
        if total > 0:
            patterns = {k: v/total for k, v in patterns.items()}

        return patterns