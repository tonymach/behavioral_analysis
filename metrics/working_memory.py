"""
Working Memory Capacity Analysis Module.
Updated for 6-digit sequence memory game with checking behavior analysis.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from scipy import stats

import config

# Event type enumeration
class EventType:
    """Event type enumeration"""
    TASK_COMPLETED = 10
    ERROR = 12

# Event type groups
SEQUENCE_EVENTS = []
from core.data_structures import SequenceAttempt, StationCompletion
from core.sequence_tracker import SequenceTracker


@dataclass
class MemorySpan:
    """Data class for memory span measurement between sequence checks."""
    span_length: int  # Number of digits remembered without checking
    start_position: int  # Position in sequence where span started (1-6)
    end_position: int  # Position where span ended (check or completion)
    duration: float  # Time duration of the span
    stations_completed: List[int]  # Which stations were completed
    success_rate: float  # Accuracy during this span
    checked_after: bool  # Whether user checked after this span


class WorkingMemoryAnalyzer:
    """Analyze working memory capacity in 6-digit sequence recall."""

    def __init__(self, sequences: List[SequenceAttempt]):
        """
        Initialize working memory analyzer.

        Args:
            sequences: List of sequence attempts to analyze
        """
        self.sequences = sequences
        self._memory_spans = None
        self._position_analysis = None
        self._decay_analysis = None

    def calculate_memory_spans(self) -> List[MemorySpan]:
        """
        Calculate memory spans between sequence checks.

        Returns:
            List of MemorySpan objects representing check-free periods
        """
        if self._memory_spans is not None:
            return self._memory_spans

        memory_spans = []

        for seq in self.sequences:
            # Track spans within each sequence
            current_span_start = 0
            stations_in_span = []

            for i, completion in enumerate(seq.completions):
                position = completion.sequence_position
                stations_in_span.append(completion.station_id)

                # Check if this completion triggered a check or is the last
                if completion.checked_before or i == len(seq.completions) - 1:
                    # End of span
                    if stations_in_span:
                        # Calculate span metrics
                        successes = [c.success for c in seq.completions[current_span_start:i+1]]
                        success_rate = np.mean(successes) if successes else 0

                        span = MemorySpan(
                            span_length=len(stations_in_span),
                            start_position=current_span_start + 1,
                            end_position=position,
                            duration=completion.complete_time - seq.completions[current_span_start].start_time if current_span_start < len(seq.completions) else 0,
                            stations_completed=stations_in_span.copy(),
                            success_rate=success_rate,
                            checked_after=completion.checked_before
                        )
                        memory_spans.append(span)

                    # Start new span
                    current_span_start = i + 1
                    stations_in_span = []

        self._memory_spans = memory_spans
        return memory_spans

    def analyze_sequence_positions(self) -> Dict:
        """
        Analyze performance by position in the 6-digit sequence.

        Returns:
            Dictionary with position-specific metrics
        """
        if self._position_analysis is not None:
            return self._position_analysis

        position_metrics = {i: {'error_rate': [], 'check_rate': [], 'completion_time': [],
                               'attempts': 0, 'successes': 0}
                          for i in range(1, 7)}

        for seq in self.sequences:
            # Track which positions were checked before
            check_positions = set()
            for i, completion in enumerate(seq.completions):
                if completion.checked_before:
                    check_positions.add(completion.sequence_position)

            # Analyze each completion
            for completion in seq.completions:
                pos = completion.sequence_position
                if 1 <= pos <= 6:
                    position_metrics[pos]['attempts'] += 1
                    if completion.success:
                        position_metrics[pos]['successes'] += 1
                    if completion.total_time:
                        position_metrics[pos]['completion_time'].append(completion.total_time)
                    position_metrics[pos]['error_rate'].append(not completion.success)
                    position_metrics[pos]['check_rate'].append(completion.checked_before)

        # Calculate aggregated metrics
        analysis = {
            'position_error_rates': {},
            'position_check_frequency': {},
            'position_avg_times': {},
            'position_success_rates': {},
            'serial_position_effect': None
        }

        for pos in range(1, 7):
            metrics = position_metrics[pos]
            if metrics['attempts'] > 0:
                analysis['position_error_rates'][pos] = 1 - (metrics['successes'] / metrics['attempts'])
                analysis['position_success_rates'][pos] = metrics['successes'] / metrics['attempts']
                analysis['position_check_frequency'][pos] = np.mean(metrics['check_rate']) if metrics['check_rate'] else 0
                analysis['position_avg_times'][pos] = np.mean(metrics['completion_time']) if metrics['completion_time'] else 0

        # Detect serial position effects (primacy and recency)
        error_rates = [analysis['position_error_rates'].get(i, 0) for i in range(1, 7)]
        if len(error_rates) == 6:
            # Check for U-shaped curve
            beginning_errors = np.mean(error_rates[:2])  # Positions 1-2
            middle_errors = np.mean(error_rates[2:4])    # Positions 3-4
            end_errors = np.mean(error_rates[4:])        # Positions 5-6

            if beginning_errors < middle_errors and end_errors < middle_errors:
                analysis['serial_position_effect'] = 'classic_u_shape'
            elif beginning_errors < middle_errors:
                analysis['serial_position_effect'] = 'primacy_only'
            elif end_errors < middle_errors:
                analysis['serial_position_effect'] = 'recency_only'
            else:
                analysis['serial_position_effect'] = 'flat'

        self._position_analysis = analysis
        return analysis

    def calculate_decay_patterns(self) -> Dict:
        """
        Analyze memory decay patterns within sequences.

        Returns:
            Dictionary with decay metrics
        """
        if self._decay_analysis is not None:
            return self._decay_analysis

        decay_metrics = {
            'position_decay': [],  # Performance decay by position
            'time_decay': [],      # Decay over time since viewing
            'check_impact': []     # Impact of checking on subsequent performance
        }

        for seq in self.sequences:
            # Calculate performance decay across positions
            if seq.completions:
                # Group by whether checked or not
                no_check_streak = []
                current_streak = []

                for completion in seq.completions:
                    if not completion.checked_before:
                        current_streak.append(completion.success)
                    else:
                        if current_streak:
                            no_check_streak.append(current_streak)
                        current_streak = [completion.success]

                if current_streak:
                    no_check_streak.append(current_streak)

                # Analyze decay within streaks
                for streak in no_check_streak:
                    if len(streak) > 1:
                        # Calculate decay rate
                        positions = list(range(len(streak)))
                        successes = [1 if s else 0 for s in streak]
                        if len(positions) > 1:
                            # Fit linear trend to see if performance decays
                            slope, _ = np.polyfit(positions, successes, 1)
                            decay_metrics['position_decay'].append(slope)

            # Analyze time-based decay
            time_since_viewing = seq.sequence_hide_time
            for completion in seq.completions:
                if completion.start_time:
                    time_elapsed = completion.start_time - time_since_viewing
                    decay_metrics['time_decay'].append({
                        'time_elapsed': time_elapsed,
                        'success': completion.success,
                        'position': completion.sequence_position
                    })

            # Analyze check impact
            for i, completion in enumerate(seq.completions):
                if completion.checked_before and i < len(seq.completions) - 1:
                    # Look at performance after checking
                    next_completion = seq.completions[i + 1]
                    decay_metrics['check_impact'].append({
                        'before_check': completion.success,
                        'after_check': next_completion.success,
                        'improvement': next_completion.success and not completion.success
                    })

        # Calculate summary statistics
        analysis = {
            'avg_position_decay': np.mean(decay_metrics['position_decay']) if decay_metrics['position_decay'] else 0,
            'memory_resilience': sum(1 for d in decay_metrics['position_decay'] if d >= 0) / len(decay_metrics['position_decay']) if decay_metrics['position_decay'] else 0,
            'check_benefit': np.mean([d['improvement'] for d in decay_metrics['check_impact']]) if decay_metrics['check_impact'] else 0,
            'decay_type': self._classify_decay_pattern(decay_metrics)
        }

        self._decay_analysis = analysis
        return analysis

    def identify_chunking_patterns(self) -> Dict:
        """
        Identify if participant is chunking the sequence.

        Returns:
            Dictionary with chunking analysis
        """
        memory_spans = self.calculate_memory_spans()

        if not memory_spans:
            return {}

        span_lengths = [span.span_length for span in memory_spans]

        # Look for consistent chunk sizes (e.g., always 2-2-2 or 3-3)
        chunk_patterns = {
            '2-2-2': 0,  # Pairs
            '3-3': 0,    # Triplets
            '2-4': 0,    # Mixed
            '4-2': 0,    # Mixed reverse
            'variable': 0
        }

        # Analyze consecutive spans
        for i in range(len(span_lengths) - 1):
            pattern = f"{span_lengths[i]}-{span_lengths[i+1]}"

            if pattern == "2-2":
                chunk_patterns['2-2-2'] += 1
            elif pattern == "3-3":
                chunk_patterns['3-3'] += 1
            elif pattern == "2-4":
                chunk_patterns['2-4'] += 1
            elif pattern == "4-2":
                chunk_patterns['4-2'] += 1
            else:
                chunk_patterns['variable'] += 1

        # Determine dominant pattern
        if chunk_patterns:
            dominant_pattern = max(chunk_patterns, key=chunk_patterns.get)
            consistency = chunk_patterns[dominant_pattern] / sum(chunk_patterns.values())
        else:
            dominant_pattern = 'none'
            consistency = 0

        return {
            'chunk_patterns': chunk_patterns,
            'dominant_pattern': dominant_pattern,
            'chunking_consistency': consistency,
            'uses_chunking': consistency > 0.5
        }

    def calculate_neuroplasticity_indicators(self, session_metrics: List[Dict]) -> Dict:
        """
        Calculate neuroplasticity indicators across sessions.

        Args:
            session_metrics: List of session-level memory metrics

        Returns:
            Dictionary with neuroplasticity indicators
        """
        if not session_metrics:
            return {}

        # Extract spans across sessions
        session_numbers = [m['session_num'] for m in session_metrics]
        avg_spans = [m['average_span'] for m in session_metrics]
        max_spans = [m['max_span'] for m in session_metrics if 'max_span' in m]

        # Calculate growth trajectory
        if len(session_numbers) > 2:
            # Fit linear trend
            z = np.polyfit(session_numbers, avg_spans, 1)
            growth_rate = z[0]  # Slope = span increase per session

            # Identify plateaus (sessions with minimal change)
            plateaus = []
            for i in range(1, len(avg_spans)):
                if abs(avg_spans[i] - avg_spans[i-1]) < 0.1:
                    plateaus.append(session_numbers[i])

            # Identify breakthroughs (sudden improvements)
            breakthroughs = []
            for i in range(1, len(avg_spans)):
                if avg_spans[i] - avg_spans[i-1] > 1.0:
                    breakthroughs.append(session_numbers[i])

            return {
                'growth_rate': growth_rate,
                'total_improvement': avg_spans[-1] - avg_spans[0],
                'plateau_sessions': plateaus,
                'breakthrough_sessions': breakthroughs,
                'consistency': 1 - np.std(avg_spans) / np.mean(avg_spans) if np.mean(avg_spans) > 0 else 0,
                'peak_performance': max(avg_spans) if avg_spans else 0
            }

        return {
            'growth_rate': 0,
            'total_improvement': 0
        }

    def calculate_effective_memory_span(self) -> float:
        """
        Calculate the effective working memory span.

        Returns:
            Average number of items remembered without checking
        """
        spans = self.calculate_memory_spans()
        if not spans:
            return 0

        # Weight spans by success rate
        weighted_spans = []
        for span in spans:
            weighted_span = span.span_length * span.success_rate
            weighted_spans.append(weighted_span)

        return np.mean(weighted_spans) if weighted_spans else 0

    def analyze_checking_strategy_impact(self) -> Dict:
        """
        Analyze how checking strategy affects memory performance.

        Returns:
            Dictionary with checking strategy metrics
        """
        check_strategies = {
            'never_check': {'sequences': [], 'performance': []},
            'early_check': {'sequences': [], 'performance': []},
            'middle_check': {'sequences': [], 'performance': []},
            'late_check': {'sequences': [], 'performance': []},
            'frequent_check': {'sequences': [], 'performance': []}
        }

        for seq in self.sequences:
            if seq.num_checks == 0:
                strategy = 'never_check'
            elif seq.num_checks >= 3:
                strategy = 'frequent_check'
            elif seq.check_positions:
                avg_pos = np.mean(seq.check_positions)
                if avg_pos <= 2:
                    strategy = 'early_check'
                elif avg_pos >= 5:
                    strategy = 'late_check'
                else:
                    strategy = 'middle_check'
            else:
                continue

            check_strategies[strategy]['sequences'].append(seq.sequence_id)
            check_strategies[strategy]['performance'].append(seq.efficiency)

        # Calculate strategy effectiveness
        strategy_analysis = {}
        for strategy, data in check_strategies.items():
            if data['performance']:
                strategy_analysis[strategy] = {
                    'count': len(data['sequences']),
                    'avg_performance': np.mean(data['performance']),
                    'consistency': 1 - np.std(data['performance']) if len(data['performance']) > 1 else 1
                }

        return strategy_analysis

    def _classify_decay_pattern(self, decay_metrics: Dict) -> str:
        """Classify the type of memory decay pattern."""
        if not decay_metrics['position_decay']:
            return 'insufficient_data'

        avg_decay = np.mean(decay_metrics['position_decay'])

        if avg_decay < -0.1:
            return 'rapid_decay'
        elif avg_decay < 0:
            return 'gradual_decay'
        elif avg_decay > 0.1:
            return 'improvement'
        else:
            return 'stable'