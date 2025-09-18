"""
Learning Curve Extraction Module

Analyzes skill acquisition, improvement trajectories, and learning patterns
across sessions and within individual sessions.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any, Callable
import numpy as np
import pandas as pd
from enum import Enum
from scipy import stats, optimize, signal
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures

from config.constants import (
    NUM_STATIONS,
    SEQUENCE_LENGTH,
    SUCCESS_THRESHOLD
)


class LearningPhase(Enum):
    """Phases of skill acquisition"""
    INITIAL_EXPOSURE = "initial_exposure"  # First attempts, high variability
    RAPID_IMPROVEMENT = "rapid_improvement"  # Steep learning curve
    REFINEMENT = "refinement"  # Fine-tuning skills
    PLATEAU = "plateau"  # Temporary performance ceiling
    BREAKTHROUGH = "breakthrough"  # Sudden improvement after plateau
    MASTERY = "mastery"  # Consistent high performance
    OVERLEARNING = "overlearning"  # Continued practice at mastery


class SkillDomain(Enum):
    """Different skill domains being learned"""
    MOTOR_CONTROL = "motor_control"  # Hand-eye coordination
    SPATIAL_MEMORY = "spatial_memory"  # Remember station locations
    SEQUENCE_MEMORY = "sequence_memory"  # Remember digit sequence
    ERROR_CORRECTION = "error_correction"  # Recovery from mistakes
    SPEED = "speed"  # Task completion time
    ACCURACY = "accuracy"  # Error rate
    EFFICIENCY = "efficiency"  # Path optimization


@dataclass
class LearningMetric:
    """Single metric tracked over time"""
    name: str
    values: List[float]
    timestamps: List[float]

    # Curve fitting
    curve_type: str = ""  # "exponential", "power", "logistic", "linear"
    curve_params: Dict[str, float] = field(default_factory=dict)
    r_squared: float = 0.0

    # Learning characteristics
    learning_rate: float = 0.0
    asymptote: Optional[float] = None
    time_to_criterion: Optional[float] = None

    @property
    def shows_improvement(self) -> bool:
        """Check if metric shows improvement over time"""
        if len(self.values) < 3:
            return False

        # Fit linear trend
        x = np.arange(len(self.values))
        slope, _, r_value, _, _ = stats.linregress(x, self.values)

        # Positive slope with reasonable fit indicates improvement
        # (reverse for metrics where lower is better)
        if self.name in ['error_rate', 'completion_time', 'hesitations']:
            return slope < 0 and abs(r_value) > 0.3
        else:
            return slope > 0 and abs(r_value) > 0.3


@dataclass
class SessionLearning:
    """Learning within a single session"""
    session_id: str
    start_time: float
    duration: float

    # Performance segments (divide session into chunks)
    segment_performance: List[float]  # Performance in each time segment
    segment_times: List[float]

    # Learning phases detected
    phases: List[Tuple[LearningPhase, float, float]]  # (phase, start_time, end_time)

    # Key events
    breakthrough_points: List[float]  # Times of sudden improvements
    plateau_regions: List[Tuple[float, float]]  # Plateau start/end times

    # Within-session learning rate
    learning_rate: float = 0.0
    final_performance: float = 0.0

    @property
    def shows_within_session_learning(self) -> bool:
        """Check if learning occurred within session"""
        if len(self.segment_performance) < 3:
            return False

        # Compare first third to last third
        first_third = np.mean(self.segment_performance[:len(self.segment_performance)//3])
        last_third = np.mean(self.segment_performance[-len(self.segment_performance)//3:])

        # Significant improvement indicates learning
        return last_third > first_third * 1.2


@dataclass
class SkillTransfer:
    """Transfer of learning between skills"""
    source_skill: SkillDomain
    target_skill: SkillDomain
    transfer_coefficient: float  # -1 to 1 (negative = interference)
    time_lag: float  # Delay before transfer appears
    evidence_strength: float  # Statistical confidence

    @property
    def shows_positive_transfer(self) -> bool:
        return self.transfer_coefficient > 0.2 and self.evidence_strength > 0.7


class LearningCurveExtractor:
    """Extracts and analyzes learning curves from behavioral data"""

    def __init__(self, sessions_data: Dict[str, pd.DataFrame]):
        """
        Initialize with data from multiple sessions

        Args:
            sessions_data: Dict mapping session_id to event DataFrame
        """
        self.sessions_data = sessions_data
        self.session_order = sorted(sessions_data.keys())
        self.learning_metrics: Dict[str, LearningMetric] = {}
        self.session_learning: List[SessionLearning] = []
        self.skill_transfers: List[SkillTransfer] = []

    def extract_all_curves(self) -> Dict[str, Any]:
        """Extract all learning curves and patterns"""

        # Extract within-session learning for each session
        for session_id in self.session_order:
            session_learning = self._analyze_session_learning(session_id)
            self.session_learning.append(session_learning)

        # Extract cross-session learning curves
        self._extract_cross_session_curves()

        # Detect skill transfer
        self._analyze_skill_transfer()

        # Identify learning phases
        phases = self._identify_learning_phases()

        # Find plateaus and breakthroughs
        plateaus = self._detect_plateaus()
        breakthroughs = self._detect_breakthroughs()

        # Generate summary
        return self._generate_summary(phases, plateaus, breakthroughs)

    def _analyze_session_learning(self, session_id: str) -> SessionLearning:
        """Analyze learning within a single session"""

        events = self.sessions_data[session_id]

        # Divide session into time segments
        session_duration = events['Timestamp'].max() - events['Timestamp'].min()
        segment_duration = session_duration / 10  # 10 segments

        segment_performance = []
        segment_times = []

        for i in range(10):
            segment_start = events['Timestamp'].min() + i * segment_duration
            segment_end = segment_start + segment_duration

            segment_events = events[
                (events['Timestamp'] >= segment_start) &
                (events['Timestamp'] < segment_end)
            ]

            if len(segment_events) > 0:
                # Calculate performance in this segment
                performance = self._calculate_segment_performance(segment_events)
                segment_performance.append(performance)
                segment_times.append(segment_start + segment_duration/2)

        # Detect phases within session
        phases = self._detect_session_phases(segment_performance, segment_times)

        # Find breakthrough points
        breakthrough_points = self._find_breakthroughs(segment_performance, segment_times)

        # Find plateaus
        plateau_regions = self._find_plateaus(segment_performance, segment_times)

        # Calculate learning rate
        if len(segment_performance) > 1:
            x = np.arange(len(segment_performance))
            slope, _, _, _, _ = stats.linregress(x, segment_performance)
            learning_rate = slope
        else:
            learning_rate = 0.0

        return SessionLearning(
            session_id=session_id,
            start_time=events['Timestamp'].min(),
            duration=session_duration,
            segment_performance=segment_performance,
            segment_times=segment_times,
            phases=phases,
            breakthrough_points=breakthrough_points,
            plateau_regions=plateau_regions,
            learning_rate=learning_rate,
            final_performance=segment_performance[-1] if segment_performance else 0.0
        )

    def _calculate_segment_performance(self, events: pd.DataFrame) -> float:
        """Calculate performance metric for a time segment"""

        # Composite performance score
        score = 0.0
        weights = 0.0

        # Success rate
        from config.event_types import EventType
        successes = len(events[events['EventType'] == EventType.TASK_COMPLETED])
        errors = len(events[events['EventType'] == EventType.ERROR])

        if successes + errors > 0:
            success_rate = successes / (successes + errors)
            score += success_rate * 0.4
            weights += 0.4

        # Speed (inverse of completion time)
        completions = events[events['EventType'] == EventType.TASK_COMPLETED]
        if len(completions) > 1:
            completion_times = np.diff(completions['Timestamp'].values)
            avg_time = np.mean(completion_times)
            # Normalize to 0-1 (assume 30s is slow, 5s is fast)
            speed_score = 1.0 - min(1.0, (avg_time - 5) / 25)
            score += speed_score * 0.3
            weights += 0.3

        # Efficiency (from movement data if available)
        if 'ControllerPosX' in events.columns:
            efficiency = self._calculate_movement_efficiency(events)
            score += efficiency * 0.3
            weights += 0.3

        if weights > 0:
            return score / weights
        return 0.0

    def _calculate_movement_efficiency(self, events: pd.DataFrame) -> float:
        """Calculate movement efficiency score"""

        # Simplified: use variance as inverse proxy for efficiency
        if 'ControllerPosX' in events.columns and len(events) > 5:
            controller_variance = np.var(events[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values)
            # Lower variance = more efficient
            efficiency = 1.0 / (1.0 + controller_variance)
            return min(1.0, efficiency)
        return 0.5

    def _detect_session_phases(self, performance: List[float],
                              times: List[float]) -> List[Tuple[LearningPhase, float, float]]:
        """Detect learning phases within a session"""

        phases = []

        if len(performance) < 3:
            return phases

        # Calculate performance derivatives
        perf_array = np.array(performance)
        first_derivative = np.gradient(perf_array)
        second_derivative = np.gradient(first_derivative)

        for i in range(len(performance)):
            phase = None

            # Initial exposure: high variability, low performance
            if i < 2 and performance[i] < 0.3:
                phase = LearningPhase.INITIAL_EXPOSURE

            # Rapid improvement: positive first derivative
            elif first_derivative[i] > 0.05:
                phase = LearningPhase.RAPID_IMPROVEMENT

            # Plateau: near-zero first derivative
            elif abs(first_derivative[i]) < 0.02:
                phase = LearningPhase.PLATEAU

            # Breakthrough: sudden increase after plateau
            elif i > 0 and first_derivative[i] > 0.1 and abs(first_derivative[i-1]) < 0.02:
                phase = LearningPhase.BREAKTHROUGH

            # Mastery: high performance, low variability
            elif performance[i] > 0.8 and i > len(performance) // 2:
                phase = LearningPhase.MASTERY

            # Refinement: small positive improvements
            elif 0 < first_derivative[i] < 0.05 and performance[i] > 0.5:
                phase = LearningPhase.REFINEMENT

            if phase and (not phases or phases[-1][0] != phase):
                start_time = times[i]
                end_time = times[i+1] if i+1 < len(times) else times[i] + 60
                phases.append((phase, start_time, end_time))

        return phases

    def _find_breakthroughs(self, performance: List[float], times: List[float]) -> List[float]:
        """Find breakthrough moments in performance"""

        breakthroughs = []

        if len(performance) < 3:
            return breakthroughs

        # Look for sudden jumps in performance
        for i in range(1, len(performance)):
            # Check if performance jumped significantly
            if performance[i] > performance[i-1] * 1.5 and performance[i] > 0.3:
                breakthroughs.append(times[i])

        return breakthroughs

    def _find_plateaus(self, performance: List[float],
                      times: List[float]) -> List[Tuple[float, float]]:
        """Find plateau regions in performance"""

        plateaus = []

        if len(performance) < 4:
            return plateaus

        # Look for regions with minimal change
        plateau_start = None

        for i in range(len(performance) - 1):
            # Check if performance is stable
            if i > 0:
                change = abs(performance[i] - performance[i-1])

                if change < 0.05:  # Minimal change
                    if plateau_start is None:
                        plateau_start = i-1
                else:
                    if plateau_start is not None and i - plateau_start > 2:
                        # Plateau lasted at least 3 segments
                        plateaus.append((times[plateau_start], times[i]))
                    plateau_start = None

        return plateaus

    def _extract_cross_session_curves(self):
        """Extract learning curves across sessions"""

        # Track multiple metrics across sessions
        metrics_to_track = [
            ('success_rate', self._calculate_success_rate),
            ('completion_speed', self._calculate_completion_speed),
            ('error_rate', self._calculate_error_rate),
            ('path_efficiency', self._calculate_path_efficiency),
            ('memory_span', self._calculate_memory_span)
        ]

        for metric_name, calculator in metrics_to_track:
            values = []
            timestamps = []

            for session_id in self.session_order:
                events = self.sessions_data[session_id]
                value = calculator(events)

                values.append(value)
                timestamps.append(events['Timestamp'].min())

            if len(values) > 2:
                # Fit learning curve
                metric = self._fit_learning_curve(values, timestamps, metric_name)
                self.learning_metrics[metric_name] = metric

    def _fit_learning_curve(self, values: List[float], timestamps: List[float],
                           metric_name: str) -> LearningMetric:
        """Fit various learning curve models and select best"""

        metric = LearningMetric(
            name=metric_name,
            values=values,
            timestamps=timestamps
        )

        if len(values) < 3:
            return metric

        # Normalize time to start from 0
        t = np.array(timestamps) - timestamps[0]
        t = t / (t.max() + 1e-10)  # Normalize to [0, 1]
        y = np.array(values)

        best_r2 = -np.inf
        best_model = None

        # Try different curve types
        models = {
            'exponential': self._fit_exponential,
            'power': self._fit_power,
            'logistic': self._fit_logistic,
            'linear': self._fit_linear
        }

        for model_name, fit_func in models.items():
            try:
                params, r2 = fit_func(t, y)
                if r2 > best_r2:
                    best_r2 = r2
                    best_model = model_name
                    metric.curve_type = model_name
                    metric.curve_params = params
                    metric.r_squared = r2
            except:
                continue

        # Calculate learning characteristics
        if best_model:
            metric.learning_rate = self._calculate_learning_rate(
                metric.curve_type, metric.curve_params
            )
            metric.asymptote = self._calculate_asymptote(
                metric.curve_type, metric.curve_params
            )
            metric.time_to_criterion = self._calculate_time_to_criterion(
                t, y, criterion=0.8
            )

        return metric

    def _fit_exponential(self, t: np.ndarray, y: np.ndarray) -> Tuple[Dict, float]:
        """Fit exponential learning curve: y = a * (1 - exp(-b * t))"""

        def exp_func(t, a, b):
            return a * (1 - np.exp(-b * t))

        try:
            # Initial guess
            a_init = y.max() * 1.2
            b_init = 3.0

            popt, _ = optimize.curve_fit(exp_func, t, y, p0=[a_init, b_init], maxfev=5000)

            # Calculate R²
            y_pred = exp_func(t, *popt)
            r2 = 1 - np.sum((y - y_pred)**2) / np.sum((y - y.mean())**2)

            params = {'a': popt[0], 'b': popt[1]}
            return params, r2
        except:
            return {}, -np.inf

    def _fit_power(self, t: np.ndarray, y: np.ndarray) -> Tuple[Dict, float]:
        """Fit power law learning curve: y = a * t^b"""

        # Avoid zero values for log transform
        t_safe = t + 0.001
        y_safe = y + 0.001

        try:
            # Log transform for linear regression
            log_t = np.log(t_safe)
            log_y = np.log(y_safe)

            slope, intercept, r_value, _, _ = stats.linregress(log_t, log_y)

            params = {'a': np.exp(intercept), 'b': slope}
            return params, r_value**2
        except:
            return {}, -np.inf

    def _fit_logistic(self, t: np.ndarray, y: np.ndarray) -> Tuple[Dict, float]:
        """Fit logistic learning curve: y = L / (1 + exp(-k*(t-t0)))"""

        def logistic_func(t, L, k, t0):
            return L / (1 + np.exp(-k * (t - t0)))

        try:
            # Initial guess
            L_init = y.max() * 1.2
            k_init = 10.0
            t0_init = 0.5

            popt, _ = optimize.curve_fit(logistic_func, t, y, p0=[L_init, k_init, t0_init], maxfev=5000)

            # Calculate R²
            y_pred = logistic_func(t, *popt)
            r2 = 1 - np.sum((y - y_pred)**2) / np.sum((y - y.mean())**2)

            params = {'L': popt[0], 'k': popt[1], 't0': popt[2]}
            return params, r2
        except:
            return {}, -np.inf

    def _fit_linear(self, t: np.ndarray, y: np.ndarray) -> Tuple[Dict, float]:
        """Fit linear learning curve: y = a * t + b"""

        slope, intercept, r_value, _, _ = stats.linregress(t, y)

        params = {'slope': slope, 'intercept': intercept}
        return params, r_value**2

    def _calculate_learning_rate(self, curve_type: str, params: Dict) -> float:
        """Calculate learning rate from curve parameters"""

        if curve_type == 'exponential':
            return params.get('b', 0.0)
        elif curve_type == 'power':
            return params.get('b', 0.0)
        elif curve_type == 'logistic':
            return params.get('k', 0.0)
        elif curve_type == 'linear':
            return params.get('slope', 0.0)
        return 0.0

    def _calculate_asymptote(self, curve_type: str, params: Dict) -> Optional[float]:
        """Calculate asymptotic performance level"""

        if curve_type == 'exponential':
            return params.get('a', None)
        elif curve_type == 'logistic':
            return params.get('L', None)
        return None

    def _calculate_time_to_criterion(self, t: np.ndarray, y: np.ndarray,
                                    criterion: float) -> Optional[float]:
        """Calculate time to reach performance criterion"""

        # Find first time performance exceeds criterion
        above_criterion = y >= criterion

        if np.any(above_criterion):
            first_index = np.argmax(above_criterion)
            return t[first_index]

        return None

    def _calculate_success_rate(self, events: pd.DataFrame) -> float:
        """Calculate success rate for a session"""

        from config.event_types import EventType
        successes = len(events[events['EventType'] == EventType.TASK_COMPLETED])
        total_attempts = successes + len(events[events['EventType'] == EventType.ERROR])

        if total_attempts > 0:
            return successes / total_attempts
        return 0.0

    def _calculate_completion_speed(self, events: pd.DataFrame) -> float:
        """Calculate average completion speed"""

        from config.event_types import EventType
        completions = events[events['EventType'] == EventType.TASK_COMPLETED]

        if len(completions) > 1:
            times = np.diff(completions['Timestamp'].values)
            # Return inverse for speed (higher is better)
            return 1.0 / (np.mean(times) + 1.0)
        return 0.0

    def _calculate_error_rate(self, events: pd.DataFrame) -> float:
        """Calculate error rate"""

        from config.event_types import EventType
        errors = len(events[events['EventType'] == EventType.ERROR])
        total_events = len(events)

        if total_events > 0:
            return errors / total_events
        return 0.0

    def _calculate_path_efficiency(self, events: pd.DataFrame) -> float:
        """Calculate path efficiency (placeholder)"""

        # Would need continuous data for actual calculation
        # Using simplified metric here
        if 'ControllerPosX' in events.columns:
            # Less variance = more efficient
            variance = np.var(events[['ControllerPosX', 'ControllerPosY', 'ControllerPosZ']].values)
            return 1.0 / (1.0 + variance)
        return 0.5

    def _calculate_memory_span(self, events: pd.DataFrame) -> float:
        """Calculate working memory span"""

        from config.event_types import EventType
        menu_checks = events[events['EventType'] == EventType.BUTTON_PRESS]

        if len(menu_checks) < 2:
            return 0.0

        # Count stations between checks
        spans = []
        for i in range(len(menu_checks) - 1):
            start_time = menu_checks.iloc[i]['Timestamp']
            end_time = menu_checks.iloc[i+1]['Timestamp']

            stations = events[
                (events['Timestamp'] > start_time) &
                (events['Timestamp'] < end_time) &
                (events['EventType'] == EventType.TASK_COMPLETED)
            ]

            spans.append(len(stations))

        return np.mean(spans) if spans else 0.0

    def _analyze_skill_transfer(self):
        """Analyze transfer of learning between different skills"""

        # Check for correlations between skill improvements
        skill_pairs = [
            (SkillDomain.MOTOR_CONTROL, SkillDomain.SPEED),
            (SkillDomain.SPATIAL_MEMORY, SkillDomain.EFFICIENCY),
            (SkillDomain.SEQUENCE_MEMORY, SkillDomain.ACCURACY),
            (SkillDomain.ERROR_CORRECTION, SkillDomain.SPEED)
        ]

        for source_skill, target_skill in skill_pairs:
            transfer = self._calculate_skill_transfer(source_skill, target_skill)
            if transfer:
                self.skill_transfers.append(transfer)

    def _calculate_skill_transfer(self, source: SkillDomain,
                                 target: SkillDomain) -> Optional[SkillTransfer]:
        """Calculate transfer between two skills"""

        # Map skills to metrics
        skill_to_metric = {
            SkillDomain.SPEED: 'completion_speed',
            SkillDomain.ACCURACY: 'success_rate',
            SkillDomain.EFFICIENCY: 'path_efficiency'
        }

        source_metric = skill_to_metric.get(source)
        target_metric = skill_to_metric.get(target)

        if not source_metric or not target_metric:
            return None

        if source_metric not in self.learning_metrics or target_metric not in self.learning_metrics:
            return None

        source_values = self.learning_metrics[source_metric].values
        target_values = self.learning_metrics[target_metric].values

        if len(source_values) < 3 or len(target_values) < 3:
            return None

        # Calculate correlation
        min_len = min(len(source_values), len(target_values))
        correlation, p_value = stats.pearsonr(
            source_values[:min_len],
            target_values[:min_len]
        )

        # Check for lagged correlation (skill transfer with delay)
        best_lag = 0
        best_correlation = correlation

        for lag in range(1, min(3, min_len-1)):
            if lag < len(source_values) and lag < len(target_values):
                lagged_corr, _ = stats.pearsonr(
                    source_values[:-lag],
                    target_values[lag:]
                )
                if abs(lagged_corr) > abs(best_correlation):
                    best_correlation = lagged_corr
                    best_lag = lag

        return SkillTransfer(
            source_skill=source,
            target_skill=target,
            transfer_coefficient=best_correlation,
            time_lag=float(best_lag),
            evidence_strength=1.0 - p_value if p_value < 0.05 else 0.0
        )

    def _identify_learning_phases(self) -> List[Tuple[str, LearningPhase]]:
        """Identify current learning phase for each skill"""

        phases = []

        for metric_name, metric in self.learning_metrics.items():
            if len(metric.values) < 2:
                continue

            # Determine phase based on recent performance
            recent_values = metric.values[-3:] if len(metric.values) >= 3 else metric.values

            # Check for mastery
            if np.mean(recent_values) > 0.85:
                phase = LearningPhase.MASTERY

            # Check for plateau
            elif len(recent_values) >= 3 and np.std(recent_values) < 0.05:
                phase = LearningPhase.PLATEAU

            # Check for rapid improvement
            elif len(recent_values) >= 2 and recent_values[-1] > recent_values[0] * 1.3:
                phase = LearningPhase.RAPID_IMPROVEMENT

            # Check for breakthrough
            elif (len(metric.values) >= 4 and
                  np.std(metric.values[-4:-1]) < 0.05 and
                  metric.values[-1] > np.mean(metric.values[-4:-1]) * 1.2):
                phase = LearningPhase.BREAKTHROUGH

            # Default to refinement
            else:
                phase = LearningPhase.REFINEMENT

            phases.append((metric_name, phase))

        return phases

    def _detect_plateaus(self) -> List[Dict[str, Any]]:
        """Detect plateau periods across all metrics"""

        plateaus = []

        for metric_name, metric in self.learning_metrics.items():
            if len(metric.values) < 4:
                continue

            # Look for periods of minimal change
            for i in range(len(metric.values) - 3):
                window = metric.values[i:i+4]

                if np.std(window) < 0.05 * np.mean(window):
                    plateaus.append({
                        'metric': metric_name,
                        'start_index': i,
                        'duration': 4,
                        'level': np.mean(window)
                    })

        return plateaus

    def _detect_breakthroughs(self) -> List[Dict[str, Any]]:
        """Detect breakthrough moments across all metrics"""

        breakthroughs = []

        for metric_name, metric in self.learning_metrics.items():
            if len(metric.values) < 3:
                continue

            for i in range(1, len(metric.values)):
                # Check for sudden improvement
                if metric.values[i] > metric.values[i-1] * 1.4:
                    breakthroughs.append({
                        'metric': metric_name,
                        'session_index': i,
                        'improvement': metric.values[i] / metric.values[i-1],
                        'absolute_gain': metric.values[i] - metric.values[i-1]
                    })

        return breakthroughs

    def _generate_summary(self, phases: List, plateaus: List, breakthroughs: List) -> Dict[str, Any]:
        """Generate comprehensive learning summary"""

        summary = {
            'overall_learning': {},
            'within_session_learning': {},
            'across_session_learning': {},
            'skill_transfer': {},
            'learning_phases': {},
            'key_findings': []
        }

        # Overall learning metrics
        if self.learning_metrics:
            improving_metrics = [m for m in self.learning_metrics.values() if m.shows_improvement]
            summary['overall_learning'] = {
                'metrics_tracked': len(self.learning_metrics),
                'metrics_improving': len(improving_metrics),
                'average_learning_rate': np.mean([m.learning_rate for m in self.learning_metrics.values()]),
                'best_fitting_curve': max(
                    self.learning_metrics.values(),
                    key=lambda m: m.r_squared
                ).curve_type if self.learning_metrics else None
            }

        # Within-session learning
        if self.session_learning:
            sessions_with_learning = [s for s in self.session_learning if s.shows_within_session_learning]
            summary['within_session_learning'] = {
                'sessions_analyzed': len(self.session_learning),
                'sessions_showing_learning': len(sessions_with_learning),
                'average_within_session_rate': np.mean([s.learning_rate for s in self.session_learning]),
                'total_breakthroughs': sum(len(s.breakthrough_points) for s in self.session_learning)
            }

        # Across-session learning
        if self.learning_metrics:
            summary['across_session_learning'] = {
                'primary_curve_type': max(
                    self.learning_metrics.values(),
                    key=lambda m: m.r_squared
                ).curve_type if self.learning_metrics else None,
                'time_to_proficiency': np.mean([
                    m.time_to_criterion for m in self.learning_metrics.values()
                    if m.time_to_criterion is not None
                ]) if any(m.time_to_criterion for m in self.learning_metrics.values()) else None,
                'plateau_count': len(plateaus),
                'breakthrough_count': len(breakthroughs)
            }

        # Skill transfer
        if self.skill_transfers:
            positive_transfers = [t for t in self.skill_transfers if t.shows_positive_transfer]
            summary['skill_transfer'] = {
                'transfer_pairs_analyzed': len(self.skill_transfers),
                'positive_transfer_found': len(positive_transfers),
                'strongest_transfer': max(
                    self.skill_transfers,
                    key=lambda t: abs(t.transfer_coefficient)
                ) if self.skill_transfers else None
            }

        # Current learning phases
        summary['learning_phases'] = {phase[0]: phase[1].value for phase in phases}

        # Generate key findings
        findings = []

        # Overall learning effectiveness
        if summary['overall_learning'].get('metrics_improving', 0) > 0:
            improvement_rate = (summary['overall_learning']['metrics_improving'] /
                              summary['overall_learning']['metrics_tracked'])
            findings.append(f"Learning evident in {improvement_rate:.1%} of tracked metrics")

        # Learning curve type
        if summary['across_session_learning'].get('primary_curve_type'):
            findings.append(f"Learning follows {summary['across_session_learning']['primary_curve_type']} curve")

        # Within-session learning
        if summary['within_session_learning'].get('sessions_showing_learning', 0) > 0:
            within_rate = (summary['within_session_learning']['sessions_showing_learning'] /
                          summary['within_session_learning']['sessions_analyzed'])
            findings.append(f"Within-session learning in {within_rate:.1%} of sessions")

        # Skill transfer
        if summary['skill_transfer'].get('positive_transfer_found', 0) > 0:
            findings.append(f"Positive skill transfer detected in {summary['skill_transfer']['positive_transfer_found']} skill pairs")

        # Plateaus and breakthroughs
        if len(plateaus) > 0:
            findings.append(f"Detected {len(plateaus)} learning plateaus")
        if len(breakthroughs) > 0:
            findings.append(f"Identified {len(breakthroughs)} breakthrough moments")

        summary['key_findings'] = findings

        return summary