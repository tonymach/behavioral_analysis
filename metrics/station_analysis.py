"""
Station-Specific Performance Analysis Module.
Updated for 6-digit sequence game with station-digit mapping and control variations.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from scipy.spatial import distance
from scipy.stats import zscore
import json

import config

# Event type enumeration
class EventType:
    """Event type enumeration"""
    CORRECT_PLACEMENT = 11
    INCORRECT_PLACEMENT = 12
    TASK_UPDATE = 10
    OBJECT_MOVE_START = 4
    OBJECT_MOVE = 5
    OBJECT_MOVE_END = 6
    BIRD_SPAWN = 20

# Event type groups
CONTROL_EVENTS = [EventType.BIRD_SPAWN]
from core.data_structures import SequenceAttempt, StationCompletion
from core.sequence_tracker import SequenceTracker


@dataclass
class StationMetrics:
    """Metrics for individual station performance in sequence game."""
    station_id: int  # 1-6
    total_visits: int
    success_rate: float
    avg_completion_time: float
    # Control-specific metrics
    direct_control_performance: float
    inverted_control_performance: float
    control_confusion_rate: float
    # Bird configuration metrics
    single_bird_success: float
    multi_bird_success: float
    avg_bird_count: float
    # Position in sequence effects
    position_performance: Dict[int, float]  # Performance when station appears at each position (1-6)
    # Color matching
    color_error_types: Dict[str, int]


@dataclass
class DigitStationMapping:
    """Tracks how digits map to stations across sequences."""
    mapping_consistency: float  # How consistent are digit-station mappings
    frequent_mappings: Dict[Tuple[int, int], int]  # (digit, station) -> count
    station_difficulty: Dict[int, float]  # Station ID -> difficulty score
    digit_difficulty: Dict[int, float]  # Digit position -> difficulty score


class StationAnalyzer:
    """Analyze station-specific performance in 6-digit sequence game."""

    def __init__(self, sequences: List[SequenceAttempt]):
        """
        Initialize station analyzer.

        Args:
            sequences: List of sequence attempts to analyze
        """
        self.sequences = sequences
        self._station_metrics = None
        self._digit_mapping = None
        self._control_analysis = None

    def analyze_stations(self) -> Dict[int, StationMetrics]:
        """
        Analyze performance metrics for each station (1-6).

        Returns:
            Dictionary mapping station IDs to their metrics
        """
        if self._station_metrics is not None:
            return self._station_metrics

        # Initialize metrics for all 6 stations
        station_data = {i: {
            'completions': [],
            'control_types': [],
            'bird_counts': [],
            'position_performances': {j: [] for j in range(1, 7)},
            'color_errors': {}
        } for i in range(1, 7)}

        # Collect data from all sequences
        for seq in self.sequences:
            for completion in seq.completions:
                station_id = completion.station_id
                if 1 <= station_id <= 6:
                    station_data[station_id]['completions'].append(completion)
                    station_data[station_id]['control_types'].append(completion.bird_spawn.control_type)
                    station_data[station_id]['bird_counts'].append(completion.bird_spawn.bird_count)
                    station_data[station_id]['position_performances'][completion.sequence_position].append(completion.success)

                    # Track color errors
                    if not completion.success and completion.target_nest:
                        error_key = f"{completion.bird_selected}->{completion.target_nest}"
                        station_data[station_id]['color_errors'][error_key] = \
                            station_data[station_id]['color_errors'].get(error_key, 0) + 1

        # Calculate metrics for each station
        station_metrics = {}
        for station_id in range(1, 7):
            data = station_data[station_id]
            if data['completions']:
                station_metrics[station_id] = self._calculate_station_metrics(station_id, data)

        self._station_metrics = station_metrics
        return station_metrics

    def _calculate_station_metrics(self, station_id: int, data: Dict) -> StationMetrics:
        """
        Calculate metrics for a single station.

        Args:
            station_id: Station identifier (1-6)
            data: Station data collected from sequences

        Returns:
            StationMetrics object
        """
        completions = data['completions']

        # Basic metrics
        total_visits = len(completions)
        successes = [c for c in completions if c.success]
        success_rate = len(successes) / total_visits if total_visits > 0 else 0

        # Timing
        completion_times = [c.total_time for c in completions if c.total_time]
        avg_completion_time = np.mean(completion_times) if completion_times else 0

        # Control-specific performance
        direct_completions = [c for c in completions if c.bird_spawn.control_type == 'direct']
        inverted_completions = [c for c in completions if c.bird_spawn.control_type == 'inverted']

        direct_performance = (sum(1 for c in direct_completions if c.success) /
                            len(direct_completions) if direct_completions else 0)
        inverted_performance = (sum(1 for c in inverted_completions if c.success) /
                              len(inverted_completions) if inverted_completions else 0)

        # Control confusion (errors immediately after control switch)
        confusion_errors = 0
        for i in range(1, len(completions)):
            if (completions[i-1].bird_spawn.control_type != completions[i].bird_spawn.control_type
                and not completions[i].success):
                confusion_errors += 1
        confusion_rate = confusion_errors / (total_visits - 1) if total_visits > 1 else 0

        # Bird configuration performance
        single_bird = [c for c in completions if c.bird_spawn.bird_count == 1]
        multi_bird = [c for c in completions if c.bird_spawn.bird_count > 1]

        single_bird_success = (sum(1 for c in single_bird if c.success) /
                              len(single_bird) if single_bird else 0)
        multi_bird_success = (sum(1 for c in multi_bird if c.success) /
                            len(multi_bird) if multi_bird else 0)

        avg_bird_count = np.mean(data['bird_counts']) if data['bird_counts'] else 1

        # Position-specific performance
        position_performance = {}
        for pos in range(1, 7):
            pos_successes = data['position_performances'][pos]
            if pos_successes:
                position_performance[pos] = np.mean(pos_successes)

        return StationMetrics(
            station_id=station_id,
            total_visits=total_visits,
            success_rate=success_rate,
            avg_completion_time=avg_completion_time,
            direct_control_performance=direct_performance,
            inverted_control_performance=inverted_performance,
            control_confusion_rate=confusion_rate,
            single_bird_success=single_bird_success,
            multi_bird_success=multi_bird_success,
            avg_bird_count=avg_bird_count,
            position_performance=position_performance,
            color_error_types=data['color_errors']
        )

    def analyze_digit_station_mapping(self) -> DigitStationMapping:
        """
        Analyze how digit positions map to station IDs across sequences.

        Returns:
            DigitStationMapping object with analysis
        """
        if self._digit_mapping is not None:
            return self._digit_mapping

        # Track all digit-station mappings
        mapping_counts = {}  # (digit_value, station_id) -> count
        station_difficulties = {i: [] for i in range(1, 7)}
        digit_position_difficulties = {i: [] for i in range(1, 7)}

        for seq in self.sequences:
            # Map digits to stations
            for i, digit in enumerate(seq.digits):
                position = i + 1  # 1-6
                station_id = digit  # The digit value IS the station ID

                # Track mapping frequency
                mapping_key = (digit, station_id)
                mapping_counts[mapping_key] = mapping_counts.get(mapping_key, 0) + 1

                # Find completion for this position
                completion = next((c for c in seq.completions
                                 if c.sequence_position == position), None)

                if completion:
                    # Track difficulty by station
                    station_difficulties[station_id].append(not completion.success)
                    # Track difficulty by position
                    digit_position_difficulties[position].append(not completion.success)

        # Calculate mapping consistency
        # Since digits directly map to stations, consistency should be 1.0
        # unless there's randomization we're not aware of
        mapping_consistency = 1.0

        # Calculate station difficulty scores
        station_difficulty = {}
        for station_id, errors in station_difficulties.items():
            if errors:
                station_difficulty[station_id] = np.mean(errors)
            else:
                station_difficulty[station_id] = 0

        # Calculate position difficulty scores
        digit_difficulty = {}
        for position, errors in digit_position_difficulties.items():
            if errors:
                digit_difficulty[position] = np.mean(errors)
            else:
                digit_difficulty[position] = 0

        mapping = DigitStationMapping(
            mapping_consistency=mapping_consistency,
            frequent_mappings=mapping_counts,
            station_difficulty=station_difficulty,
            digit_difficulty=digit_difficulty
        )

        self._digit_mapping = mapping
        return mapping

    def create_difficulty_heatmap(self) -> Dict:
        """
        Create a difficulty heatmap based on station performance.

        Returns:
            Dictionary with heatmap data
        """
        station_metrics = self.analyze_all_stations()

        if not station_metrics:
            return {}

        # Create difficulty scores (inverse of success rate)
        difficulty_map = {}
        positions = []
        difficulties = []

        for station_id, metrics in station_metrics.items():
            difficulty = 1 - metrics.success_rate
            difficulty_map[station_id] = {
                'position': metrics.position,
                'difficulty': difficulty,
                'error_rate': 1 - metrics.success_rate,
                'avg_time': metrics.avg_completion_time
            }
            positions.append(metrics.position)
            difficulties.append(difficulty)

        # Calculate spatial clustering of difficult stations
        if len(positions) > 3:
            positions_array = np.array(positions)
            difficulties_array = np.array(difficulties)

            # Find high-difficulty clusters
            high_difficulty_mask = difficulties_array > np.median(difficulties_array)
            high_diff_positions = positions_array[high_difficulty_mask]

            if len(high_diff_positions) > 1:
                # Calculate centroid of difficult stations
                difficulty_centroid = np.mean(high_diff_positions, axis=0)
                difficulty_spread = np.std(high_diff_positions, axis=0)
            else:
                difficulty_centroid = None
                difficulty_spread = None
        else:
            difficulty_centroid = None
            difficulty_spread = None

        return {
            'station_difficulties': difficulty_map,
            'avg_difficulty': np.mean(difficulties) if difficulties else 0,
            'difficulty_variance': np.var(difficulties) if difficulties else 0,
            'hardest_station': max(difficulty_map, key=lambda k: difficulty_map[k]['difficulty']) if difficulty_map else None,
            'easiest_station': min(difficulty_map, key=lambda k: difficulty_map[k]['difficulty']) if difficulty_map else None,
            'difficulty_centroid': difficulty_centroid.tolist() if difficulty_centroid is not None else None,
            'difficulty_spread': difficulty_spread.tolist() if difficulty_spread is not None else None
        }

    def analyze_visual_attention_distribution(self) -> Dict:
        """
        Analyze how visual attention is distributed across stations.

        Returns:
            Dictionary with attention distribution metrics
        """
        if not self._has_gaze_data():
            return {'gaze_data_available': False}

        station_metrics = self.analyze_all_stations()
        attention_distribution = {}

        total_gaze_time = 0
        station_gaze_times = {}

        for station_id, metrics in station_metrics.items():
            # Get gaze events near this station
            gaze_time = self._calculate_total_gaze_time(station_id, metrics.position)
            station_gaze_times[station_id] = gaze_time
            total_gaze_time += gaze_time

        # Calculate attention proportions
        if total_gaze_time > 0:
            for station_id, gaze_time in station_gaze_times.items():
                attention_distribution[station_id] = {
                    'proportion': gaze_time / total_gaze_time,
                    'total_time': gaze_time,
                    'efficiency': station_metrics[station_id].success_rate / (gaze_time / total_gaze_time) if gaze_time > 0 else 0
                }

        # Calculate attention entropy (distribution uniformity)
        if attention_distribution:
            proportions = [v['proportion'] for v in attention_distribution.values()]
            proportions = [p for p in proportions if p > 0]
            if proportions:
                attention_entropy = -np.sum([p * np.log2(p) for p in proportions])
            else:
                attention_entropy = 0
        else:
            attention_entropy = 0

        return {
            'gaze_data_available': True,
            'station_attention': attention_distribution,
            'attention_entropy': attention_entropy,
            'most_attended': max(attention_distribution, key=lambda k: attention_distribution[k]['proportion']) if attention_distribution else None,
            'least_attended': min(attention_distribution, key=lambda k: attention_distribution[k]['proportion']) if attention_distribution else None
        }

    def _extract_station_positions(self) -> Dict[int, Tuple[float, float, float]]:
        """Extract station positions from event data."""
        if self._station_positions is not None:
            return self._station_positions

        station_positions = {}

        # Look for object placement events that contain position data
        placement_events = self.events[
            self.events['Type'].isin([
                EventType.CORRECT_PLACEMENT,
                EventType.INCORRECT_PLACEMENT,
                EventType.OBJECT_MOVE_END
            ])
        ]

        for _, event in placement_events.iterrows():
            if isinstance(event['Data'], dict):
                # Try to extract station ID and position
                station_id = event['Data'].get('station_id',
                            event['Data'].get('NestID',
                            event['Data'].get('target_id', None)))

                if station_id is not None:
                    # Try to get position
                    if 'FinalPosition' in event['Data']:
                        pos_data = event['Data']['FinalPosition']
                        if isinstance(pos_data, (list, tuple)) and len(pos_data) >= 3:
                            position = (pos_data[0], pos_data[1], pos_data[2])
                        elif isinstance(pos_data, dict):
                            position = (pos_data.get('x', 0), pos_data.get('y', 0), pos_data.get('z', 0))
                        else:
                            position = (0, 0, 0)
                    elif 'position' in event['Data']:
                        pos_data = event['Data']['position']
                        if isinstance(pos_data, dict):
                            position = (pos_data.get('x', 0), pos_data.get('y', 0), pos_data.get('z', 0))
                        else:
                            position = (0, 0, 0)
                    else:
                        # Use a default grid position
                        position = self._default_station_position(station_id)

                    station_positions[station_id] = position

        # If no positions found, create default positions
        if not station_positions:
            for i in range(config.NUM_STATIONS):
                station_positions[i] = self._default_station_position(i)

        self._station_positions = station_positions
        return station_positions

    def _default_station_position(self, station_id: int) -> Tuple[float, float, float]:
        """Generate default station position in a grid layout."""
        # Arrange in 2x3 grid
        row = station_id // 3
        col = station_id % 3
        x = (col - 1) * 0.5  # -0.5, 0, 0.5
        y = 1.5  # Fixed height
        z = (row - 0.5) * 0.5  # -0.25, 0.25
        return (x, y, z)

    def _get_station_events(self, station_id: int) -> pd.DataFrame:
        """Get all events related to a specific station."""
        station_events = []

        for _, event in self.events.iterrows():
            if isinstance(event['Data'], dict):
                event_station = event['Data'].get('station_id',
                               event['Data'].get('NestID',
                               event['Data'].get('target_id', -1)))
                if event_station == station_id:
                    station_events.append(event)

        return pd.DataFrame(station_events)

    def _calculate_completion_times(self, station_id: int) -> List[float]:
        """Calculate completion times for a station."""
        completion_times = []
        station_events = self._get_station_events(station_id)

        # Group events by trial
        for _, event in station_events.iterrows():
            if event['Type'] in [EventType.CORRECT_PLACEMENT, EventType.INCORRECT_PLACEMENT]:
                # Find the preceding task update
                preceding_events = self.events[
                    (self.events['RelativeTime'] < event['RelativeTime']) &
                    (self.events['Type'] == EventType.TASK_UPDATE)
                ]
                if len(preceding_events) > 0:
                    task_start = preceding_events.iloc[-1]['RelativeTime']
                    completion_time = event['RelativeTime'] - task_start
                    completion_times.append(completion_time)

        return completion_times

    def _calculate_gaze_metrics(self, station_id: int, position: Tuple[float, float, float]) -> Dict:
        """Calculate gaze metrics for a station."""
        if not self._has_gaze_data():
            return {}

        # Find gaze events near this station position
        gaze_durations = []
        gaze_radius = 0.2  # 20cm radius around station

        for _, row in self.continuous.iterrows():
            if 'Gaze_X' in row and not pd.isna(row['Gaze_X']):
                # Calculate distance from gaze to station
                gaze_pos = (row.get('Gaze_X', 0), row.get('Gaze_Y', 0), row.get('Gaze_Z', 0))
                dist = distance.euclidean(gaze_pos, position)

                if dist < gaze_radius:
                    gaze_durations.append(1.0 / 60)  # Assuming 60Hz

        return {
            'avg_duration': np.sum(gaze_durations) if gaze_durations else 0,
            'total_fixations': len(gaze_durations)
        }

    def _calculate_approach_efficiency(self, station_id: int, position: Tuple[float, float, float]) -> float:
        """Calculate approach path efficiency to station."""
        # Find movements toward this station
        station_events = self._get_station_events(station_id)

        if len(station_events) == 0:
            return 0

        efficiencies = []

        for _, event in station_events.iterrows():
            # Get controller path leading to this event
            event_time = event['RelativeTime']
            approach_window = self.continuous[
                (self.continuous['RelativeTime'] >= event_time - 2) &
                (self.continuous['RelativeTime'] <= event_time)
            ]

            if len(approach_window) > 1 and all(col in approach_window.columns
                                                for col in ['Controller_X', 'Controller_Y', 'Controller_Z']):
                start_pos = (approach_window.iloc[0]['Controller_X'],
                           approach_window.iloc[0]['Controller_Y'],
                           approach_window.iloc[0]['Controller_Z'])

                # Calculate actual vs optimal distance
                positions = approach_window[['Controller_X', 'Controller_Y', 'Controller_Z']].values
                actual_distance = np.sum(np.sqrt(np.sum(np.diff(positions, axis=0)**2, axis=1)))
                optimal_distance = distance.euclidean(start_pos, position)

                if actual_distance > 0:
                    efficiency = optimal_distance / actual_distance
                    efficiencies.append(min(1.0, efficiency))

        return np.mean(efficiencies) if efficiencies else 0

    def _analyze_error_types(self, station_events: pd.DataFrame) -> Dict[str, int]:
        """Classify error types for a station."""
        error_types = {
            'wrong_object': 0,
            'wrong_location': 0,
            'timeout': 0,
            'premature': 0
        }

        error_events = station_events[station_events['Type'] == EventType.INCORRECT_PLACEMENT]

        for _, error in error_events.iterrows():
            if isinstance(error['Data'], dict):
                # Try to classify error
                if error['Data'].get('error_type'):
                    error_type = error['Data']['error_type']
                    if error_type in error_types:
                        error_types[error_type] += 1
                else:
                    # Default classification
                    error_types['wrong_location'] += 1

        return error_types

    def _check_first_visit_success(self, station_id: int) -> bool:
        """Check if first visit to station was successful."""
        station_events = self._get_station_events(station_id)

        if len(station_events) == 0:
            return False

        first_event = station_events.iloc[0]
        return first_event['Type'] == EventType.CORRECT_PLACEMENT

    def _calculate_revisit_frequency(self, station_id: int) -> float:
        """Calculate how often the station is revisited."""
        station_events = self._get_station_events(station_id)

        if len(station_events) <= 1:
            return 0

        # Count transitions away and back
        revisits = 0
        last_station = station_id

        for _, event in self.events.iterrows():
            if isinstance(event['Data'], dict):
                current_station = event['Data'].get('station_id', -1)
                if current_station != -1:
                    if current_station == station_id and last_station != station_id:
                        revisits += 1
                    last_station = current_station

        return revisits

    def _extract_station_sequences(self) -> List[List[int]]:
        """Extract sequences of station visits."""
        sequences = []
        current_sequence = []

        for _, event in self.events.iterrows():
            if isinstance(event['Data'], dict):
                station_id = event['Data'].get('station_id',
                            event['Data'].get('NestID', -1))
                if station_id != -1:
                    current_sequence.append(station_id)

                    # Start new sequence after task update
                    if event['Type'] == EventType.TASK_UPDATE and current_sequence:
                        sequences.append(current_sequence)
                        current_sequence = []

        if current_sequence:
            sequences.append(current_sequence)

        return sequences

    def _find_preferred_path(self, sequences: List[List[int]]) -> List[int]:
        """Find the most common station visit pattern."""
        if not sequences:
            return []

        # Convert sequences to strings for comparison
        sequence_strings = ['->'.join(map(str, seq)) for seq in sequences]

        # Find most common
        from collections import Counter
        sequence_counts = Counter(sequence_strings)

        if sequence_counts:
            most_common = sequence_counts.most_common(1)[0][0]
            return list(map(int, most_common.split('->')))

        return []

    def _calculate_path_consistency(self, sequences: List[List[int]],
                                   preferred_path: List[int]) -> float:
        """Calculate how consistently the preferred path is followed."""
        if not sequences or not preferred_path:
            return 0

        matches = 0
        for sequence in sequences:
            if sequence == preferred_path:
                matches += 1

        return matches / len(sequences)

    def _classify_spatial_strategy(self, sequences: List[List[int]]) -> str:
        """Classify the spatial movement strategy."""
        if not sequences:
            return 'unknown'

        # Check for linear progression (1->2->3->4->5->6)
        linear_count = sum(1 for seq in sequences if seq == list(range(len(seq))))

        # Check for circular pattern
        circular_patterns = 0
        for seq in sequences:
            if len(seq) > 2:
                # Check if sequence forms a cycle
                if seq[0] == seq[-1]:
                    circular_patterns += 1

        # Determine strategy
        total = len(sequences)
        if linear_count / total > 0.5:
            return 'linear'
        elif circular_patterns / total > 0.3:
            return 'circular'
        elif self._calculate_path_consistency(sequences, self._find_preferred_path(sequences)) > 0.6:
            return 'optimized'
        else:
            return 'random'

    def _calculate_working_area(self) -> float:
        """Calculate the working area using convex hull of movement positions."""
        if not all(col in self.continuous.columns for col in ['Controller_X', 'Controller_Y', 'Controller_Z']):
            return 0

        positions = self.continuous[['Controller_X', 'Controller_Y', 'Controller_Z']].dropna().values

        if len(positions) < 4:
            return 0

        # Project to 2D (x-z plane)
        positions_2d = positions[:, [0, 2]]

        # Calculate convex hull area
        from scipy.spatial import ConvexHull
        try:
            hull = ConvexHull(positions_2d)
            return hull.volume  # In 2D, volume is actually area
        except:
            return 0

    def _calculate_movement_symmetry(self) -> float:
        """Calculate symmetry of movement patterns."""
        if not all(col in self.continuous.columns for col in ['Controller_X', 'Controller_Z']):
            return 0

        positions = self.continuous[['Controller_X', 'Controller_Z']].dropna().values

        if len(positions) < 10:
            return 0

        # Calculate center of mass
        center = np.mean(positions, axis=0)

        # Divide into left and right halves
        left_positions = positions[positions[:, 0] < center[0]]
        right_positions = positions[positions[:, 0] >= center[0]]

        if len(left_positions) == 0 or len(right_positions) == 0:
            return 0

        # Calculate density in each half
        left_density = len(left_positions) / len(positions)
        right_density = len(right_positions) / len(positions)

        # Symmetry score (1 = perfect symmetry)
        symmetry = 1 - abs(left_density - right_density)

        return symmetry

    def _has_gaze_data(self) -> bool:
        """Check if gaze data is available."""
        return any(col in self.continuous.columns for col in ['Gaze_X', 'Gaze_Y', 'Gaze_Z'])

    def _calculate_total_gaze_time(self, station_id: int, position: Tuple[float, float, float]) -> float:
        """Calculate total time spent gazing at a station."""
        if not self._has_gaze_data():
            return 0

        gaze_time = 0
        gaze_radius = 0.2  # 20cm radius

        for _, row in self.continuous.iterrows():
            if 'Gaze_X' in row and not pd.isna(row['Gaze_X']):
                gaze_pos = (row.get('Gaze_X', 0), row.get('Gaze_Y', 0), row.get('Gaze_Z', 0))
                dist = distance.euclidean(gaze_pos, position)

                if dist < gaze_radius:
                    gaze_time += 1.0 / 60  # Assuming 60Hz

        return gaze_time