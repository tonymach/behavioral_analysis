"""
Multi-Modal Uncertainty Detection Module.
Detects uncertainty through controller path degradation, gaze patterns, and physical adjustments.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from scipy import signal, stats
from dataclasses import dataclass

import config


@dataclass
class UncertaintySignature:
    """Data class for uncertainty detection results."""
    timestamp: float
    confidence_level: float  # 0-1, lower = more uncertain
    path_efficiency: float
    gaze_entropy: float
    position_variance: float
    tremor_magnitude: float
    cascade_detected: bool
    cascade_stages: List[str]


class UncertaintyDetector:
    """Detect and quantify uncertainty from multi-modal behavioral data."""

    def __init__(self, events_df: pd.DataFrame, continuous_df: pd.DataFrame):
        """
        Initialize uncertainty detector.

        Args:
            events_df: Event data
            continuous_df: Continuous tracking data
        """
        self.events = events_df
        self.continuous = continuous_df

        # Calculate sampling rate
        if len(continuous_df) > 1:
            time_diffs = continuous_df['RelativeTime'].diff().dropna()
            self.sample_rate = 1.0 / time_diffs.median()
        else:
            self.sample_rate = 60.0  # Default

    def detect_uncertainty_windows(self, window_size: float = None) -> List[UncertaintySignature]:
        """
        Detect periods of high uncertainty using sliding window analysis.

        Args:
            window_size: Size of analysis window in seconds

        Returns:
            List of UncertaintySignature objects
        """
        if window_size is None:
            window_size = config.UNCERTAINTY_WINDOW

        uncertainties = []

        # Get menu check events as anchor points
        menu_checks = self.events[self.events['Type'] == 18]  # BUTTON_PRESS

        for _, check_event in menu_checks.iterrows():
            check_time = check_event['RelativeTime']

            # Analyze window before menu check
            window_start = check_time - window_size
            window_end = check_time

            signature = self.analyze_uncertainty_window(window_start, window_end)
            if signature:
                uncertainties.append(signature)

        return uncertainties

    def analyze_uncertainty_window(self, start_time: float, end_time: float) -> Optional[UncertaintySignature]:
        """
        Analyze a specific time window for uncertainty indicators.

        Args:
            start_time: Window start time
            end_time: Window end time

        Returns:
            UncertaintySignature or None if insufficient data
        """
        # Extract window data
        window_data = self.continuous[
            (self.continuous['RelativeTime'] >= start_time) &
            (self.continuous['RelativeTime'] <= end_time)
        ].copy()

        if len(window_data) < 10:  # Need minimum samples
            return None

        # Calculate multi-modal metrics
        path_eff = self._calculate_path_efficiency(window_data)
        gaze_ent = self._calculate_gaze_entropy(window_data)
        pos_var = self._calculate_position_variance(window_data)
        tremor = self._detect_tremor(window_data)

        # Detect cascade
        cascade_stages = self._detect_cascade_pattern(window_data)
        cascade_detected = len(cascade_stages) >= 2

        # Calculate overall confidence (inverse of uncertainty)
        confidence = self._calculate_confidence_score(
            path_eff, gaze_ent, pos_var, tremor
        )

        return UncertaintySignature(
            timestamp=end_time,
            confidence_level=confidence,
            path_efficiency=path_eff,
            gaze_entropy=gaze_ent,
            position_variance=pos_var,
            tremor_magnitude=tremor,
            cascade_detected=cascade_detected,
            cascade_stages=cascade_stages
        )

    def _calculate_path_efficiency(self, window_data: pd.DataFrame) -> float:
        """
        Calculate controller path efficiency (actual/optimal distance).

        Args:
            window_data: Windowed continuous data

        Returns:
            Efficiency score (0-1, 1 = perfectly efficient)
        """
        if not all(col in window_data.columns for col in ['Controller_X', 'Controller_Y', 'Controller_Z']):
            return 1.0  # Default to perfect if no data

        positions = window_data[['Controller_X', 'Controller_Y', 'Controller_Z']].values

        if len(positions) < 2:
            return 1.0

        # Calculate actual path length
        actual_distance = np.sum(np.sqrt(np.sum(np.diff(positions, axis=0)**2, axis=1)))

        # Calculate optimal (straight line) distance
        optimal_distance = np.sqrt(np.sum((positions[-1] - positions[0])**2))

        if actual_distance == 0:
            return 1.0

        efficiency = min(1.0, optimal_distance / actual_distance)
        return efficiency

    def _calculate_gaze_entropy(self, window_data: pd.DataFrame) -> float:
        """
        Calculate gaze pattern entropy (higher = more scattered/uncertain).

        Args:
            window_data: Windowed continuous data

        Returns:
            Entropy value (0+, higher = more uncertain)
        """
        if not all(col in window_data.columns for col in ['Gaze_X', 'Gaze_Y']):
            return 0.0  # Default to certain if no gaze data

        gaze_data = window_data[['Gaze_X', 'Gaze_Y']].dropna()

        if len(gaze_data) < 5:
            return 0.0

        # Calculate 2D histogram for gaze positions
        H, _, _ = np.histogram2d(
            gaze_data['Gaze_X'],
            gaze_data['Gaze_Y'],
            bins=10
        )

        # Normalize
        H = H / np.sum(H)

        # Calculate entropy
        H_flat = H.flatten()
        H_flat = H_flat[H_flat > 0]  # Remove zeros
        entropy = -np.sum(H_flat * np.log2(H_flat))

        return entropy

    def _calculate_position_variance(self, window_data: pd.DataFrame) -> float:
        """
        Calculate head position variance (physical uncertainty).

        Args:
            window_data: Windowed continuous data

        Returns:
            Variance magnitude
        """
        if not all(col in window_data.columns for col in ['HMD_X', 'HMD_Y', 'HMD_Z']):
            return 0.0

        positions = window_data[['HMD_X', 'HMD_Y', 'HMD_Z']].values

        if len(positions) < 2:
            return 0.0

        # Calculate variance in each dimension
        variances = np.var(positions, axis=0)

        # Return total variance magnitude
        return np.sqrt(np.sum(variances))

    def _detect_tremor(self, window_data: pd.DataFrame) -> float:
        """
        Detect tremor/jitter in controller movement.

        Args:
            window_data: Windowed continuous data

        Returns:
            Tremor magnitude (0+, higher = more tremor)
        """
        if not all(col in window_data.columns for col in ['Controller_X', 'Controller_Y', 'Controller_Z']):
            return 0.0

        positions = window_data[['Controller_X', 'Controller_Y', 'Controller_Z']].values

        if len(positions) < 10:
            return 0.0

        # Calculate velocity
        velocities = np.diff(positions, axis=0) * self.sample_rate

        # Calculate jerk (change in acceleration)
        accelerations = np.diff(velocities, axis=0)
        if len(accelerations) == 0:
            return 0.0

        jerks = np.diff(accelerations, axis=0)
        if len(jerks) == 0:
            return 0.0

        # Calculate jerk magnitude
        jerk_magnitude = np.sqrt(np.sum(jerks**2, axis=1))

        # Return mean jerk as tremor indicator
        return np.mean(jerk_magnitude)

    def _detect_cascade_pattern(self, window_data: pd.DataFrame) -> List[str]:
        """
        Detect the uncertainty cascade pattern.

        Args:
            window_data: Windowed continuous data

        Returns:
            List of detected cascade stages in order
        """
        cascade_stages = []

        # Split window into thirds
        n_samples = len(window_data)
        third_size = n_samples // 3

        if third_size < 3:
            return cascade_stages

        # Analyze each third
        for i, period_name in enumerate(['early', 'middle', 'late']):
            start_idx = i * third_size
            end_idx = start_idx + third_size
            period_data = window_data.iloc[start_idx:end_idx]

            # Check for path wobble (early stage)
            if period_name == 'early':
                path_eff = self._calculate_path_efficiency(period_data)
                if path_eff < 0.7:
                    cascade_stages.append('path_wobble')

            # Check for gaze wander (middle stage)
            elif period_name == 'middle':
                gaze_ent = self._calculate_gaze_entropy(period_data)
                if gaze_ent > 2.0:
                    cascade_stages.append('gaze_wander')

            # Check for position shift (late stage)
            elif period_name == 'late':
                pos_var = self._calculate_position_variance(period_data)
                if pos_var > 0.05:
                    cascade_stages.append('position_shift')

        return cascade_stages

    def _calculate_confidence_score(self, path_eff: float, gaze_ent: float,
                                   pos_var: float, tremor: float) -> float:
        """
        Calculate overall confidence score from multiple indicators.

        Args:
            path_eff: Path efficiency (0-1, higher = better)
            gaze_ent: Gaze entropy (0+, higher = worse)
            pos_var: Position variance (0+, higher = worse)
            tremor: Tremor magnitude (0+, higher = worse)

        Returns:
            Confidence score (0-1, higher = more confident)
        """
        # Normalize metrics to 0-1 range
        norm_gaze = 1.0 - min(1.0, gaze_ent / 5.0)  # Cap at 5
        norm_pos = 1.0 - min(1.0, pos_var / 0.1)    # Cap at 0.1
        norm_tremor = 1.0 - min(1.0, tremor / 10.0) # Cap at 10

        # Weighted average
        weights = [0.3, 0.3, 0.2, 0.2]  # path, gaze, position, tremor
        confidence = (
            weights[0] * path_eff +
            weights[1] * norm_gaze +
            weights[2] * norm_pos +
            weights[3] * norm_tremor
        )

        return np.clip(confidence, 0, 1)

    def identify_uncertainty_triggers(self) -> Dict:
        """
        Identify what triggers uncertainty episodes.

        Returns:
            Dictionary with trigger analysis
        """
        uncertainties = self.detect_uncertainty_windows()

        if not uncertainties:
            return {}

        triggers = {
            'after_error': 0,
            'high_complexity': 0,
            'time_pressure': 0,
            'fatigue': 0
        }

        for uncertainty in uncertainties:
            # Check for recent errors
            recent_errors = self.events[
                (self.events['RelativeTime'] >= uncertainty.timestamp - 10) &
                (self.events['RelativeTime'] < uncertainty.timestamp) &
                (self.events['Type'] == 12)  # INCORRECT_PLACEMENT
            ]
            if len(recent_errors) > 0:
                triggers['after_error'] += 1

            # Check for task complexity (many recent object moves)
            recent_moves = self.events[
                (self.events['RelativeTime'] >= uncertainty.timestamp - 10) &
                (self.events['RelativeTime'] < uncertainty.timestamp) &
                (self.events['Type'] == 5)  # OBJECT_MOVE
            ]
            if len(recent_moves) > 100:  # High activity
                triggers['high_complexity'] += 1

            # Check for fatigue (late in session)
            session_duration = self.events['RelativeTime'].max()
            if uncertainty.timestamp > session_duration * 0.75:
                triggers['fatigue'] += 1

        return {
            'triggers': triggers,
            'most_common': max(triggers, key=triggers.get) if triggers else None,
            'total_episodes': len(uncertainties)
        }