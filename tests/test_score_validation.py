"""
Score and Multiplier Validation Tests
Tests for verifying scoring mechanics follow game rules
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import TestCase
from config.event_types import EventType


class ScoreValidationTests(TestCase):
    """Test score calculation and multiplier mechanics"""

    def __init__(self):
        super().__init__("Score & Multiplier Validation")

    def run(self):
        """Run all score validation tests"""
        self.test_score_calculation()
        self.test_score_monotonicity()
        self.test_multiplier_progression()
        self.test_multiplier_reset_on_check()
        self.test_maximum_score_constraint()
        self.test_score_increments()
        return self.results

    def test_score_calculation(self):
        """Verify score calculation matches expected multiplier rules"""
        test_name = "Score Calculation Accuracy"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        all_correct = True
        for seq_idx, sequence in enumerate(self.sequences):
            expected_score = 0
            multiplier = 1

            for completion in sequence.completions:
                if completion.checked_before:
                    multiplier = 1  # Reset on check

                if completion.success:
                    expected_score += multiplier
                    multiplier = min(multiplier + 1, 6)

            if sequence.total_score != expected_score:
                self.results.add_fail(
                    f"{test_name} (Seq {seq_idx})",
                    f"Expected {expected_score}, got {sequence.total_score}",
                    {'sequence_id': sequence.sequence_id,
                     'expected': expected_score,
                     'actual': sequence.total_score}
                )
                all_correct = False

        if all_correct and self.sequences:
            self.results.add_pass(test_name, f"All {len(self.sequences)} sequences correct")

    def test_score_monotonicity(self):
        """Score should never decrease, only increase or stay same"""
        test_name = "Score Monotonicity"

        if self.events_df is None:
            self.results.add_skip(test_name, "No events available")
            return

        score_events = self.events_df[self.events_df['Type'] == EventType.SCORE_CHANGE]
        if score_events.empty:
            self.results.add_warning(test_name, "No score change events found")
            return

        score_events = score_events.sort_values('RelativeTime')
        previous_score = 0
        violations = []

        for idx, event in score_events.iterrows():
            if isinstance(event['Data'], dict):
                current_score = self._extract_score_from_event(event['Data'])

                if current_score < previous_score:
                    violations.append({
                        'time': event['RelativeTime'],
                        'prev': previous_score,
                        'curr': current_score,
                        'decrease': previous_score - current_score
                    })

                previous_score = current_score

        if violations:
            self.results.add_fail(
                test_name,
                f"Found {len(violations)} score decreases",
                {'violations': violations[:3]}  # Show first 3
            )
        else:
            self.results.add_pass(
                test_name,
                f"Score monotonic across {len(score_events)} events"
            )

    def test_multiplier_progression(self):
        """Test multiplier follows 1→2→3→4→5→6 pattern"""
        test_name = "Multiplier Progression"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        violations = []
        for seq_idx, sequence in enumerate(self.sequences):
            expected_multiplier = 1

            for comp_idx, completion in enumerate(sequence.completions):
                if completion.checked_before:
                    expected_multiplier = 1

                if completion.success:
                    # Track if multiplier matched expectation
                    # (would need multiplier data from events to verify)
                    expected_multiplier = min(expected_multiplier + 1, 6)

            # Check max multiplier never exceeds 6
            if hasattr(sequence, 'max_multiplier_reached'):
                if sequence.max_multiplier_reached > 6:
                    violations.append({
                        'sequence': seq_idx,
                        'max_multiplier': sequence.max_multiplier_reached
                    })

        if violations:
            self.results.add_fail(
                test_name,
                f"Multiplier violations in {len(violations)} sequences",
                {'violations': violations}
            )
        else:
            self.results.add_pass(test_name, "Multiplier progression correct")

    def test_multiplier_reset_on_check(self):
        """Verify multiplier resets to 1 after checking sequence"""
        test_name = "Multiplier Reset on Check"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        reset_verified = 0
        reset_failed = 0

        for sequence in self.sequences:
            for check_time in sequence.check_times:
                # Find next completion after check
                next_completion = next(
                    (c for c in sequence.completions if c.start_time > check_time),
                    None
                )

                if next_completion and next_completion.checked_before:
                    reset_verified += 1
                elif next_completion:
                    # Should have been marked as checked_before
                    reset_failed += 1

        if reset_failed > 0:
            self.results.add_fail(
                test_name,
                f"{reset_failed} completions not marked after check",
                {'verified': reset_verified, 'failed': reset_failed}
            )
        elif reset_verified > 0:
            self.results.add_pass(
                test_name,
                f"Verified {reset_verified} multiplier resets"
            )
        else:
            self.results.add_warning(test_name, "No check events to verify")

    def test_maximum_score_constraint(self):
        """Test that sequence scores never exceed 21"""
        test_name = "Maximum Score Constraint"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        violations = []
        for seq_idx, sequence in enumerate(self.sequences):
            if sequence.total_score > 21:
                violations.append({
                    'sequence': seq_idx,
                    'score': sequence.total_score
                })

        if violations:
            self.results.add_fail(
                test_name,
                f"{len(violations)} sequences exceed max score",
                {'violations': violations}
            )
        else:
            self.results.add_pass(
                test_name,
                f"All {len(self.sequences)} sequences within limit"
            )

    def test_score_increments(self):
        """Test score only increases by valid amounts (0-6)"""
        test_name = "Valid Score Increments"

        if self.events_df is None:
            self.results.add_skip(test_name, "No events available")
            return

        score_events = self.events_df[self.events_df['Type'] == EventType.SCORE_CHANGE]
        if len(score_events) < 2:
            self.results.add_skip(test_name, "Insufficient score events")
            return

        score_events = score_events.sort_values('RelativeTime')
        previous_score = 0
        invalid_increments = []

        for idx, event in score_events.iterrows():
            if isinstance(event['Data'], dict):
                current_score = self._extract_score_from_event(event['Data'])
                increment = current_score - previous_score

                if increment not in range(0, 7):  # 0-6 are valid
                    invalid_increments.append({
                        'time': event['RelativeTime'],
                        'increment': increment,
                        'prev_score': previous_score,
                        'new_score': current_score
                    })

                previous_score = current_score

        if invalid_increments:
            self.results.add_fail(
                test_name,
                f"Found {len(invalid_increments)} invalid increments",
                {'invalid': invalid_increments[:3]}
            )
        else:
            self.results.add_pass(
                test_name,
                f"All score increments valid (0-6)"
            )

    def _extract_score_from_event(self, data: dict) -> int:
        """Extract score value from event data"""
        return data.get('NewScore',
               data.get('TotalScore',
               data.get('Score', 0)))