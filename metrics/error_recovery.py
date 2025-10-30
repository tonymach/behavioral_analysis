"""
Error Recovery Analysis Module

Analyzes how participants detect, respond to, and recover from errors.
Tracks adaptation strategies, emotional regulation, and learning from mistakes.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any
import numpy as np
import pandas as pd
from enum import Enum
from scipy import stats, signal

import config

# Event type enumeration
class EventType:
    """Event type enumeration"""
    ERROR = 12
    TASK_COMPLETED = 10
    OBJECT_GRAB = 4
    BUTTON_PRESS = 18
    OBJECT_MOVE_START = 4
    OBJECT_RELEASE = 6


class RecoveryStrategy(Enum):
    """Types of error recovery strategies"""
    IMMEDIATE_RETRY = "immediate_retry"  # Try same approach again
    PAUSE_AND_PLAN = "pause_and_plan"  # Stop to reassess
    ALTERNATIVE_APPROACH = "alternative_approach"  # Try different method
    SEEK_ASSISTANCE = "seek_assistance"  # Check menu/instructions
    PERSIST_INCORRECT = "persist_incorrect"  # Continue despite error
    ABANDON_TASK = "abandon_task"  # Move to different station


class EmotionalState(Enum):
    """Emotional regulation states during recovery"""
    CALM = "calm"
    FRUSTRATED = "frustrated"
    ANXIOUS = "anxious"
    DETERMINED = "determined"
    CONFUSED = "confused"
    CONFIDENT = "confident"


@dataclass
class ErrorEvent:
    """Single error event with context"""
    timestamp: float
    error_type: str
    station_id: Optional[int]

    # Pre-error context
    preceding_success_count: int = 0
    time_since_last_error: float = 0.0
    cognitive_load_before: float = 0.0

    # Error characteristics
    severity: float = 0.0  # 0-1 scale
    was_repeated: bool = False  # Same error as previous
    error_cascade: bool = False  # Led to multiple errors

    # Detection
    detection_latency: float = 0.0  # Time to realize error
    detection_source: str = ""  # How error was detected


@dataclass
class RecoveryPattern:
    """Pattern of recovery from an error"""
    error_event: ErrorEvent

    # Recovery timeline
    recovery_start: float
    recovery_end: float
    recovery_duration: float

    # Strategy used
    primary_strategy: RecoveryStrategy
    strategy_switches: int = 0

    # Behavioral indicators
    movement_pattern: str = ""  # "exploratory", "direct", "hesitant"
    gaze_pattern: str = ""  # "focused", "scanning", "checking"
    pause_duration: float = 0.0

    # Emotional regulation
    emotional_state: EmotionalState = EmotionalState.CALM
    stress_indicators: float = 0.0  # 0-1 scale
    frustration_level: float = 0.0  # 0-1 scale

    # Outcome
    successful_recovery: bool = False
    time_to_success: Optional[float] = None
    learned_from_error: bool = False  # Avoided same error later

    @property
    def is_adaptive_recovery(self) -> bool:
        """Check if recovery showed adaptation"""
        return (self.successful_recovery and
                self.strategy_switches <= 1 and
                self.recovery_duration < 5.0)


@dataclass
class LearningFromMistakes:
    """Tracks how participant learns from errors"""
    error_type: str

    # Error frequency over time
    occurrence_times: List[float] = field(default_factory=list)
    recovery_durations: List[float] = field(default_factory=list)

    # Learning indicators
    decreasing_frequency: bool = False
    faster_recovery: bool = False
    strategy_refinement: bool = False

    # Adaptation metrics
    initial_recovery_time: float = 0.0
    final_recovery_time: float = 0.0
    improvement_rate: float = 0.0

    @property
    def shows_learning(self) -> bool:
        """Check if participant learned from this error type"""
        return (self.decreasing_frequency or
                self.faster_recovery or
                self.strategy_refinement)


class ErrorRecoveryAnalyzer:
    """Analyzes error detection and recovery patterns"""

    def __init__(self, events: pd.DataFrame, continuous: pd.DataFrame):
        self.events = events
        self.continuous = continuous
        self.error_events: List[ErrorEvent] = []
        self.recovery_patterns: List[RecoveryPattern] = []
        self.learning_patterns: Dict[str, LearningFromMistakes] = {}

    def analyze_all_errors(self) -> Dict[str, Any]:
        """Complete error and recovery analysis"""

        # Extract all error events
        self.error_events = self._extract_error_events()

        # Analyze recovery for each error
        for error in self.error_events:
            recovery = self._analyze_recovery(error)
            if recovery:
                self.recovery_patterns.append(recovery)

        # Analyze learning from mistakes
        self.learning_patterns = self._analyze_learning_patterns()

        # Generate summary
        return self._generate_summary()

    def _extract_error_events(self) -> List[ErrorEvent]:
        """Extract and contextualize all error events"""
        errors = []

        error_rows = self.events[self.events['EventType'] == EventType.ERROR]

        for i, (_, error_row) in enumerate(error_rows.iterrows()):
            # Get error context
            timestamp = error_row['Timestamp']

            # Count preceding successes
            recent_events = self.events[
                (self.events['Timestamp'] > timestamp - 30) &
                (self.events['Timestamp'] < timestamp)
            ]
            success_count = len(recent_events[
                recent_events['EventType'] == EventType.TASK_COMPLETED
            ])

            # Time since last error
            if i > 0:
                prev_error = error_rows.iloc[i-1]
                time_since_last = timestamp - prev_error['Timestamp']
            else:
                time_since_last = float('inf')

            # Cognitive load before error
            pre_error_data = self.continuous[
                (self.continuous['Timestamp'] > timestamp - 2) &
                (self.continuous['Timestamp'] < timestamp)
            ]
            cognitive_load = self._estimate_cognitive_load(pre_error_data)

            # Check if repeated error
            was_repeated = False
            if i > 0 and time_since_last < 10:
                # Check if same type of error in same location
                was_repeated = True

            # Detect error cascade
            following_errors = error_rows[
                (error_rows['Timestamp'] > timestamp) &
                (error_rows['Timestamp'] < timestamp + 5)
            ]
            error_cascade = len(following_errors) > 0

            # Detection latency (time to next corrective action)
            corrective_events = self.events[
                (self.events['Timestamp'] > timestamp) &
                (self.events['EventType'].isin([
                    EventType.OBJECT_GRAB,
                    EventType.BUTTON_PRESS,
                    EventType.OBJECT_MOVE_START
                ]))
            ]

            if len(corrective_events) > 0:
                detection_latency = corrective_events.iloc[0]['Timestamp'] - timestamp
                detection_source = corrective_events.iloc[0]['EventType'].name
            else:
                detection_latency = 0.0
                detection_source = "undetected"

            error_event = ErrorEvent(
                timestamp=timestamp,
                error_type=error_row.get('Details', 'unknown'),
                station_id=error_row.get('StationId', None),
                preceding_success_count=success_count,
                time_since_last_error=time_since_last,
                cognitive_load_before=cognitive_load,
                severity=self._estimate_error_severity(error_row),
                was_repeated=was_repeated,
                error_cascade=error_cascade,
                detection_latency=detection_latency,
                detection_source=detection_source
            )

            errors.append(error_event)

        return errors

    def _analyze_recovery(self, error: ErrorEvent) -> Optional[RecoveryPattern]:
        """Analyze recovery pattern for a single error"""

        # Get recovery window data
        recovery_start = error.timestamp
        recovery_end = error.timestamp + config.RECOVERY_WINDOW

        recovery_data = self.continuous[
            (self.continuous['Timestamp'] >= recovery_start) &
            (self.continuous['Timestamp'] <= recovery_end)
        ]

        if len(recovery_data) < 10:
            return None

        # Identify recovery strategy
        strategy = self._identify_recovery_strategy(error, recovery_data)

        # Analyze movement pattern
        movement_pattern = self._analyze_movement_pattern(recovery_data)

        # Analyze gaze pattern
        gaze_pattern = self._analyze_gaze_pattern(recovery_data)

        # Calculate pause duration
        pause_duration = self._calculate_pause_duration(recovery_data)

        # Assess emotional state
        emotional_state, stress, frustration = self._assess_emotional_state(recovery_data)

        # Check if recovery was successful
        success_events = self.events[
            (self.events['Timestamp'] > recovery_start) &
            (self.events['Timestamp'] < recovery_end) &
            (self.events['EventType'] == EventType.TASK_COMPLETED)
        ]

        successful = len(success_events) > 0
        time_to_success = None
        if successful:
            time_to_success = success_events.iloc[0]['Timestamp'] - error.timestamp

        # Check if learned from error
        learned = self._check_learning(error)

        # Count strategy switches
        strategy_switches = self._count_strategy_switches(recovery_data)

        # Determine actual recovery end
        if successful:
            actual_recovery_end = success_events.iloc[0]['Timestamp']
        else:
            # Find when normal behavior resumed
            actual_recovery_end = self._find_behavior_normalization(recovery_data, error.timestamp)

        recovery_duration = actual_recovery_end - recovery_start

        return RecoveryPattern(
            error_event=error,
            recovery_start=recovery_start,
            recovery_end=actual_recovery_end,
            recovery_duration=recovery_duration,
            primary_strategy=strategy,
            strategy_switches=strategy_switches,
            movement_pattern=movement_pattern,
            gaze_pattern=gaze_pattern,
            pause_duration=pause_duration,
            emotional_state=emotional_state,
            stress_indicators=stress,
            frustration_level=frustration,
            successful_recovery=successful,
            time_to_success=time_to_success,
            learned_from_error=learned
        )

    def _identify_recovery_strategy(self, error: ErrorEvent,
                                   recovery_data: pd.DataFrame) -> RecoveryStrategy:
        """Identify primary recovery strategy used"""

        # Check for immediate retry (quick re-engagement)
        first_action = self.events[
            (self.events['Timestamp'] > error.timestamp) &
            (self.events['Timestamp'] < error.timestamp + 1.0)
        ]

        if len(first_action) > 0 and first_action.iloc[0]['EventType'] == EventType.OBJECT_GRAB:
            return RecoveryStrategy.IMMEDIATE_RETRY

        # Check for pause and plan (delay before action)
        if len(first_action) == 0 or (first_action.iloc[0]['Timestamp'] - error.timestamp) > 2.0:
            return RecoveryStrategy.PAUSE_AND_PLAN

        # Check for menu check (seek assistance)
        menu_check = self.events[
            (self.events['Timestamp'] > error.timestamp) &
            (self.events['Timestamp'] < error.timestamp + 5.0) &
            (self.events['EventType'] == EventType.BUTTON_PRESS)
        ]

        if len(menu_check) > 0:
            return RecoveryStrategy.SEEK_ASSISTANCE

        # Check for alternative approach (different movement pattern)
        if self._detect_strategy_change(recovery_data):
            return RecoveryStrategy.ALTERNATIVE_APPROACH

        # Check for task abandonment (move to different station)
        station_change = self._detect_station_change(error.timestamp, error.timestamp + 10)
        if station_change:
            return RecoveryStrategy.ABANDON_TASK

        # Default to persist incorrect if no clear strategy
        return RecoveryStrategy.PERSIST_INCORRECT

    def _analyze_movement_pattern(self, data: pd.DataFrame) -> str:
        """Classify movement pattern during recovery"""

        if 'ControllerPosX' not in data.columns:
            return "unknown"

        positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values

        if len(positions) < 3:
            return "minimal"

        # Calculate path characteristics
        path_length = np.sum(np.linalg.norm(np.diff(positions, axis=0), axis=1))
        displacement = np.linalg.norm(positions[-1] - positions[0])

        # Calculate velocity variance
        velocities = np.linalg.norm(np.diff(positions, axis=0), axis=1)
        velocity_variance = np.var(velocities)

        # Classify pattern
        if path_length < 0.1:
            return "stationary"
        elif displacement > 0 and path_length / displacement > 2.0:
            return "exploratory"
        elif velocity_variance > 0.5:
            return "hesitant"
        else:
            return "direct"

    def _analyze_gaze_pattern(self, data: pd.DataFrame) -> str:
        """Classify gaze pattern during recovery"""

        if 'GazeDirX' not in data.columns:
            return "unknown"

        gaze_dirs = data[['GazeDirX', 'GazeDirY']].values

        if len(gaze_dirs) < 3:
            return "minimal"

        # Calculate gaze movement
        gaze_changes = np.linalg.norm(np.diff(gaze_dirs, axis=0), axis=1)
        total_gaze_movement = np.sum(gaze_changes)

        # Calculate fixation stability
        gaze_variance = np.var(gaze_dirs)

        # Classify pattern
        if total_gaze_movement < 0.5:
            return "focused"
        elif gaze_variance > 0.3:
            return "scanning"
        elif self._detect_menu_checking(data):
            return "checking"
        else:
            return "wandering"

    def _calculate_pause_duration(self, data: pd.DataFrame) -> float:
        """Calculate duration of pause after error"""

        if 'ControllerPosX' not in data.columns:
            return 0.0

        positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values
        timestamps = data['Timestamp'].values

        if len(positions) < 2:
            return 0.0

        # Find periods of no movement
        velocities = np.linalg.norm(np.diff(positions, axis=0), axis=1)
        stationary = velocities < 0.001

        # Find longest continuous pause
        pause_start = None
        max_pause = 0.0

        for i, is_stationary in enumerate(stationary):
            if is_stationary and pause_start is None:
                pause_start = i
            elif not is_stationary and pause_start is not None:
                pause_duration = timestamps[i] - timestamps[pause_start]
                max_pause = max(max_pause, pause_duration)
                pause_start = None

        return max_pause

    def _assess_emotional_state(self, data: pd.DataFrame) -> Tuple[EmotionalState, float, float]:
        """Assess emotional state from behavioral indicators"""

        stress_level = 0.0
        frustration_level = 0.0

        # Calculate stress from physiological proxies
        if 'ControllerPosX' in data.columns:
            # Tremor as stress indicator
            positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values
            if len(positions) > 10:
                # High-frequency movement
                high_freq_movement = self._calculate_tremor(positions)
                stress_level += min(1.0, high_freq_movement * 10)

        # Calculate frustration from behavior
        if 'HeadPosX' in data.columns:
            # Head movement variance as frustration
            head_var = np.var(data[['HeadPosX', 'HeadPosY', 'HeadPosZ']].values)
            frustration_level += min(1.0, head_var * 5)

        # Rapid repeated actions as frustration
        rapid_actions = self._count_rapid_actions(data['Timestamp'].min(), data['Timestamp'].max())
        if rapid_actions > 3:
            frustration_level = min(1.0, frustration_level + 0.3)

        # Normalize
        stress_level = min(1.0, stress_level)
        frustration_level = min(1.0, frustration_level)

        # Determine emotional state
        if frustration_level > 0.7:
            state = EmotionalState.FRUSTRATED
        elif stress_level > 0.7:
            state = EmotionalState.ANXIOUS
        elif stress_level < 0.3 and frustration_level < 0.3:
            state = EmotionalState.CALM
        elif self._detect_determination(data):
            state = EmotionalState.DETERMINED
        else:
            state = EmotionalState.CONFUSED

        return state, stress_level, frustration_level

    def _calculate_tremor(self, positions: np.ndarray) -> float:
        """Calculate high-frequency tremor in movement"""

        if len(positions) < 10:
            return 0.0

        # Calculate accelerations
        velocity = np.diff(positions, axis=0)
        acceleration = np.diff(velocity, axis=0)
        jerk = np.diff(acceleration, axis=0)

        # High-frequency component
        jerk_magnitude = np.linalg.norm(jerk, axis=1)

        # Use FFT to find high-frequency content
        if len(jerk_magnitude) > 10:
            freqs = np.fft.fftfreq(len(jerk_magnitude))
            fft = np.abs(np.fft.fft(jerk_magnitude))

            # High frequency (> 5Hz assuming 60Hz sampling)
            high_freq_power = np.sum(fft[np.abs(freqs) > 5])
            total_power = np.sum(fft)

            if total_power > 0:
                return high_freq_power / total_power

        return 0.0

    def _count_rapid_actions(self, start_time: float, end_time: float) -> int:
        """Count rapid repeated actions indicating frustration"""

        action_events = self.events[
            (self.events['Timestamp'] >= start_time) &
            (self.events['Timestamp'] <= end_time) &
            (self.events['EventType'].isin([
                EventType.OBJECT_GRAB,
                EventType.OBJECT_RELEASE
            ]))
        ]

        if len(action_events) < 2:
            return 0

        # Count actions with < 0.5s between them
        timestamps = action_events['Timestamp'].values
        rapid_count = np.sum(np.diff(timestamps) < 0.5)

        return rapid_count

    def _detect_determination(self, data: pd.DataFrame) -> bool:
        """Detect determined behavior pattern"""

        # Steady, purposeful movement despite error
        if 'ControllerPosX' in data.columns:
            positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values

            if len(positions) > 5:
                velocities = np.linalg.norm(np.diff(positions, axis=0), axis=1)

                # Consistent non-zero velocity
                moving = velocities > 0.001
                if np.mean(moving) > 0.6 and np.std(velocities[moving]) < 0.1:
                    return True

        return False

    def _check_learning(self, error: ErrorEvent) -> bool:
        """Check if participant learned from this error"""

        # Look for same error type later in session
        later_errors = self.events[
            (self.events['Timestamp'] > error.timestamp + 60) &
            (self.events['EventType'] == EventType.ERROR)
        ]

        # If same error doesn't repeat, learning occurred
        if error.error_type != 'unknown':
            same_error_later = later_errors[later_errors['Details'] == error.error_type]
            return len(same_error_later) == 0

        return False

    def _count_strategy_switches(self, data: pd.DataFrame) -> int:
        """Count number of strategy switches during recovery"""

        # Simplified: look for major behavioral shifts
        if 'ControllerPosX' not in data.columns:
            return 0

        positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values

        if len(positions) < 10:
            return 0

        # Sliding window to detect behavior changes
        window_size = 5
        switches = 0

        for i in range(len(positions) - 2 * window_size):
            window1 = positions[i:i+window_size]
            window2 = positions[i+window_size:i+2*window_size]

            # Compare movement patterns
            pattern1 = np.std(window1)
            pattern2 = np.std(window2)

            # Significant change indicates strategy switch
            if abs(pattern1 - pattern2) > 0.1:
                switches += 1

        return min(switches, 5)  # Cap at 5

    def _find_behavior_normalization(self, data: pd.DataFrame, error_time: float) -> float:
        """Find when behavior returns to normal after error"""

        # Default to 5 seconds after error if can't determine
        default_end = error_time + 5.0

        if 'ControllerPosX' not in data.columns:
            return default_end

        positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values
        timestamps = data['Timestamp'].values

        if len(positions) < 10:
            return default_end

        # Calculate rolling variance
        window_size = 5
        variances = []

        for i in range(len(positions) - window_size):
            window = positions[i:i+window_size]
            variances.append(np.var(window))

        # Find when variance stabilizes
        if len(variances) > 10:
            baseline_var = np.median(variances[-10:])

            for i, var in enumerate(variances):
                if abs(var - baseline_var) < 0.1 * baseline_var:
                    return timestamps[i + window_size]

        return default_end

    def _estimate_cognitive_load(self, data: pd.DataFrame) -> float:
        """Estimate cognitive load from behavioral indicators"""

        load = 0.0
        indicators = 0

        # Gaze entropy indicates cognitive load
        if 'GazeDirX' in data.columns and len(data) > 5:
            gaze_dirs = data[['GazeDirX', 'GazeDirY']].values
            gaze_entropy = stats.entropy(
                np.histogram2d(gaze_dirs[:, 0], gaze_dirs[:, 1], bins=5)[0].flatten()
            )
            load += min(1.0, gaze_entropy / 3.0)
            indicators += 1

        # Movement complexity
        if 'ControllerPosX' in data.columns and len(data) > 5:
            positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values
            path_complexity = self._calculate_path_complexity(positions)
            load += min(1.0, path_complexity)
            indicators += 1

        if indicators > 0:
            return load / indicators
        return 0.5  # Default medium load

    def _calculate_path_complexity(self, positions: np.ndarray) -> float:
        """Calculate complexity of movement path"""

        if len(positions) < 3:
            return 0.0

        # Path length vs displacement
        path_length = np.sum(np.linalg.norm(np.diff(positions, axis=0), axis=1))
        displacement = np.linalg.norm(positions[-1] - positions[0])

        if displacement > 0:
            tortuosity = path_length / displacement
            return min(1.0, (tortuosity - 1.0) / 3.0)

        return 0.5

    def _estimate_error_severity(self, error_row: pd.Series) -> float:
        """Estimate severity of an error"""

        # Simple heuristic based on error type and context
        severity = 0.5  # Default medium severity

        # Errors at critical moments are more severe
        if 'Details' in error_row:
            if 'critical' in error_row['Details'].lower():
                severity = 0.9
            elif 'minor' in error_row['Details'].lower():
                severity = 0.3

        return severity

    def _detect_strategy_change(self, data: pd.DataFrame) -> bool:
        """Detect if participant changed approach strategy"""

        if 'ControllerPosX' not in data.columns or len(data) < 20:
            return False

        positions = data[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values

        # Compare first and second half of recovery
        mid_point = len(positions) // 2
        first_half = positions[:mid_point]
        second_half = positions[mid_point:]

        # Different movement patterns indicate strategy change
        if len(first_half) > 5 and len(second_half) > 5:
            pattern1 = np.std(first_half, axis=0)
            pattern2 = np.std(second_half, axis=0)

            # Significant difference in patterns
            if np.linalg.norm(pattern1 - pattern2) > 0.2:
                return True

        return False

    def _detect_station_change(self, start_time: float, end_time: float) -> bool:
        """Detect if participant moved to different station"""

        # Look for significant position change
        start_data = self.continuous[
            (self.continuous['Timestamp'] >= start_time) &
            (self.continuous['Timestamp'] < start_time + 1.0)
        ]

        end_data = self.continuous[
            (self.continuous['Timestamp'] >= end_time - 1.0) &
            (self.continuous['Timestamp'] <= end_time)
        ]

        if 'HeadPosX' in start_data.columns and len(start_data) > 0 and len(end_data) > 0:
            start_pos = start_data[['HeadPosX', 'HeadPosY', 'HeadPosZ']].mean().values
            end_pos = end_data[['HeadPosX', 'HeadPosY', 'HeadPosZ']].mean().values

            # Large position change indicates station change
            if np.linalg.norm(end_pos - start_pos) > 1.0:
                return True

        return False

    def _detect_menu_checking(self, data: pd.DataFrame) -> bool:
        """Detect if gaze is checking menu/instructions"""

        if 'GazeDirY' not in data.columns:
            return False

        # Menu typically above, so check for upward gaze
        gaze_y = data['GazeDirY'].values

        # Sustained upward gaze
        upward_gaze = gaze_y > 0.5
        if np.mean(upward_gaze) > 0.3:
            return True

        return False

    def _analyze_learning_patterns(self) -> Dict[str, LearningFromMistakes]:
        """Analyze learning from different error types"""

        learning_patterns = {}

        # Group errors by type
        error_types = {}
        for error in self.error_events:
            if error.error_type not in error_types:
                error_types[error.error_type] = []
            error_types[error.error_type].append(error)

        # Analyze each error type
        for error_type, errors in error_types.items():
            if len(errors) < 2:
                continue

            learning = LearningFromMistakes(error_type=error_type)

            # Extract occurrence times and recovery durations
            for error in errors:
                learning.occurrence_times.append(error.timestamp)

                # Find corresponding recovery
                recovery = next(
                    (r for r in self.recovery_patterns if r.error_event == error),
                    None
                )
                if recovery:
                    learning.recovery_durations.append(recovery.recovery_duration)

            # Check for decreasing frequency
            if len(learning.occurrence_times) > 2:
                # Calculate inter-error intervals
                intervals = np.diff(learning.occurrence_times)
                if len(intervals) > 1:
                    # Increasing intervals = decreasing frequency
                    learning.decreasing_frequency = intervals[-1] > intervals[0] * 1.5

            # Check for faster recovery
            if len(learning.recovery_durations) > 2:
                learning.initial_recovery_time = np.mean(learning.recovery_durations[:2])
                learning.final_recovery_time = np.mean(learning.recovery_durations[-2:])
                learning.faster_recovery = learning.final_recovery_time < learning.initial_recovery_time * 0.7

                # Calculate improvement rate
                if learning.initial_recovery_time > 0:
                    learning.improvement_rate = (
                        (learning.initial_recovery_time - learning.final_recovery_time) /
                        learning.initial_recovery_time
                    )

            # Check for strategy refinement
            # Look at strategy distribution over time
            early_strategies = []
            late_strategies = []

            for i, error in enumerate(errors):
                recovery = next(
                    (r for r in self.recovery_patterns if r.error_event == error),
                    None
                )
                if recovery:
                    if i < len(errors) // 2:
                        early_strategies.append(recovery.primary_strategy)
                    else:
                        late_strategies.append(recovery.primary_strategy)

            # Less strategy variety in later attempts indicates refinement
            if early_strategies and late_strategies:
                early_variety = len(set(early_strategies))
                late_variety = len(set(late_strategies))
                learning.strategy_refinement = late_variety < early_variety

            learning_patterns[error_type] = learning

        return learning_patterns

    def _generate_summary(self) -> Dict[str, Any]:
        """Generate comprehensive summary of error recovery analysis"""

        summary = {
            'total_errors': len(self.error_events),
            'total_recoveries': len(self.recovery_patterns),
            'error_types': {},
            'recovery_strategies': {},
            'emotional_regulation': {},
            'learning_metrics': {},
            'key_findings': []
        }

        if not self.error_events:
            return summary

        # Error type distribution
        error_type_counts = {}
        for error in self.error_events:
            error_type_counts[error.error_type] = error_type_counts.get(error.error_type, 0) + 1
        summary['error_types'] = error_type_counts

        # Recovery strategy distribution
        if self.recovery_patterns:
            strategy_counts = {}
            for recovery in self.recovery_patterns:
                strategy = recovery.primary_strategy.value
                strategy_counts[strategy] = strategy_counts.get(strategy, 0) + 1
            summary['recovery_strategies'] = strategy_counts

            # Emotional state distribution
            emotion_counts = {}
            for recovery in self.recovery_patterns:
                emotion = recovery.emotional_state.value
                emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
            summary['emotional_regulation'] = emotion_counts

            # Recovery metrics
            summary['recovery_metrics'] = {
                'avg_recovery_duration': np.mean([r.recovery_duration for r in self.recovery_patterns]),
                'successful_recovery_rate': np.mean([r.successful_recovery for r in self.recovery_patterns]),
                'adaptive_recovery_rate': np.mean([r.is_adaptive_recovery for r in self.recovery_patterns]),
                'avg_stress_level': np.mean([r.stress_indicators for r in self.recovery_patterns]),
                'avg_frustration_level': np.mean([r.frustration_level for r in self.recovery_patterns])
            }

        # Learning metrics
        if self.learning_patterns:
            learning_types = [l for l in self.learning_patterns.values() if l.shows_learning]
            summary['learning_metrics'] = {
                'error_types_showing_learning': len(learning_types),
                'total_error_types': len(self.learning_patterns),
                'avg_improvement_rate': np.mean([l.improvement_rate for l in learning_types])
                if learning_types else 0.0
            }

        # Key findings
        findings = []

        # Most common error type
        if error_type_counts:
            most_common = max(error_type_counts, key=error_type_counts.get)
            findings.append(f"Most common error: {most_common} ({error_type_counts[most_common]} occurrences)")

        # Preferred recovery strategy
        if summary['recovery_strategies']:
            preferred = max(summary['recovery_strategies'], key=summary['recovery_strategies'].get)
            findings.append(f"Preferred recovery strategy: {preferred}")

        # Learning effectiveness
        if summary['learning_metrics']['error_types_showing_learning'] > 0:
            learning_rate = (summary['learning_metrics']['error_types_showing_learning'] /
                           summary['learning_metrics']['total_error_types'])
            findings.append(f"Learning effectiveness: {learning_rate:.1%} of error types show improvement")

        # Emotional regulation
        if summary['recovery_metrics']:
            if summary['recovery_metrics']['avg_stress_level'] > 0.6:
                findings.append("High stress levels during error recovery")
            elif summary['recovery_metrics']['avg_stress_level'] < 0.3:
                findings.append("Good emotional regulation during errors")

        summary['key_findings'] = findings

        return summary