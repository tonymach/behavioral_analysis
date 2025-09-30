"""
Scoring Analysis Module.
Analyzes multiplier-based scoring system and risk/reward behavior.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from scipy import stats

from core.data_structures import SequenceAttempt, SessionData


@dataclass
class ScoringStrategy:
    """Represents a user's scoring strategy."""
    strategy_type: str  # 'aggressive', 'conservative', 'balanced', 'erratic'
    avg_check_position: float  # Average position when checking (1-6)
    check_frequency: float  # Checks per sequence
    multiplier_achievement: float  # Average max multiplier reached
    risk_tolerance: float  # Willingness to continue without checking
    consistency: float  # Variance in behavior


class ScoringAnalyzer:
    """Analyze scoring patterns and strategies."""

    def __init__(self, sequences: List[SequenceAttempt]):
        """
        Initialize scoring analyzer.

        Args:
            sequences: List of sequence attempts to analyze
        """
        self.sequences = sequences
        self._scoring_strategy = None
        self._multiplier_stats = None

    def calculate_theoretical_max_score(self) -> int:
        """
        Calculate maximum possible score for all sequences.

        Returns:
            Total theoretical maximum score
        """
        # Each sequence can achieve max 21 points (1+2+3+4+5+6)
        return len(self.sequences) * 21

    def calculate_actual_total_score(self) -> int:
        """
        Calculate actual total score achieved.

        Returns:
            Total actual score
        """
        return sum(seq.total_score for seq in self.sequences)

    def calculate_scoring_efficiency(self) -> float:
        """
        Calculate overall scoring efficiency.

        Returns:
            Efficiency ratio (0-1)
        """
        theoretical_max = self.calculate_theoretical_max_score()
        if theoretical_max == 0:
            return 0

        actual_score = self.calculate_actual_total_score()
        return actual_score / theoretical_max

    def track_multiplier_progression(self) -> pd.DataFrame:
        """
        Track multiplier values across all sequences.

        Returns:
            DataFrame with multiplier progression data
        """
        progression_data = []

        for seq_idx, seq in enumerate(self.sequences):
            current_multiplier = 1
            last_check_position = 0

            for pos in range(1, 7):  # Positions 1-6
                # Check if this position was completed
                completion = next((c for c in seq.completions
                                 if c.sequence_position == pos), None)

                if completion:
                    # Did they check before this position?
                    if completion.checked_before:
                        current_multiplier = 1
                        last_check_position = pos

                    progression_data.append({
                        'sequence_num': seq_idx + 1,
                        'sequence_id': seq.sequence_id,
                        'position': pos,
                        'multiplier': current_multiplier,
                        'completed': True,
                        'success': completion.success,
                        'checked_before': completion.checked_before,
                        'stations_since_check': pos - last_check_position,
                        'potential_points': current_multiplier if completion.success else 0,
                        'actual_points': current_multiplier if completion.success else 0
                    })

                    # Update multiplier for next position
                    if completion.success and not completion.checked_before:
                        current_multiplier = min(current_multiplier + 1, 6)
                    elif completion.checked_before:
                        current_multiplier = 2  # Next one will be worth 2
                else:
                    # Position not completed
                    progression_data.append({
                        'sequence_num': seq_idx + 1,
                        'sequence_id': seq.sequence_id,
                        'position': pos,
                        'multiplier': current_multiplier,
                        'completed': False,
                        'success': False,
                        'checked_before': False,
                        'stations_since_check': pos - last_check_position,
                        'potential_points': 0,
                        'actual_points': 0
                    })

        return pd.DataFrame(progression_data)

    def analyze_risk_reward_behavior(self) -> Dict[str, float]:
        """
        Analyze risk-taking vs reward-seeking behavior.

        Returns:
            Dictionary of risk/reward metrics
        """
        risk_metrics = {
            'avg_streak_length': [],
            'max_streak_achieved': [],
            'check_timing': [],
            'points_left_on_table': [],
            'risky_attempts': 0,
            'safe_attempts': 0,
            'optimal_attempts': 0
        }

        for seq in self.sequences:
            # Streak analysis
            risk_metrics['avg_streak_length'].append(seq.max_streak)

            # Maximum multiplier achieved
            max_mult = 1
            current_mult = 1
            for c in seq.completions:
                if c.success and not c.checked_before:
                    current_mult = min(current_mult + 1, 6)
                    max_mult = max(max_mult, current_mult)
                elif c.checked_before:
                    current_mult = 1

            risk_metrics['max_streak_achieved'].append(max_mult)

            # When do they check? (early, middle, late, never)
            if seq.check_positions:
                avg_check_pos = np.mean(seq.check_positions)
                risk_metrics['check_timing'].append(avg_check_pos)

                if avg_check_pos <= 2:
                    risk_metrics['safe_attempts'] += 1
                elif avg_check_pos >= 4:
                    risk_metrics['risky_attempts'] += 1
                else:
                    risk_metrics['optimal_attempts'] += 1
            elif seq.num_completed == 6:
                risk_metrics['risky_attempts'] += 1
                risk_metrics['check_timing'].append(7)  # Never checked

            # Points left on table
            potential_score = 21  # Maximum possible
            actual_score = seq.total_score
            risk_metrics['points_left_on_table'].append(potential_score - actual_score)

        return {
            'avg_streak_length': np.mean(risk_metrics['avg_streak_length']) if risk_metrics['avg_streak_length'] else 0,
            'max_multiplier_reached': np.mean(risk_metrics['max_streak_achieved']) if risk_metrics['max_streak_achieved'] else 1,
            'avg_check_position': np.mean(risk_metrics['check_timing']) if risk_metrics['check_timing'] else 0,
            'points_forfeited_per_sequence': np.mean(risk_metrics['points_left_on_table']) if risk_metrics['points_left_on_table'] else 0,
            'risk_profile': self._calculate_risk_profile(
                risk_metrics['risky_attempts'],
                risk_metrics['safe_attempts'],
                risk_metrics['optimal_attempts']
            )
        }

    def identify_checking_strategies(self) -> ScoringStrategy:
        """
        Identify the user's checking strategy.

        Returns:
            ScoringStrategy object
        """
        if self._scoring_strategy is not None:
            return self._scoring_strategy

        check_patterns = []
        max_multipliers = []
        check_positions = []

        for seq in self.sequences:
            check_patterns.append(seq.num_checks)

            # Find max multiplier achieved
            max_mult = 1
            current_mult = 1
            for c in seq.completions:
                if c.success and not c.checked_before:
                    current_mult = min(current_mult + 1, 6)
                    max_mult = max(max_mult, current_mult)
                elif c.checked_before:
                    current_mult = 1
            max_multipliers.append(max_mult)

            if seq.check_positions:
                check_positions.extend(seq.check_positions)

        # Calculate metrics
        avg_checks = np.mean(check_patterns) if check_patterns else 0
        avg_check_position = np.mean(check_positions) if check_positions else 0
        avg_max_multiplier = np.mean(max_multipliers) if max_multipliers else 1

        # Determine strategy type
        strategy_type = self._determine_strategy_type(avg_checks, avg_check_position, avg_max_multiplier)

        # Calculate risk tolerance (0-1, higher = more risk tolerant)
        risk_tolerance = self._calculate_risk_tolerance(check_patterns, max_multipliers)

        # Calculate consistency (lower = more consistent)
        consistency = np.std(check_patterns) if len(check_patterns) > 1 else 0

        self._scoring_strategy = ScoringStrategy(
            strategy_type=strategy_type,
            avg_check_position=avg_check_position,
            check_frequency=avg_checks,
            multiplier_achievement=avg_max_multiplier,
            risk_tolerance=risk_tolerance,
            consistency=consistency
        )

        return self._scoring_strategy

    def get_multiplier_statistics(self) -> Dict[str, float]:
        """
        Calculate detailed multiplier statistics.

        Returns:
            Dictionary of multiplier stats
        """
        if self._multiplier_stats is not None:
            return self._multiplier_stats

        all_multipliers = []
        multiplier_distributions = {i: 0 for i in range(1, 7)}
        successful_high_multipliers = 0
        failed_high_multipliers = 0

        for seq in self.sequences:
            current_mult = 1
            for c in seq.completions:
                all_multipliers.append(current_mult)
                multiplier_distributions[current_mult] += 1

                # Track high multiplier outcomes
                if current_mult >= 4:
                    if c.success:
                        successful_high_multipliers += 1
                    else:
                        failed_high_multipliers += 1

                # Update multiplier
                if c.success and not c.checked_before:
                    current_mult = min(current_mult + 1, 6)
                elif c.checked_before:
                    current_mult = 1

        self._multiplier_stats = {
            'mean_multiplier': np.mean(all_multipliers) if all_multipliers else 1,
            'median_multiplier': np.median(all_multipliers) if all_multipliers else 1,
            'max_multiplier_reached': max(all_multipliers) if all_multipliers else 1,
            'multiplier_distribution': multiplier_distributions,
            'high_multiplier_success_rate': (
                successful_high_multipliers / (successful_high_multipliers + failed_high_multipliers)
                if (successful_high_multipliers + failed_high_multipliers) > 0 else 0
            ),
            'sequences_reaching_max': sum(1 for m in all_multipliers if m == 6) / len(self.sequences) if self.sequences else 0
        }

        return self._multiplier_stats

    def analyze_learning_progression(self) -> Dict[str, List]:
        """
        Analyze how scoring strategy evolves over time.

        Returns:
            Dictionary with learning metrics over time
        """
        learning_data = {
            'sequence_scores': [],
            'check_frequency': [],
            'max_multipliers': [],
            'efficiency': [],
            'risk_taking': []
        }

        window_size = min(5, len(self.sequences))  # Rolling window

        for i in range(len(self.sequences)):
            # Current sequence metrics
            seq = self.sequences[i]
            learning_data['sequence_scores'].append(seq.total_score)
            learning_data['check_frequency'].append(seq.num_checks)
            learning_data['efficiency'].append(seq.efficiency)

            # Max multiplier for this sequence
            max_mult = 1
            current_mult = 1
            for c in seq.completions:
                if c.success and not c.checked_before:
                    current_mult = min(current_mult + 1, 6)
                    max_mult = max(max_mult, current_mult)
                elif c.checked_before:
                    current_mult = 1
            learning_data['max_multipliers'].append(max_mult)

            # Risk taking (inversely related to checking)
            risk_score = 1.0 - (seq.num_checks / 6.0) if seq.num_completed > 0 else 0
            learning_data['risk_taking'].append(risk_score)

        # Calculate trends
        if len(self.sequences) > 3:
            from scipy.stats import linregress

            x = list(range(len(self.sequences)))
            score_trend = linregress(x, learning_data['sequence_scores']).slope
            risk_trend = linregress(x, learning_data['risk_taking']).slope
            efficiency_trend = linregress(x, learning_data['efficiency']).slope

            learning_data['score_trend'] = score_trend
            learning_data['risk_trend'] = risk_trend
            learning_data['efficiency_trend'] = efficiency_trend
            learning_data['is_learning'] = score_trend > 0 and efficiency_trend > 0
        else:
            learning_data['score_trend'] = 0
            learning_data['risk_trend'] = 0
            learning_data['efficiency_trend'] = 0
            learning_data['is_learning'] = False

        return learning_data

    def find_optimal_checking_points(self) -> List[int]:
        """
        Determine optimal positions to check sequence for maximum expected score.

        Returns:
            List of optimal checking positions (1-6)
        """
        # Analyze success rates at different positions
        position_success = {i: [] for i in range(1, 7)}

        for seq in self.sequences:
            for c in seq.completions:
                position_success[c.sequence_position].append(c.success)

        # Calculate success rates
        success_rates = {}
        for pos, successes in position_success.items():
            if successes:
                success_rates[pos] = np.mean(successes)
            else:
                success_rates[pos] = 0.5  # Default assumption

        # Dynamic programming to find optimal checking strategy
        # State: (position, last_check_position, current_multiplier)
        # Goal: Maximize expected score

        optimal_checks = []

        # Simple heuristic: check when expected value of continuing < expected value of checking
        cumulative_success = 1.0
        for pos in range(1, 7):
            cumulative_success *= success_rates.get(pos, 0.5)

            # Expected value of continuing without check
            ev_continue = cumulative_success * pos

            # Expected value of checking (reset to multiplier 1)
            ev_check = success_rates.get(pos, 0.5) * 1

            # If success probability drops below threshold, recommend checking
            if cumulative_success < 0.6 and pos < 6:  # Don't check on last position
                optimal_checks.append(pos)
                cumulative_success = 1.0  # Reset after check

        return optimal_checks if optimal_checks else [3]  # Default to middle check

    def _calculate_risk_profile(self, risky: int, safe: int, optimal: int) -> str:
        """Determine risk profile from attempt distributions."""
        total = risky + safe + optimal
        if total == 0:
            return 'unknown'

        if risky / total > 0.5:
            return 'risk_taker'
        elif safe / total > 0.5:
            return 'risk_averse'
        elif optimal / total > 0.5:
            return 'strategic'
        else:
            return 'mixed'

    def _determine_strategy_type(self, avg_checks: float, avg_check_pos: float,
                                avg_max_mult: float) -> str:
        """Determine the checking strategy type."""
        if avg_checks < 0.5:
            return 'aggressive'  # Rarely checks, goes for high multipliers
        elif avg_checks > 2:
            return 'conservative'  # Frequently checks, prioritizes accuracy
        elif avg_max_mult > 4 and avg_checks < 1.5:
            return 'balanced'  # Strategic checking with good results
        else:
            return 'erratic'  # Inconsistent pattern

    def _calculate_risk_tolerance(self, check_patterns: List[int],
                                 max_multipliers: List[int]) -> float:
        """Calculate risk tolerance score (0-1)."""
        if not check_patterns:
            return 0.5

        # Factors: low checks + high multipliers = high risk tolerance
        avg_checks = np.mean(check_patterns)
        avg_max_mult = np.mean(max_multipliers) if max_multipliers else 1

        # Normalize checks (inverse relationship)
        check_score = 1.0 - min(avg_checks / 6.0, 1.0)

        # Normalize multiplier achievement
        mult_score = (avg_max_mult - 1) / 5.0  # Scale 1-6 to 0-1

        # Combined risk tolerance
        return (check_score + mult_score) / 2.0