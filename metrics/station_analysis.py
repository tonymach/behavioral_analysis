"""
Station-Specific Performance Analysis Module.
Analyzes performance by spatial location, visual attention patterns, and error distributions.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from scipy.spatial import distance
from scipy.stats import zscore
import json

from config.constants import NUM_STATIONS, SEQUENCE_LENGTH
from config.event_types import EventType


@dataclass
class StationMetrics:
    """Metrics for individual station performance."""
    station_id: int
    position: Tuple[float, float, float]
    success_rate: float
    avg_completion_time: float
    avg_gaze_duration: float
    approach_efficiency: float
    error_types: Dict[str, int]
    visit_count: int
    first_visit_success: bool
    revisit_frequency: float


@dataclass
class SpatialPattern:
    """Spatial movement pattern analysis."""
    preferred_path: List[int]
    path_consistency: float
    spatial_strategy: str  # 'linear', 'circular', 'random', 'optimized'
    working_area: float  # Convex hull area
    movement_symmetry: float


class StationAnalyzer:
    """Analyze station-specific performance and spatial patterns."""

    def __init__(self, events_df: pd.DataFrame, continuous_df: pd.DataFrame):
        """
        Initialize station analyzer.

        Args:
            events_df: Event data
            continuous_df: Continuous tracking data
        """
        self.events = events_df
        self.continuous = continuous_df
        self._station_positions = None
        self._station_metrics = None
        self._spatial_patterns = None

    def analyze_all_stations(self) -> Dict[int, StationMetrics]:
        """
        Analyze performance metrics for each station.

        Returns:
            Dictionary mapping station IDs to their metrics
        """
        if self._station_metrics is not None:
            return self._station_metrics

        station_metrics = {}

        # Extract station positions from data
        station_positions = self._extract_station_positions()

        for station_id, position in station_positions.items():
            metrics = self._analyze_single_station(station_id, position)
            if metrics:
                station_metrics[station_id] = metrics

        self._station_metrics = station_metrics
        return station_metrics

    def _analyze_single_station(self, station_id: int,
                               position: Tuple[float, float, float]) -> Optional[StationMetrics]:
        """
        Analyze metrics for a single station.

        Args:
            station_id: Station identifier
            position: Station 3D position

        Returns:
            StationMetrics object or None
        """
        # Get all events related to this station
        station_events = self._get_station_events(station_id)

        if len(station_events) == 0:
            return None

        # Calculate success rate
        correct = len(station_events[station_events['Type'] == EventType.CORRECT_PLACEMENT])
        incorrect = len(station_events[station_events['Type'] == EventType.INCORRECT_PLACEMENT])
        total_attempts = correct + incorrect

        success_rate = correct / total_attempts if total_attempts > 0 else 0

        # Calculate completion times
        completion_times = self._calculate_completion_times(station_id)
        avg_completion_time = np.mean(completion_times) if completion_times else 0

        # Calculate gaze metrics
        gaze_metrics = self._calculate_gaze_metrics(station_id, position)

        # Calculate approach efficiency
        approach_efficiency = self._calculate_approach_efficiency(station_id, position)

        # Analyze error types
        error_types = self._analyze_error_types(station_events)

        # Calculate visit patterns
        visit_count = len(station_events)
        first_visit_success = self._check_first_visit_success(station_id)
        revisit_frequency = self._calculate_revisit_frequency(station_id)

        return StationMetrics(
            station_id=station_id,
            position=position,
            success_rate=success_rate,
            avg_completion_time=avg_completion_time,
            avg_gaze_duration=gaze_metrics.get('avg_duration', 0),
            approach_efficiency=approach_efficiency,
            error_types=error_types,
            visit_count=visit_count,
            first_visit_success=first_visit_success,
            revisit_frequency=revisit_frequency
        )

    def identify_spatial_patterns(self) -> SpatialPattern:
        """
        Identify spatial movement patterns across stations.

        Returns:
            SpatialPattern object with analysis
        """
        if self._spatial_patterns is not None:
            return self._spatial_patterns

        # Extract movement sequences between stations
        station_sequences = self._extract_station_sequences()

        if not station_sequences:
            return SpatialPattern(
                preferred_path=[],
                path_consistency=0,
                spatial_strategy='unknown',
                working_area=0,
                movement_symmetry=0
            )

        # Find most common path
        preferred_path = self._find_preferred_path(station_sequences)

        # Calculate path consistency
        path_consistency = self._calculate_path_consistency(station_sequences, preferred_path)

        # Identify spatial strategy
        spatial_strategy = self._classify_spatial_strategy(station_sequences)

        # Calculate working area (convex hull)
        working_area = self._calculate_working_area()

        # Calculate movement symmetry
        movement_symmetry = self._calculate_movement_symmetry()

        pattern = SpatialPattern(
            preferred_path=preferred_path,
            path_consistency=path_consistency,
            spatial_strategy=spatial_strategy,
            working_area=working_area,
            movement_symmetry=movement_symmetry
        )

        self._spatial_patterns = pattern
        return pattern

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
            for i in range(NUM_STATIONS):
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