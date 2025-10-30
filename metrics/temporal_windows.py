"""
Temporal Window Analysis Module

Extracts and analyzes critical time periods around key behavioral events.
Focuses on pre-event anticipation, post-event recovery, and transition periods.
"""

from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional, Any
import numpy as np
import pandas as pd
from enum import Enum
from scipy import signal, stats

import config

# Event type enumeration
class EventType:
    """Event type enumeration"""
    BUTTON_PRESS = 18
    ERROR = 12
    OBJECT_RELEASE = 6
    TASK_COMPLETED = 10
    OBJECT_GRAB = 4


class WindowType(Enum):
    """Types of temporal windows to analyze"""
    PRE_MENU_CHECK = "pre_menu_check"
    POST_ERROR = "post_error"
    INTER_STATION = "inter_station_transition"
    PRE_ERROR = "pre_error"
    POST_SUCCESS = "post_success"
    LEARNING_EPOCH = "learning_epoch"
    FATIGUE_ONSET = "fatigue_onset"


@dataclass
class TemporalWindow:
    """Single temporal window with metrics"""
    window_type: WindowType
    start_time: float
    end_time: float
    trigger_event: str

    # Behavioral metrics within window
    path_efficiency: float
    velocity_profile: np.ndarray
    acceleration_profile: np.ndarray
    gaze_entropy: float
    position_variance: float

    # State transitions
    behavioral_state_changes: int
    confidence_trajectory: np.ndarray

    # Cognitive indicators
    decision_latency: Optional[float] = None
    error_probability: Optional[float] = None
    attention_shifts: int = 0

    @property
    def duration(self) -> float:
        return self.end_time - self.start_time

    @property
    def is_high_cognitive_load(self) -> bool:
        """Detect high cognitive load periods"""
        return (self.gaze_entropy > 2.5 or
                self.position_variance > 0.8 or
                self.behavioral_state_changes > 3)


@dataclass
class TransitionDynamics:
    """Dynamics during state transitions"""
    from_state: str
    to_state: str
    transition_duration: float
    smoothness: float  # 0-1, higher is smoother
    hesitations: int
    path_reversals: int
    gaze_anticipation: float  # How early gaze moves to target

    @property
    def is_smooth_transition(self) -> bool:
        return self.smoothness > 0.7 and self.hesitations == 0


