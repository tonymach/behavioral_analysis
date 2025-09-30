"""
Core data structures for sequence-based AR memory game.
Defines the fundamental objects for tracking game state and performance.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple
from datetime import datetime
import numpy as np


@dataclass
class BirdSpawn:
    """Information about birds spawned at a station."""
    station_id: int  # 1-6
    bird_count: int  # 1-3
    bird_colors: List[str]  # Colors of spawned birds
    bath_color: Optional[str]  # Bath color (for multi-bird scenarios)
    bath_shape: str  # 'circle' or 'square'
    control_type: str  # 'direct' or 'inverted'
    spawn_time: float  # Relative time of spawn


@dataclass
class StationCompletion:
    """Represents a single station completion attempt."""
    station_id: int  # Which station (1-6)
    sequence_position: int  # Position in sequence (1-6)
    bird_spawn: BirdSpawn  # Bird spawn details

    # Timing
    start_time: float  # When user arrived at station
    grab_time: Optional[float]  # When user grabbed bird
    complete_time: Optional[float]  # When placement completed

    # Performance
    success: bool  # Correct placement?
    bird_selected: Optional[str]  # Which bird color was moved
    target_nest: Optional[str]  # Which nest was targeted

    # Movement metrics
    movement_duration: float  # Time from grab to release
    movement_distance: float  # Total path distance
    movement_efficiency: float  # Direct path vs actual path

    # Context
    checked_before: bool  # Did user check sequence before this station?
    errors_before: int  # Number of errors before reaching this station

    @property
    def reaction_time(self) -> Optional[float]:
        """Time from arrival to first action."""
        if self.grab_time and self.start_time:
            return self.grab_time - self.start_time
        return None

    @property
    def total_time(self) -> Optional[float]:
        """Total time at station."""
        if self.complete_time and self.start_time:
            return self.complete_time - self.start_time
        return None


@dataclass
class SequenceAttempt:
    """Represents a complete 6-digit sequence attempt."""
    sequence_id: str  # Unique identifier
    digits: List[int]  # The 6 digits shown (each 1-6, maps to stations)

    # Timing
    button_press_time: float  # When red button pressed
    sequence_show_time: float  # When digits appeared
    sequence_hide_time: float  # When digits disappeared
    start_execution_time: Optional[float]  # First movement after sequence
    end_time: Optional[float]  # Last completion or timeout

    # Completions
    completions: List[StationCompletion] = field(default_factory=list)

    # Checking behavior
    check_times: List[float] = field(default_factory=list)  # When user checked sequence
    check_positions: List[int] = field(default_factory=list)  # Which position they were at

    # Scoring
    score_changes: List[Dict] = field(default_factory=list)  # Score events
    multiplier_changes: List[Dict] = field(default_factory=list)  # Multiplier events

    @property
    def memory_duration(self) -> float:
        """How long sequence was visible."""
        return self.sequence_hide_time - self.sequence_show_time

    @property
    def num_completed(self) -> int:
        """Number of stations completed."""
        return len(self.completions)

    @property
    def num_correct(self) -> int:
        """Number of correct placements."""
        return sum(1 for c in self.completions if c.success)

    @property
    def num_checks(self) -> int:
        """Number of times sequence was checked."""
        return len(self.check_times)

    @property
    def max_streak(self) -> int:
        """Longest streak without checking."""
        if not self.completions:
            return 0

        streak = 0
        max_streak = 0

        for completion in self.completions:
            if not completion.checked_before:
                streak += 1
                max_streak = max(max_streak, streak)
            else:
                streak = 0

        return max_streak

    @property
    def total_score(self) -> int:
        """Calculate total score for this sequence."""
        if not self.score_changes:
            return 0

        # Get the final score after this sequence
        last_score = self.score_changes[-1].get('NewScore', 0)
        first_score = self.score_changes[0].get('PreviousScore', 0)
        return last_score - first_score

    @property
    def theoretical_max_score(self) -> int:
        """Maximum possible score (21 for perfect run)."""
        return sum(range(1, 7))  # 1+2+3+4+5+6 = 21

    @property
    def efficiency(self) -> float:
        """Score efficiency (actual/maximum)."""
        if self.theoretical_max_score == 0:
            return 0
        return self.total_score / self.theoretical_max_score

    def get_control_performance(self) -> Dict[str, Dict]:
        """Analyze performance by control type."""
        direct_completions = [c for c in self.completions if c.bird_spawn.control_type == 'direct']
        inverted_completions = [c for c in self.completions if c.bird_spawn.control_type == 'inverted']

        return {
            'direct': {
                'count': len(direct_completions),
                'success_rate': np.mean([c.success for c in direct_completions]) if direct_completions else 0,
                'avg_time': np.mean([c.total_time for c in direct_completions if c.total_time]) if direct_completions else 0,
                'avg_efficiency': np.mean([c.movement_efficiency for c in direct_completions]) if direct_completions else 0
            },
            'inverted': {
                'count': len(inverted_completions),
                'success_rate': np.mean([c.success for c in inverted_completions]) if inverted_completions else 0,
                'avg_time': np.mean([c.total_time for c in inverted_completions if c.total_time]) if inverted_completions else 0,
                'avg_efficiency': np.mean([c.movement_efficiency for c in inverted_completions]) if inverted_completions else 0
            }
        }

    def get_position_performance(self) -> Dict[int, Dict]:
        """Analyze performance by sequence position."""
        performance = {}

        for pos in range(1, 7):
            pos_completions = [c for c in self.completions if c.sequence_position == pos]

            if pos_completions:
                performance[pos] = {
                    'completed': len(pos_completions) > 0,
                    'success': pos_completions[0].success if pos_completions else False,
                    'time': pos_completions[0].total_time if pos_completions else None,
                    'checked_before': pos_completions[0].checked_before if pos_completions else False
                }
            else:
                performance[pos] = {
                    'completed': False,
                    'success': False,
                    'time': None,
                    'checked_before': False
                }

        return performance


@dataclass
class SessionData:
    """Complete data for a game session."""
    participant_id: str
    session_id: str
    start_time: datetime
    duration: float  # Total session duration in seconds

    # All sequence attempts
    sequences: List[SequenceAttempt] = field(default_factory=list)

    # Global metrics
    total_score: int = 0
    total_checks: int = 0
    total_correct: int = 0
    total_attempts: int = 0

    @property
    def num_sequences(self) -> int:
        """Number of sequences attempted."""
        return len(self.sequences)

    @property
    def avg_sequence_score(self) -> float:
        """Average score per sequence."""
        if not self.sequences:
            return 0
        return np.mean([s.total_score for s in self.sequences])

    @property
    def check_rate(self) -> float:
        """Average checks per sequence."""
        if not self.sequences:
            return 0
        return np.mean([s.num_checks for s in self.sequences])

    @property
    def completion_rate(self) -> float:
        """Proportion of stations completed across all sequences."""
        if not self.sequences:
            return 0

        total_possible = len(self.sequences) * 6
        total_completed = sum(s.num_completed for s in self.sequences)

        return total_completed / total_possible if total_possible > 0 else 0

    def get_learning_curve(self) -> Dict[str, List]:
        """Track performance improvement over time."""
        return {
            'sequence_scores': [s.total_score for s in self.sequences],
            'completion_rates': [s.num_completed / 6 for s in self.sequences],
            'check_counts': [s.num_checks for s in self.sequences],
            'efficiency': [s.efficiency for s in self.sequences],
            'accuracy': [s.num_correct / s.num_completed if s.num_completed > 0 else 0
                        for s in self.sequences]
        }