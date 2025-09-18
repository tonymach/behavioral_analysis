"""
Path Efficiency Calculation Module.
Analyzes movement optimization and trajectory efficiency.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from scipy.spatial.distance import cdist
from scipy.interpolate import interp1d

from config.constants import MIN_MOVEMENT_VELOCITY


class PathEfficiencyCalculator:
    """Calculate path efficiency metrics for movement optimization analysis."""

    def __init__(self, continuous_df: pd.DataFrame):
        """
        Initialize path efficiency calculator.

        Args:
            continuous_df: Continuous tracking data
        """
        self.continuous = continuous_df
        self._trajectories = None

    def calculate_global_efficiency(self) -> Dict:
        """
        Calculate overall path efficiency metrics for the session.

        Returns:
            Dictionary with global efficiency metrics
        """
        metrics = {}

        # Controller path efficiency
        if self._has_controller_data():
            controller_metrics = self._calculate_controller_efficiency()
            metrics['controller'] = controller_metrics

        # Head movement efficiency
        if self._has_head_data():
            head_metrics = self._calculate_head_efficiency()
            metrics['head'] = head_metrics

        # Combined efficiency score
        if 'controller' in metrics and 'head' in metrics:
            metrics['combined_efficiency'] = (
                0.7 * metrics['controller'].get('efficiency', 0) +
                0.3 * metrics['head'].get('efficiency', 0)
            )

        return metrics

    def calculate_segment_efficiency(self, start_time: float, end_time: float) -> Dict:
        """
        Calculate path efficiency for a specific time segment.

        Args:
            start_time: Segment start time
            end_time: Segment end time

        Returns:
            Dictionary with segment efficiency metrics
        """
        segment = self.continuous[
            (self.continuous['RelativeTime'] >= start_time) &
            (self.continuous['RelativeTime'] <= end_time)
        ]

        if len(segment) < 2:
            return {}

        return {
            'duration': end_time - start_time,
            'controller_efficiency': self._calculate_efficiency_for_data(
                segment, ['Controller_X', 'Controller_Y', 'Controller_Z']
            ),
            'head_efficiency': self._calculate_efficiency_for_data(
                segment, ['HMD_X', 'HMD_Y', 'HMD_Z']
            ),
            'samples': len(segment)
        }

    def identify_movement_strategies(self) -> Dict:
        """
        Identify different movement strategies used.

        Returns:
            Dictionary with strategy analysis
        """
        strategies = {
            'direct_reaching': 0,
            'curved_paths': 0,
            'exploratory': 0,
            'hesitant': 0
        }

        trajectories = self.extract_movement_trajectories()

        for traj in trajectories:
            efficiency = traj.get('efficiency', 0)
            velocity_profile = traj.get('velocity_profile', [])

            if efficiency > 0.8:
                strategies['direct_reaching'] += 1
            elif efficiency > 0.5:
                strategies['curved_paths'] += 1
            else:
                strategies['exploratory'] += 1

            # Check for hesitation (velocity drops)
            if len(velocity_profile) > 0:
                velocity_drops = self._count_velocity_drops(velocity_profile)
                if velocity_drops > 2:
                    strategies['hesitant'] += 1

        total = sum(strategies.values())
        if total > 0:
            strategy_percentages = {
                k: v / total for k, v in strategies.items()
            }
        else:
            strategy_percentages = strategies

        return {
            'strategies': strategies,
            'percentages': strategy_percentages,
            'dominant_strategy': max(strategies, key=strategies.get) if strategies else None
        }

    def extract_movement_trajectories(self) -> List[Dict]:
        """
        Extract individual movement trajectories between targets.

        Returns:
            List of trajectory dictionaries
        """
        if self._trajectories is not None:
            return self._trajectories

        trajectories = []

        if not self._has_controller_data():
            return trajectories

        # Detect movement segments based on velocity
        velocities = self._calculate_velocities(
            self.continuous[['Controller_X', 'Controller_Y', 'Controller_Z']].values
        )

        # Find movement onset and offset
        moving = velocities > MIN_MOVEMENT_VELOCITY
        movement_changes = np.diff(np.concatenate([[False], moving, [False]]).astype(int))

        starts = np.where(movement_changes == 1)[0]
        ends = np.where(movement_changes == -1)[0]

        # Extract each trajectory
        for start_idx, end_idx in zip(starts, ends):
            if end_idx - start_idx < 5:  # Skip very short movements
                continue

            trajectory_data = self.continuous.iloc[start_idx:end_idx]

            traj = {
                'start_time': trajectory_data.iloc[0]['RelativeTime'],
                'end_time': trajectory_data.iloc[-1]['RelativeTime'],
                'duration': trajectory_data.iloc[-1]['RelativeTime'] - trajectory_data.iloc[0]['RelativeTime'],
                'efficiency': self._calculate_efficiency_for_data(
                    trajectory_data,
                    ['Controller_X', 'Controller_Y', 'Controller_Z']
                ),
                'distance': self._calculate_path_length(
                    trajectory_data[['Controller_X', 'Controller_Y', 'Controller_Z']].values
                ),
                'velocity_profile': velocities[start_idx:end_idx].tolist(),
                'samples': len(trajectory_data)
            }

            # Classify trajectory type
            traj['type'] = self._classify_trajectory(traj)

            trajectories.append(traj)

        self._trajectories = trajectories
        return trajectories

    def calculate_learning_curve(self) -> Dict:
        """
        Calculate how path efficiency improves over time.

        Returns:
            Dictionary with learning curve metrics
        """
        trajectories = self.extract_movement_trajectories()

        if len(trajectories) < 5:
            return {}

        # Group trajectories into time bins
        session_duration = self.continuous['RelativeTime'].max()
        n_bins = min(10, len(trajectories) // 5)

        if n_bins < 2:
            return {}

        bin_edges = np.linspace(0, session_duration, n_bins + 1)
        bin_efficiencies = []

        for i in range(n_bins):
            bin_trajectories = [
                t for t in trajectories
                if bin_edges[i] <= t['start_time'] < bin_edges[i + 1]
            ]

            if bin_trajectories:
                avg_efficiency = np.mean([t['efficiency'] for t in bin_trajectories])
                bin_efficiencies.append(avg_efficiency)

        if len(bin_efficiencies) < 2:
            return {}

        # Calculate improvement
        improvement = bin_efficiencies[-1] - bin_efficiencies[0]

        # Fit linear trend
        x = np.arange(len(bin_efficiencies))
        z = np.polyfit(x, bin_efficiencies, 1)
        learning_rate = z[0]

        return {
            'initial_efficiency': bin_efficiencies[0],
            'final_efficiency': bin_efficiencies[-1],
            'improvement': improvement,
            'learning_rate': learning_rate,
            'efficiency_by_bin': bin_efficiencies,
            'consistent_improvement': all(
                bin_efficiencies[i] <= bin_efficiencies[i + 1]
                for i in range(len(bin_efficiencies) - 1)
            )
        }

    def _has_controller_data(self) -> bool:
        """Check if controller data is available."""
        return all(col in self.continuous.columns
                  for col in ['Controller_X', 'Controller_Y', 'Controller_Z'])

    def _has_head_data(self) -> bool:
        """Check if head tracking data is available."""
        return all(col in self.continuous.columns
                  for col in ['HMD_X', 'HMD_Y', 'HMD_Z'])

    def _calculate_controller_efficiency(self) -> Dict:
        """Calculate controller-specific efficiency metrics."""
        if not self._has_controller_data():
            return {}

        positions = self.continuous[['Controller_X', 'Controller_Y', 'Controller_Z']].values

        total_distance = self._calculate_path_length(positions)
        straight_distance = np.sqrt(np.sum((positions[-1] - positions[0])**2))

        efficiency = straight_distance / total_distance if total_distance > 0 else 0

        return {
            'total_distance': total_distance,
            'straight_distance': straight_distance,
            'efficiency': efficiency,
            'redundancy': total_distance - straight_distance
        }

    def _calculate_head_efficiency(self) -> Dict:
        """Calculate head movement efficiency metrics."""
        if not self._has_head_data():
            return {}

        positions = self.continuous[['HMD_X', 'HMD_Y', 'HMD_Z']].values

        total_distance = self._calculate_path_length(positions)
        movement_range = self._calculate_movement_range(positions)

        return {
            'total_distance': total_distance,
            'movement_range': movement_range,
            'efficiency': 1.0 - min(1.0, total_distance / 10.0)  # Normalized
        }

    def _calculate_efficiency_for_data(self, data: pd.DataFrame, columns: List[str]) -> float:
        """Calculate path efficiency for specific data columns."""
        if not all(col in data.columns for col in columns):
            return 0.0

        positions = data[columns].values

        if len(positions) < 2:
            return 0.0

        actual_distance = self._calculate_path_length(positions)
        optimal_distance = np.sqrt(np.sum((positions[-1] - positions[0])**2))

        if actual_distance == 0:
            return 1.0

        return min(1.0, optimal_distance / actual_distance)

    def _calculate_path_length(self, positions: np.ndarray) -> float:
        """Calculate total path length."""
        if len(positions) < 2:
            return 0.0

        distances = np.sqrt(np.sum(np.diff(positions, axis=0)**2, axis=1))
        return np.sum(distances)

    def _calculate_movement_range(self, positions: np.ndarray) -> Dict:
        """Calculate movement range in each dimension."""
        return {
            'x_range': np.ptp(positions[:, 0]),
            'y_range': np.ptp(positions[:, 1]),
            'z_range': np.ptp(positions[:, 2]),
            'total_range': np.sqrt(np.sum(np.ptp(positions, axis=0)**2))
        }

    def _calculate_velocities(self, positions: np.ndarray) -> np.ndarray:
        """Calculate velocity magnitudes from positions."""
        if len(positions) < 2:
            return np.array([])

        # Estimate sample rate
        if len(self.continuous) > 1:
            time_diffs = self.continuous['RelativeTime'].diff().dropna()
            sample_rate = 1.0 / time_diffs.median()
        else:
            sample_rate = 60.0

        velocities = np.sqrt(np.sum(np.diff(positions, axis=0)**2, axis=1)) * sample_rate
        return np.concatenate([[0], velocities])  # Pad to match length

    def _count_velocity_drops(self, velocities: List[float], threshold: float = 0.5) -> int:
        """Count significant velocity drops indicating hesitation."""
        if len(velocities) < 3:
            return 0

        drops = 0
        for i in range(1, len(velocities) - 1):
            if velocities[i] < threshold * max(velocities[i-1], velocities[i+1]):
                drops += 1

        return drops

    def _classify_trajectory(self, trajectory: Dict) -> str:
        """Classify trajectory type based on characteristics."""
        efficiency = trajectory.get('efficiency', 0)
        duration = trajectory.get('duration', 0)
        distance = trajectory.get('distance', 0)

        if efficiency > 0.8 and duration < 2.0:
            return 'direct_reach'
        elif efficiency > 0.6:
            return 'curved_path'
        elif distance > 1.0:
            return 'exploratory'
        else:
            return 'adjustment'