class TemporalWindowAnalyzer:
    """Analyzes behavior within critical temporal windows"""

    def __init__(self, events: pd.DataFrame, continuous: pd.DataFrame):
        self.events = events
        self.continuous = continuous
        self.windows: List[TemporalWindow] = []

    def extract_all_windows(self) -> List[TemporalWindow]:
        """Extract all types of temporal windows"""
        windows = []

        # Pre-menu check windows (T-2s to T)
        windows.extend(self._extract_pre_menu_windows())

        # Post-error recovery (T to T+3s)
        windows.extend(self._extract_post_error_windows())

        # Inter-station transitions
        windows.extend(self._extract_transition_windows())

        # Pre-error anticipation
        windows.extend(self._extract_pre_error_windows())

        # Learning epochs
        windows.extend(self._extract_learning_epochs())

        self.windows = windows
        return windows

    def _extract_pre_menu_windows(self) -> List[TemporalWindow]:
        """Extract windows before menu button presses"""
        windows = []
        menu_presses = self.events[self.events['EventType'] == EventType.BUTTON_PRESS]

        for _, press in menu_presses.iterrows():
            start_time = press['Timestamp'] - 2.0  # 2 seconds before
            end_time = press['Timestamp']

            window_data = self.continuous[
                (self.continuous['Timestamp'] >= start_time) &
                (self.continuous['Timestamp'] <= end_time)
            ]

            if len(window_data) > 10:
                window = self._analyze_window(
                    window_data,
                    WindowType.PRE_MENU_CHECK,
                    start_time,
                    end_time,
                    f"menu_check_{press['Timestamp']}"
                )

                # Add pre-menu specific analysis
                window.decision_latency = self._calculate_decision_latency(window_data)
                windows.append(window)

        return windows

    def _extract_post_error_windows(self) -> List[TemporalWindow]:
        """Extract recovery windows after errors"""
        windows = []
        error_events = self.events[self.events['EventType'] == EventType.ERROR]

        for _, error in error_events.iterrows():
            start_time = error['Timestamp']
            end_time = error['Timestamp'] + 3.0  # 3 seconds after

            window_data = self.continuous[
                (self.continuous['Timestamp'] >= start_time) &
                (self.continuous['Timestamp'] <= end_time)
            ]

            if len(window_data) > 10:
                window = self._analyze_window(
                    window_data,
                    WindowType.POST_ERROR,
                    start_time,
                    end_time,
                    f"error_{error['Timestamp']}"
                )

                # Track recovery trajectory
                window.confidence_trajectory = self._extract_confidence_trajectory(window_data)
                windows.append(window)

        return windows

    def _extract_transition_windows(self) -> List[TemporalWindow]:
        """Extract inter-station transition periods"""
        windows = []

        # Find station completion events
        station_events = self.events[
            self.events['EventType'].isin([EventType.OBJECT_RELEASE, EventType.TASK_COMPLETED])
        ].sort_values('Timestamp')

        for i in range(len(station_events) - 1):
            end_station = station_events.iloc[i]
            start_next = station_events.iloc[i + 1]

            # Only analyze if reasonable transition time
            if 0.5 < (start_next['Timestamp'] - end_station['Timestamp']) < 10.0:
                window_data = self.continuous[
                    (self.continuous['Timestamp'] >= end_station['Timestamp']) &
                    (self.continuous['Timestamp'] <= start_next['Timestamp'])
                ]

                if len(window_data) > 10:
                    window = self._analyze_window(
                        window_data,
                        WindowType.INTER_STATION,
                        end_station['Timestamp'],
                        start_next['Timestamp'],
                        f"transition_{i}"
                    )
                    windows.append(window)

        return windows

    def _extract_pre_error_windows(self) -> List[TemporalWindow]:
        """Extract anticipatory windows before errors"""
        windows = []
        error_events = self.events[self.events['EventType'] == EventType.ERROR]

        for _, error in error_events.iterrows():
            start_time = error['Timestamp'] - 1.5  # 1.5 seconds before error
            end_time = error['Timestamp']

            window_data = self.continuous[
                (self.continuous['Timestamp'] >= start_time) &
                (self.continuous['Timestamp'] <= end_time)
            ]

            if len(window_data) > 10:
                window = self._analyze_window(
                    window_data,
                    WindowType.PRE_ERROR,
                    start_time,
                    end_time,
                    f"pre_error_{error['Timestamp']}"
                )

                # Calculate error probability buildup
                window.error_probability = self._calculate_error_probability(window_data)
                windows.append(window)

        return windows

    def _extract_learning_epochs(self) -> List[TemporalWindow]:
        """Extract learning-relevant time periods"""
        windows = []

        # Define learning epochs (first vs last third of session)
        session_duration = self.continuous['Timestamp'].max() - self.continuous['Timestamp'].min()
        epoch_duration = session_duration / 3

        # Early learning epoch
        early_start = self.continuous['Timestamp'].min()
        early_end = early_start + epoch_duration
        early_data = self.continuous[
            (self.continuous['Timestamp'] >= early_start) &
            (self.continuous['Timestamp'] <= early_end)
        ]

        if len(early_data) > 100:
            window = self._analyze_window(
                early_data,
                WindowType.LEARNING_EPOCH,
                early_start,
                early_end,
                "early_learning"
            )
            windows.append(window)

        # Late learning epoch (mastery phase)
        late_start = self.continuous['Timestamp'].max() - epoch_duration
        late_end = self.continuous['Timestamp'].max()
        late_data = self.continuous[
            (self.continuous['Timestamp'] >= late_start) &
            (self.continuous['Timestamp'] <= late_end)
        ]

        if len(late_data) > 100:
            window = self._analyze_window(
                late_data,
                WindowType.LEARNING_EPOCH,
                late_start,
                late_end,
                "late_learning"
            )
            windows.append(window)

        return windows

    def _analyze_window(self, data: pd.DataFrame, window_type: WindowType,
                        start_time: float, end_time: float,
                        trigger_event: str) -> TemporalWindow:
        """Analyze behavior within a temporal window"""

        # Calculate path efficiency
        if 'ControllerPosX' in data.columns:
            positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values
            path_efficiency = self._calculate_path_efficiency(positions)
            velocity = self._calculate_velocity_profile(positions, data['Timestamp'].values)
            acceleration = np.gradient(velocity)
        else:
            path_efficiency = 0.0
            velocity = np.array([])
            acceleration = np.array([])

        # Calculate gaze entropy
        gaze_entropy = self._calculate_gaze_entropy(data)

        # Position variance
        if 'HeadPosX' in data.columns:
            head_positions = data[['HeadPosX', 'HeadPosY', 'HeadPosZ']].values
            position_variance = np.var(head_positions)
        else:
            position_variance = 0.0

        # Count state changes
        state_changes = self._count_state_changes(data)

        # Confidence trajectory (simplified)
        confidence = self._extract_confidence_trajectory(data)

        # Count attention shifts
        attention_shifts = self._count_attention_shifts(data)

        return TemporalWindow(
            window_type=window_type,
            start_time=start_time,
            end_time=end_time,
            trigger_event=trigger_event,
            path_efficiency=path_efficiency,
            velocity_profile=velocity,
            acceleration_profile=acceleration,
            gaze_entropy=gaze_entropy,
            position_variance=position_variance,
            behavioral_state_changes=state_changes,
            confidence_trajectory=confidence,
            attention_shifts=attention_shifts
        )

    def _calculate_path_efficiency(self, positions: np.ndarray) -> float:
        """Calculate path efficiency (actual/optimal)"""
        if len(positions) < 2:
            return 1.0

        # Calculate actual path length
        actual_distance = np.sum(np.linalg.norm(np.diff(positions, axis=0), axis=1))

        # Optimal is straight line
        optimal_distance = np.linalg.norm(positions[-1] - positions[0])

        if optimal_distance > 0:
            return min(1.0, optimal_distance / actual_distance)
        return 1.0

    def _calculate_velocity_profile(self, positions: np.ndarray,
                                   timestamps: np.ndarray) -> np.ndarray:
        """Calculate velocity profile over time"""
        if len(positions) < 2:
            return np.array([0.0])

        # Calculate instantaneous velocities
        position_diffs = np.diff(positions, axis=0)
        time_diffs = np.diff(timestamps)

        # Avoid division by zero
        time_diffs[time_diffs == 0] = 0.001

        velocities = np.linalg.norm(position_diffs, axis=1) / time_diffs
        return velocities

    def _calculate_gaze_entropy(self, data: pd.DataFrame) -> float:
        """Calculate gaze entropy as uncertainty measure"""
        if 'GazeDirX' not in data.columns:
            return 0.0

        # Discretize gaze into regions
        gaze_dirs = data[['GazeDirX', 'GazeDirY']].values

        # Create 10x10 grid
        x_bins = np.linspace(-1, 1, 11)
        y_bins = np.linspace(-1, 1, 11)

        # Count fixations in each region
        hist, _, _ = np.histogram2d(gaze_dirs[:, 0], gaze_dirs[:, 1],
                                   bins=[x_bins, y_bins])

        # Calculate entropy
        probs = hist.flatten() / hist.sum()
        probs = probs[probs > 0]  # Remove zeros

        if len(probs) > 0:
            return -np.sum(probs * np.log2(probs))
        return 0.0

    def _count_state_changes(self, data: pd.DataFrame) -> int:
        """Count behavioral state transitions"""
        # Simplified: look for velocity changes as proxy
        if 'ControllerPosX' in data.columns:
            positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values
            velocities = np.linalg.norm(np.diff(positions, axis=0), axis=1)

            # Threshold for movement vs stillness
            moving = velocities > 0.01
            state_changes = np.sum(np.diff(moving.astype(int)) != 0)
            return state_changes
        return 0

    def _extract_confidence_trajectory(self, data: pd.DataFrame) -> np.ndarray:
        """Extract confidence trajectory from behavioral indicators"""
        # Simplified confidence based on movement smoothness
        if 'ControllerPosX' in data.columns:
            positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values

            if len(positions) > 3:
                # Calculate jerk (smoothness indicator)
                velocity = np.diff(positions, axis=0)
                acceleration = np.diff(velocity, axis=0)
                jerk = np.diff(acceleration, axis=0)

                # Lower jerk = higher confidence
                jerk_magnitude = np.linalg.norm(jerk, axis=1)

                # Smooth and normalize
                from scipy.ndimage import gaussian_filter1d
                smoothed_jerk = gaussian_filter1d(jerk_magnitude, sigma=2)

                # Invert and normalize to 0-1 (high confidence = 1)
                confidence = 1.0 - (smoothed_jerk / (smoothed_jerk.max() + 0.001))
                return confidence

        return np.array([0.5])  # Default neutral confidence

    def _count_attention_shifts(self, data: pd.DataFrame) -> int:
        """Count major attention shifts from gaze data"""
        if 'GazeDirX' not in data.columns:
            return 0

        gaze_dirs = data[['GazeDirX', 'GazeDirY']].values

        # Calculate angular changes
        if len(gaze_dirs) > 1:
            # Convert to angles
            angles = np.arctan2(gaze_dirs[:, 1], gaze_dirs[:, 0])
            angle_changes = np.abs(np.diff(angles))

            # Count significant shifts (> 30 degrees)
            significant_shifts = angle_changes > np.radians(30)
            return np.sum(significant_shifts)

        return 0

    def _calculate_decision_latency(self, data: pd.DataFrame) -> float:
        """Calculate decision-making latency"""
        # Time from movement start to committed direction
        if 'ControllerPosX' in data.columns:
            positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values
            velocities = np.linalg.norm(np.diff(positions, axis=0), axis=1)

            # Find first significant movement
            movement_start = np.argmax(velocities > 0.02)

            # Find when movement becomes consistent
            if movement_start < len(velocities) - 10:
                window = velocities[movement_start:movement_start+10]
                consistency = np.std(window)

                # Lower std = more consistent = decision made
                return 1.0 / (consistency + 0.1)  # Inverse as latency proxy

        return 0.0

    def _calculate_error_probability(self, data: pd.DataFrame) -> float:
        """Calculate probability of upcoming error from behavioral cues"""
        indicators = []

        # High gaze entropy indicates uncertainty
        gaze_entropy = self._calculate_gaze_entropy(data)
        indicators.append(min(1.0, gaze_entropy / 4.0))

        # High position variance indicates instability
        if 'HeadPosX' in data.columns:
            position_var = np.var(data[['HeadPosX', 'HeadPosY', 'HeadPosZ']].values)
            indicators.append(min(1.0, position_var * 2))

        # Erratic controller movement
        if 'ControllerPosX' in data.columns:
            positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values
            if len(positions) > 2:
                jerk = np.diff(positions, n=3, axis=0)
                jerk_magnitude = np.mean(np.linalg.norm(jerk, axis=1))
                indicators.append(min(1.0, jerk_magnitude * 10))

        # Average all indicators
        if indicators:
            return np.mean(indicators)
        return 0.0

    def analyze_transitions(self) -> List[TransitionDynamics]:
        """Analyze dynamics of state transitions"""
        transitions = []

        # Find object manipulation transitions
        grab_events = self.events[self.events['EventType'] == EventType.OBJECT_GRAB]
        release_events = self.events[self.events['EventType'] == EventType.OBJECT_RELEASE]

        for _, grab in grab_events.iterrows():
            # Find corresponding release
            releases_after = release_events[release_events['Timestamp'] > grab['Timestamp']]

            if len(releases_after) > 0:
                release = releases_after.iloc[0]

                # Analyze transition period
                transition_data = self.continuous[
                    (self.continuous['Timestamp'] >= grab['Timestamp']) &
                    (self.continuous['Timestamp'] <= release['Timestamp'])
                ]

                if len(transition_data) > 10:
                    dynamics = self._analyze_transition_dynamics(
                        transition_data,
                        "reaching",
                        "manipulating",
                        grab['Timestamp'],
                        release['Timestamp']
                    )
                    transitions.append(dynamics)

        return transitions

    def _analyze_transition_dynamics(self, data: pd.DataFrame,
                                    from_state: str, to_state: str,
                                    start_time: float, end_time: float) -> TransitionDynamics:
        """Analyze dynamics during a state transition"""

        duration = end_time - start_time

        # Calculate smoothness from velocity profile
        if 'ControllerPosX' in data.columns:
            positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values
            velocities = np.linalg.norm(np.diff(positions, axis=0), axis=1)

            # Smoothness as inverse of velocity variance
            smoothness = 1.0 / (1.0 + np.var(velocities))

            # Count hesitations (velocity drops)
            hesitations = np.sum(np.diff(velocities < 0.01))

            # Count path reversals
            position_diffs = np.diff(positions, axis=0)
            direction_changes = np.sum(
                np.sum(position_diffs[:-1] * position_diffs[1:], axis=1) < 0
            )

            # Gaze anticipation (simplified)
            gaze_anticipation = 0.1  # Placeholder
        else:
            smoothness = 0.5
            hesitations = 0
            direction_changes = 0
            gaze_anticipation = 0.0

        return TransitionDynamics(
            from_state=from_state,
            to_state=to_state,
            transition_duration=duration,
            smoothness=smoothness,
            hesitations=hesitations,
            path_reversals=direction_changes,
            gaze_anticipation=gaze_anticipation
        )

    def get_summary_statistics(self) -> Dict[str, Any]:
        """Get summary statistics for all temporal windows"""
        if not self.windows:
            self.extract_all_windows()

        summary = {
            'total_windows': len(self.windows),
            'window_types': {},
            'high_cognitive_load_periods': 0,
            'average_metrics': {}
        }

        # Group by window type
        for window in self.windows:
            window_type = window.window_type.value
            if window_type not in summary['window_types']:
                summary['window_types'][window_type] = []
            summary['window_types'][window_type].append(window)

            if window.is_high_cognitive_load:
                summary['high_cognitive_load_periods'] += 1

        # Calculate averages
        if self.windows:
            summary['average_metrics'] = {
                'path_efficiency': np.mean([w.path_efficiency for w in self.windows]),
                'gaze_entropy': np.mean([w.gaze_entropy for w in self.windows]),
                'position_variance': np.mean([w.position_variance for w in self.windows]),
                'attention_shifts': np.mean([w.attention_shifts for w in self.windows]),
                'state_changes': np.mean([w.behavioral_state_changes for w in self.windows])
            }

        # Window-type specific summaries
        for window_type, windows in summary['window_types'].items():
            type_summary = {
                'count': len(windows),
                'avg_duration': np.mean([w.duration for w in windows]),
                'avg_efficiency': np.mean([w.path_efficiency for w in windows]),
                'high_load_fraction': sum(w.is_high_cognitive_load for w in windows) / len(windows)
            }
            summary['window_types'][window_type] = type_summary

        return summary