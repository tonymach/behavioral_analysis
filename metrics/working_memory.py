"""
Working Memory Capacity Analysis Module.
Tracks memory span, forgetting patterns, and sequence position effects.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

from config.constants import NUM_STATIONS, SEQUENCE_LENGTH
from config.event_types import EventType


@dataclass
class MemorySpan:
    """Data class for memory span measurement."""
    span_length: int
    start_time: float
    end_time: float
    duration: float
    stations_visited: List[int]
    errors_made: int
    sequence_position: int  # Where in the 6-digit sequence this span occurred


class WorkingMemoryAnalyzer:
    """Analyze working memory capacity from task performance."""

    def __init__(self, events_df: pd.DataFrame, continuous_df: pd.DataFrame):
        """
        Initialize working memory analyzer.

        Args:
            events_df: Event data
            continuous_df: Continuous tracking data
        """
        self.events = events_df
        self.continuous = continuous_df
        self._memory_spans = None
        self._sequence_analysis = None

    def calculate_memory_spans(self) -> List[MemorySpan]:
        """
        Calculate memory span between menu button checks.

        Returns:
            List of MemorySpan objects
        """
        if self._memory_spans is not None:
            return self._memory_spans

        memory_spans = []

        # Get menu button presses
        menu_checks = self._extract_menu_checks()

        if len(menu_checks) < 2:
            return []

        # Calculate spans between checks
        for i in range(len(menu_checks) - 1):
            start_event = menu_checks.iloc[i]
            end_event = menu_checks.iloc[i + 1]

            start_time = start_event['RelativeTime']
            end_time = end_event['RelativeTime']

            # Count stations completed between checks
            stations = self._count_stations_between(start_time, end_time)

            # Count errors in this span
            errors = self._count_errors_between(start_time, end_time)

            # Estimate sequence position
            sequence_position = self._estimate_sequence_position(start_time)

            span = MemorySpan(
                span_length=len(stations),
                start_time=start_time,
                end_time=end_time,
                duration=end_time - start_time,
                stations_visited=stations,
                errors_made=errors,
                sequence_position=sequence_position
            )

            memory_spans.append(span)

        self._memory_spans = memory_spans
        return memory_spans

    def analyze_sequence_positions(self) -> Dict:
        """
        Analyze performance by position in the 6-digit sequence.

        Returns:
            Dictionary with position-specific metrics
        """
        if self._sequence_analysis is not None:
            return self._sequence_analysis

        analysis = {
            'position_error_rates': {},
            'position_check_frequency': {},
            'position_durations': {},
            'serial_position_effect': None
        }

        # Group events by estimated sequence position
        for position in range(1, SEQUENCE_LENGTH + 1):
            position_events = self._get_events_at_position(position)

            if len(position_events) > 0:
                # Calculate error rate at this position
                errors = len(position_events[
                    position_events['Type'] == EventType.INCORRECT_PLACEMENT
                ])
                total = len(position_events[
                    position_events['Type'].isin([
                        EventType.CORRECT_PLACEMENT,
                        EventType.INCORRECT_PLACEMENT
                    ])
                ])

                analysis['position_error_rates'][position] = (
                    errors / total if total > 0 else 0
                )

                # Calculate menu check frequency
                checks = len(position_events[
                    position_events['Type'] == EventType.BUTTON_PRESS
                ])
                analysis['position_check_frequency'][position] = checks

        # Detect serial position effects
        error_rates = list(analysis['position_error_rates'].values())
        if len(error_rates) >= SEQUENCE_LENGTH:
            # Check for U-shaped curve (primacy and recency effects)
            beginning_errors = np.mean(error_rates[:2])
            middle_errors = np.mean(error_rates[2:4])
            end_errors = np.mean(error_rates[4:])

            if beginning_errors < middle_errors and end_errors < middle_errors:
                analysis['serial_position_effect'] = 'classic_u_shape'
            elif beginning_errors < middle_errors:
                analysis['serial_position_effect'] = 'primacy_only'
            elif end_errors < middle_errors:
                analysis['serial_position_effect'] = 'recency_only'
            else:
                analysis['serial_position_effect'] = 'no_effect'

        self._sequence_analysis = analysis
        return analysis

    def calculate_forgetting_curve(self) -> Dict:
        """
        Calculate forgetting patterns over time.

        Returns:
            Dictionary with forgetting curve metrics
        """
        memory_spans = self.calculate_memory_spans()

        if not memory_spans:
            return {}

        # Analyze how span length changes over time
        times = [span.start_time for span in memory_spans]
        span_lengths = [span.span_length for span in memory_spans]

        # Fit exponential decay model
        if len(times) > 3:
            # Simple linear approximation of decay
            correlation = np.corrcoef(times, span_lengths)[0, 1]

            forgetting_rate = -correlation if correlation < 0 else 0

            return {
                'average_span': np.mean(span_lengths),
                'initial_span': span_lengths[0] if span_lengths else 0,
                'final_span': span_lengths[-1] if span_lengths else 0,
                'forgetting_rate': forgetting_rate,
                'span_variance': np.var(span_lengths),
                'improvement': span_lengths[-1] - span_lengths[0] if len(span_lengths) > 1 else 0
            }

        return {
            'average_span': np.mean(span_lengths) if span_lengths else 0,
            'span_variance': np.var(span_lengths) if span_lengths else 0
        }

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

    def _extract_menu_checks(self) -> pd.DataFrame:
        """Extract menu button press events."""
        # Filter for button press events
        button_presses = self.events[self.events['Type'] == EventType.BUTTON_PRESS]

        menu_checks = []
        for _, event in button_presses.iterrows():
            # Check if this is a menu button press
            if isinstance(event['Data'], dict):
                if event['Data'].get('MenuButton', 0) > 0.5:
                    menu_checks.append(event)

        return pd.DataFrame(menu_checks)

    def _count_stations_between(self, start_time: float, end_time: float) -> List[int]:
        """Count stations visited between two time points."""
        window_events = self.events[
            (self.events['RelativeTime'] >= start_time) &
            (self.events['RelativeTime'] <= end_time)
        ]

        # Look for task completions or object placements
        placement_events = window_events[
            window_events['Type'].isin([
                EventType.CORRECT_PLACEMENT,
                EventType.OBJECT_MOVE_END
            ])
        ]

        stations = []
        for _, event in placement_events.iterrows():
            if isinstance(event['Data'], dict):
                station_id = event['Data'].get('station_id', len(stations))
                stations.append(station_id)

        return stations

    def _count_errors_between(self, start_time: float, end_time: float) -> int:
        """Count errors between two time points."""
        window_events = self.events[
            (self.events['RelativeTime'] >= start_time) &
            (self.events['RelativeTime'] <= end_time)
        ]

        return len(window_events[
            window_events['Type'] == EventType.INCORRECT_PLACEMENT
        ])

    def _estimate_sequence_position(self, time: float) -> int:
        """Estimate position in the 6-digit sequence based on time."""
        # Find the most recent task update
        task_updates = self.events[
            (self.events['Type'] == EventType.TASK_UPDATE) &
            (self.events['RelativeTime'] <= time)
        ]

        if len(task_updates) == 0:
            return 1

        last_task_time = task_updates.iloc[-1]['RelativeTime']

        # Count completions since last task
        completions = self.events[
            (self.events['RelativeTime'] >= last_task_time) &
            (self.events['RelativeTime'] <= time) &
            (self.events['Type'].isin([
                EventType.CORRECT_PLACEMENT,
                EventType.INCORRECT_PLACEMENT
            ]))
        ]

        position = len(completions) % SEQUENCE_LENGTH
        return max(1, min(position + 1, SEQUENCE_LENGTH))

    def _get_events_at_position(self, position: int) -> pd.DataFrame:
        """Get events occurring at a specific sequence position."""
        position_events = []

        for _, event in self.events.iterrows():
            est_position = self._estimate_sequence_position(event['RelativeTime'])
            if est_position == position:
                position_events.append(event)

        return pd.DataFrame(position_events)