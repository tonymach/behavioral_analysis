"""
Sequence Tracking Tests
Tests for verifying 6-digit sequence extraction and boundaries
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import TestCase
from config.event_types import EventType


class SequenceTrackingTests(TestCase):
    """Test sequence extraction and tracking"""

    def __init__(self):
        super().__init__("Sequence Tracking")

    def run(self):
        """Run all sequence tracking tests"""
        self.test_sequence_boundaries()
        self.test_sequence_digits_valid()
        self.test_sequence_completeness()
        self.test_completion_ownership()
        self.test_check_position_tracking()
        self.test_between_station_checks()
        return self.results

    def test_sequence_boundaries(self):
        """Verify sequence start and end boundaries"""
        test_name = "Sequence Boundaries"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        boundary_issues = []
        for seq_idx, sequence in enumerate(self.sequences):
            issues = []

            # Check required timestamps exist
            if not sequence.button_press_time and not sequence.sequence_show_time:
                issues.append("Missing start markers")

            # Verify temporal order
            if sequence.button_press_time and sequence.sequence_show_time:
                if sequence.button_press_time > sequence.sequence_show_time:
                    issues.append("Button press after sequence shown")

            if sequence.sequence_show_time and sequence.sequence_hide_time:
                if sequence.sequence_hide_time < sequence.sequence_show_time:
                    issues.append("Hide time before show time")

                # Check ~8 second display duration
                duration = sequence.sequence_hide_time - sequence.sequence_show_time
                if duration < 7 or duration > 9:
                    issues.append(f"Unusual display duration: {duration:.1f}s")

            if issues:
                boundary_issues.append({
                    'sequence': seq_idx,
                    'issues': issues
                })

        if boundary_issues:
            self.results.add_fail(
                test_name,
                f"Boundary issues in {len(boundary_issues)} sequences",
                {'issues': boundary_issues[:3]}
            )
        else:
            self.results.add_pass(
                test_name,
                f"All {len(self.sequences)} sequences have valid boundaries"
            )

    def test_sequence_digits_valid(self):
        """Verify all sequences have exactly 6 valid digits (1-6)"""
        test_name = "Sequence Digits Validity"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        digit_issues = []
        for seq_idx, sequence in enumerate(self.sequences):
            issues = []

            # Check length
            if len(sequence.digits) != 6:
                issues.append(f"Wrong length: {len(sequence.digits)}")

            # Check all digits are 1-6
            invalid = [d for d in sequence.digits if d < 1 or d > 6]
            if invalid:
                issues.append(f"Invalid digits: {invalid}")

            # Check all 6 stations represented (optional)
            if len(set(sequence.digits)) != 6:
                repeated = [d for d in sequence.digits if sequence.digits.count(d) > 1]
                issues.append(f"Repeated stations: {set(repeated)}")

            if issues:
                digit_issues.append({
                    'sequence': seq_idx,
                    'digits': sequence.digits,
                    'issues': issues
                })

        if digit_issues:
            self.results.add_fail(
                test_name,
                f"Digit issues in {len(digit_issues)} sequences",
                {'issues': digit_issues[:3]}
            )
        else:
            self.results.add_pass(
                test_name,
                f"All sequences have valid 6-digit patterns"
            )

    def test_sequence_completeness(self):
        """Test that sequences have expected completion patterns"""
        test_name = "Sequence Completeness"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        incomplete_sequences = []
        for seq_idx, sequence in enumerate(self.sequences):
            # Expected: 0-6 completions
            num_completions = len(sequence.completions)

            if num_completions > 6:
                incomplete_sequences.append({
                    'sequence': seq_idx,
                    'completions': num_completions,
                    'issue': 'More than 6 completions'
                })
            elif num_completions == 0 and sequence.sequence_show_time:
                # If sequence was shown but no attempts, might be an issue
                incomplete_sequences.append({
                    'sequence': seq_idx,
                    'completions': 0,
                    'issue': 'No attempts after sequence shown'
                })

        if incomplete_sequences:
            self.results.add_warning(
                test_name,
                f"{len(incomplete_sequences)} sequences with completion issues",
                {'issues': incomplete_sequences[:3]}
            )
        else:
            self.results.add_pass(
                test_name,
                "All sequences have valid completion counts"
            )

    def test_completion_ownership(self):
        """Verify all completions belong to correct sequence"""
        test_name = "Completion Ownership"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        orphaned_completions = []
        for seq_idx, sequence in enumerate(self.sequences):
            if not sequence.sequence_show_time:
                continue

            # Find next sequence start time
            next_seq_time = float('inf')
            if seq_idx + 1 < len(self.sequences):
                next_seq = self.sequences[seq_idx + 1]
                if next_seq.sequence_show_time:
                    next_seq_time = next_seq.sequence_show_time

            # Check each completion is within bounds
            for comp_idx, completion in enumerate(sequence.completions):
                if completion.start_time < sequence.sequence_show_time:
                    orphaned_completions.append({
                        'sequence': seq_idx,
                        'completion': comp_idx,
                        'issue': 'Completion before sequence shown'
                    })
                elif completion.start_time >= next_seq_time:
                    orphaned_completions.append({
                        'sequence': seq_idx,
                        'completion': comp_idx,
                        'issue': 'Completion after next sequence'
                    })

        if orphaned_completions:
            self.results.add_fail(
                test_name,
                f"{len(orphaned_completions)} orphaned completions",
                {'orphaned': orphaned_completions[:3]}
            )
        else:
            self.results.add_pass(
                test_name,
                "All completions correctly assigned"
            )

    def test_check_position_tracking(self):
        """Verify we can determine position when check occurred"""
        test_name = "Check Position Tracking"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        position_mismatches = []
        checks_verified = 0

        for seq_idx, sequence in enumerate(self.sequences):
            if not sequence.check_times:
                continue

            for check_idx, check_time in enumerate(sequence.check_times):
                # Count completions before check
                completions_before = sum(
                    1 for c in sequence.completions
                    if c.complete_time and c.complete_time < check_time
                )

                # Expected position is completions + 1 (next position)
                expected_position = completions_before + 1

                # Compare with recorded position if available
                if check_idx < len(sequence.check_positions):
                    recorded_position = sequence.check_positions[check_idx]
                    if recorded_position > 0 and recorded_position != expected_position:
                        position_mismatches.append({
                            'sequence': seq_idx,
                            'check': check_idx,
                            'expected': expected_position,
                            'recorded': recorded_position
                        })
                    else:
                        checks_verified += 1

        if position_mismatches:
            self.results.add_warning(
                test_name,
                f"{len(position_mismatches)} position mismatches",
                {'mismatches': position_mismatches[:3]}
            )
        elif checks_verified > 0:
            self.results.add_pass(
                test_name,
                f"Verified {checks_verified} check positions"
            )
        else:
            self.results.add_skip(test_name, "No check events to verify")

    def test_between_station_checks(self):
        """Test detection of checks between station visits"""
        test_name = "Between-Station Check Detection"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        between_checks = 0
        at_station_checks = 0

        for sequence in self.sequences:
            for check_time in sequence.check_times:
                # Find if check is between completions
                prev_completion = None
                next_completion = None

                for completion in sequence.completions:
                    if completion.complete_time and completion.complete_time < check_time:
                        prev_completion = completion
                    elif completion.start_time and completion.start_time > check_time:
                        if next_completion is None:
                            next_completion = completion

                # Classify check location
                if prev_completion and next_completion:
                    # Check is between two stations
                    between_checks += 1
                elif prev_completion or next_completion:
                    # Check is at/near a station
                    at_station_checks += 1

        total_checks = between_checks + at_station_checks
        if total_checks > 0:
            self.results.add_pass(
                test_name,
                f"Found {between_checks} between-station, {at_station_checks} at-station checks",
                {
                    'between_station': between_checks,
                    'at_station': at_station_checks,
                    'ratio': between_checks / total_checks if total_checks else 0
                }
            )
        else:
            self.results.add_skip(test_name, "No check events found")