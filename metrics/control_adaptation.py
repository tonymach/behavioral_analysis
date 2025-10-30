"""
Control Adaptation Analysis Module.
Analyzes user performance under direct vs inverted control schemes.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy import stats
from scipy.optimize import curve_fit

# Event type enumeration
class EventType:
    """Event type enumeration"""
    BIRD_SPAWN = 20
    CORRECT_PLACEMENT = 11
    INCORRECT_PLACEMENT = 12
    OBJECT_MOVE_START = 4
    OBJECT_MOVE = 5
    OBJECT_MOVE_END = 6

# Event type groups
CONTROL_EVENTS = [EventType.BIRD_SPAWN]
from core.data_structures import SequenceAttempt, StationCompletion


@dataclass
class ControlMetrics:
    """Metrics for a specific control type."""
    control_type: str  # 'direct' or 'inverted'
    total_attempts: int
    success_rate: float
    avg_completion_time: float
    avg_movement_efficiency: float
    error_rate: float
    recovery_time: float  # Time to succeed after error
    learning_rate: float  # Improvement over time


class ControlAdaptationAnalyzer:
    """Analyze adaptation to different control schemes."""

    def __init__(self, sequences: List[SequenceAttempt]):
        """
        Initialize control adaptation analyzer.

        Args:
            sequences: List of sequence attempts to analyze
        """
        self.sequences = sequences
        self._direct_metrics = None
        self._inverted_metrics = None
        self._adaptation_curve = None

    def analyze_direct_performance(self) -> ControlMetrics:
        """
        Analyze performance under direct control.

        Returns:
            ControlMetrics for direct control
        """
        if self._direct_metrics is not None:
            return self._direct_metrics

        direct_completions = self._get_completions_by_control('direct')

        if not direct_completions:
            self._direct_metrics = ControlMetrics(
                control_type='direct',
                total_attempts=0,
                success_rate=0,
                avg_completion_time=0,
                avg_movement_efficiency=0,
                error_rate=0,
                recovery_time=0,
                learning_rate=0
            )
            return self._direct_metrics

        self._direct_metrics = self._calculate_control_metrics('direct', direct_completions)
        return self._direct_metrics

    def analyze_inverted_performance(self) -> ControlMetrics:
        """
        Analyze performance under inverted control.

        Returns:
            ControlMetrics for inverted control
        """
        if self._inverted_metrics is not None:
            return self._inverted_metrics

        inverted_completions = self._get_completions_by_control('inverted')

        if not inverted_completions:
            self._inverted_metrics = ControlMetrics(
                control_type='inverted',
                total_attempts=0,
                success_rate=0,
                avg_completion_time=0,
                avg_movement_efficiency=0,
                error_rate=0,
                recovery_time=0,
                learning_rate=0
            )
            return self._inverted_metrics

        self._inverted_metrics = self._calculate_control_metrics('inverted', inverted_completions)
        return self._inverted_metrics

    def calculate_adaptation_rate(self) -> float:
        """
        Calculate the rate of adaptation from direct to inverted controls.

        Returns:
            Adaptation rate (0-1, where 1 is perfect adaptation)
        """
        direct = self.analyze_direct_performance()
        inverted = self.analyze_inverted_performance()

        if direct.success_rate == 0:
            return 0

        # Adaptation rate is the ratio of inverted to direct performance
        adaptation = inverted.success_rate / direct.success_rate

        # Cap at 1.0 (can't be better than perfect)
        return min(adaptation, 1.0)

    def identify_control_confusion_events(self) -> List[Dict]:
        """
        Identify events where user likely confused control schemes.

        Returns:
            List of confusion events with details
        """
        confusion_events = []

        for seq in self.sequences:
            prev_control = None
            for completion in seq.completions:
                current_control = completion.bird_spawn.control_type

                # Check for control switch
                if prev_control and prev_control != current_control:
                    # If error immediately after switch, likely confusion
                    if not completion.success:
                        confusion_events.append({
                            'sequence_id': seq.sequence_id,
                            'station_id': completion.station_id,
                            'position': completion.sequence_position,
                            'switched_from': prev_control,
                            'switched_to': current_control,
                            'time': completion.complete_time,
                            'movement_efficiency': completion.movement_efficiency,
                            'reaction_time': completion.reaction_time
                        })

                prev_control = current_control

        return confusion_events

    def get_adaptation_curve(self) -> Dict[str, List]:
        """
        Calculate adaptation curves over time for both control types.

        Returns:
            Dictionary with time series of performance metrics
        """
        if self._adaptation_curve is not None:
            return self._adaptation_curve

        direct_timeline = []
        inverted_timeline = []

        # Group completions by time windows
        for seq in self.sequences:
            for completion in seq.completions:
                if completion.complete_time is None:
                    continue

                data_point = {
                    'time': completion.complete_time,
                    'success': completion.success,
                    'efficiency': completion.movement_efficiency,
                    'duration': completion.total_time
                }

                if completion.bird_spawn.control_type == 'direct':
                    direct_timeline.append(data_point)
                else:
                    inverted_timeline.append(data_point)

        # Sort by time
        direct_timeline.sort(key=lambda x: x['time'])
        inverted_timeline.sort(key=lambda x: x['time'])

        # Calculate moving averages
        window_size = 5
        direct_curve = self._calculate_moving_average(direct_timeline, window_size)
        inverted_curve = self._calculate_moving_average(inverted_timeline, window_size)

        self._adaptation_curve = {
            'direct': direct_curve,
            'inverted': inverted_curve,
            'crossover_point': self._find_crossover_point(direct_curve, inverted_curve)
        }

        return self._adaptation_curve

    def analyze_first_exposure_impact(self) -> Dict[str, float]:
        """
        Analyze the impact of first exposure to inverted controls.

        Returns:
            Metrics about initial inverted control performance
        """
        first_inverted = None
        last_direct_before = None

        all_completions = []
        for seq in self.sequences:
            all_completions.extend([(seq, c) for c in seq.completions])

        # Sort by time
        all_completions.sort(key=lambda x: x[1].complete_time or 0)

        for seq, completion in all_completions:
            if completion.bird_spawn.control_type == 'inverted' and first_inverted is None:
                first_inverted = completion
                break
            elif completion.bird_spawn.control_type == 'direct':
                last_direct_before = completion

        if not first_inverted or not last_direct_before:
            return {
                'performance_drop': 0,
                'efficiency_drop': 0,
                'time_increase': 0,
                'recovery_attempts': 0
            }

        # Calculate performance drop
        performance_drop = 1.0 if not first_inverted.success else 0.0

        # Calculate efficiency drop
        efficiency_drop = (last_direct_before.movement_efficiency -
                          first_inverted.movement_efficiency)

        # Calculate time increase
        time_increase = 0
        if first_inverted.total_time and last_direct_before.total_time:
            time_increase = (first_inverted.total_time - last_direct_before.total_time) / last_direct_before.total_time

        # Count attempts until successful inverted
        recovery_attempts = 0
        found_success = False
        for seq, completion in all_completions:
            if completion.complete_time and completion.complete_time > first_inverted.complete_time:
                if completion.bird_spawn.control_type == 'inverted':
                    recovery_attempts += 1
                    if completion.success:
                        found_success = True
                        break

        return {
            'performance_drop': performance_drop,
            'efficiency_drop': efficiency_drop,
            'time_increase': time_increase,
            'recovery_attempts': recovery_attempts
        }

    def get_control_switching_cost(self) -> Dict[str, float]:
        """
        Calculate the cost of switching between control types.

        Returns:
            Metrics about control switching impact
        """
        switch_events = []

        for seq in self.sequences:
            prev_control = None
            prev_performance = None

            for completion in seq.completions:
                current_control = completion.bird_spawn.control_type

                if prev_control and prev_control != current_control:
                    # This is a switch
                    switch_events.append({
                        'from': prev_control,
                        'to': current_control,
                        'success_before': prev_performance,
                        'success_after': completion.success,
                        'time_after': completion.total_time,
                        'efficiency_after': completion.movement_efficiency
                    })

                prev_control = current_control
                prev_performance = completion.success

        if not switch_events:
            return {
                'switch_count': 0,
                'avg_success_drop': 0,
                'avg_time_increase': 0,
                'direct_to_inverted_cost': 0,
                'inverted_to_direct_cost': 0
            }

        # Calculate costs for different switch types
        d_to_i = [s for s in switch_events if s['from'] == 'direct' and s['to'] == 'inverted']
        i_to_d = [s for s in switch_events if s['from'] == 'inverted' and s['to'] == 'direct']

        return {
            'switch_count': len(switch_events),
            'avg_success_drop': np.mean([not s['success_after'] for s in switch_events]),
            'avg_time_increase': np.mean([s['time_after'] for s in switch_events if s['time_after']]),
            'direct_to_inverted_cost': np.mean([not s['success_after'] for s in d_to_i]) if d_to_i else 0,
            'inverted_to_direct_cost': np.mean([not s['success_after'] for s in i_to_d]) if i_to_d else 0
        }

    def _get_completions_by_control(self, control_type: str) -> List[StationCompletion]:
        """Get all completions for a specific control type."""
        completions = []
        for seq in self.sequences:
            for completion in seq.completions:
                if completion.bird_spawn.control_type == control_type:
                    completions.append(completion)
        return completions

    def _calculate_control_metrics(self, control_type: str,
                                  completions: List[StationCompletion]) -> ControlMetrics:
        """Calculate metrics for a specific control type."""
        if not completions:
            return ControlMetrics(
                control_type=control_type,
                total_attempts=0,
                success_rate=0,
                avg_completion_time=0,
                avg_movement_efficiency=0,
                error_rate=0,
                recovery_time=0,
                learning_rate=0
            )

        # Basic metrics
        total_attempts = len(completions)
        successes = [c for c in completions if c.success]
        success_rate = len(successes) / total_attempts

        # Timing metrics
        completion_times = [c.total_time for c in completions if c.total_time]
        avg_completion_time = np.mean(completion_times) if completion_times else 0

        # Efficiency metrics
        efficiencies = [c.movement_efficiency for c in completions]
        avg_movement_efficiency = np.mean(efficiencies)

        # Error metrics
        errors = [c for c in completions if not c.success]
        error_rate = len(errors) / total_attempts

        # Recovery time (time between error and next success)
        recovery_times = []
        for i, completion in enumerate(completions):
            if not completion.success:
                # Find next success
                for j in range(i + 1, len(completions)):
                    if completions[j].success:
                        if completion.complete_time and completions[j].complete_time:
                            recovery_times.append(
                                completions[j].complete_time - completion.complete_time
                            )
                        break

        avg_recovery_time = np.mean(recovery_times) if recovery_times else 0

        # Learning rate (improvement over time)
        learning_rate = self._calculate_learning_rate(completions)

        return ControlMetrics(
            control_type=control_type,
            total_attempts=total_attempts,
            success_rate=success_rate,
            avg_completion_time=avg_completion_time,
            avg_movement_efficiency=avg_movement_efficiency,
            error_rate=error_rate,
            recovery_time=avg_recovery_time,
            learning_rate=learning_rate
        )

    def _calculate_learning_rate(self, completions: List[StationCompletion]) -> float:
        """Calculate the rate of improvement over time."""
        if len(completions) < 3:
            return 0

        # Create time series of success
        times = []
        successes = []

        for c in completions:
            if c.complete_time is not None:
                times.append(c.complete_time)
                successes.append(1.0 if c.success else 0.0)

        if len(times) < 3:
            return 0

        # Fit linear regression to see trend
        try:
            slope, intercept = np.polyfit(times, successes, 1)
            return slope  # Positive slope = improvement
        except:
            return 0

    def _calculate_moving_average(self, timeline: List[Dict], window: int) -> Dict:
        """Calculate moving average of metrics."""
        if len(timeline) < window:
            return {'times': [], 'success_rate': [], 'efficiency': []}

        times = []
        success_rates = []
        efficiencies = []

        for i in range(window - 1, len(timeline)):
            window_data = timeline[i - window + 1:i + 1]
            times.append(window_data[-1]['time'])
            success_rates.append(np.mean([d['success'] for d in window_data]))
            efficiencies.append(np.mean([d['efficiency'] for d in window_data]))

        return {
            'times': times,
            'success_rate': success_rates,
            'efficiency': efficiencies
        }

    def _find_crossover_point(self, direct_curve: Dict, inverted_curve: Dict) -> Optional[float]:
        """Find when inverted performance matches direct performance."""
        if not direct_curve['times'] or not inverted_curve['times']:
            return None

        # Find overlapping time range
        min_time = max(min(direct_curve['times']), min(inverted_curve['times']))
        max_time = min(max(direct_curve['times']), max(inverted_curve['times']))

        # Interpolate curves
        from scipy.interpolate import interp1d

        try:
            direct_interp = interp1d(direct_curve['times'], direct_curve['success_rate'],
                                    bounds_error=False, fill_value='extrapolate')
            inverted_interp = interp1d(inverted_curve['times'], inverted_curve['success_rate'],
                                      bounds_error=False, fill_value='extrapolate')

            # Find crossover
            test_times = np.linspace(min_time, max_time, 100)
            direct_values = direct_interp(test_times)
            inverted_values = inverted_interp(test_times)

            # Find where inverted exceeds direct
            crossovers = test_times[inverted_values >= direct_values]
            if len(crossovers) > 0:
                return crossovers[0]
        except:
            pass

        return None