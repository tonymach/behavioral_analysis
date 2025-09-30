"""
Data Quality Tests
Tests for verifying data integrity and completeness
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import TestCase
from config.event_types import EventType


class DataQualityTests(TestCase):
    """Test data quality and integrity"""

    def __init__(self):
        super().__init__("Data Quality")

    def run(self):
        """Run all data quality tests"""
        self.test_temporal_consistency()
        self.test_human_realistic_timing()
        self.test_required_events()
        self.test_orphaned_events()
        self.test_event_completeness()
        self.test_session_duration()
        self.test_data_ranges()
        return self.results

    def test_temporal_consistency(self):
        """Events should be in chronological order"""
        test_name = "Temporal Consistency"

        if self.events_df is None or self.events_df.empty:
            self.results.add_skip(test_name, "No events available")
            return

        # Check RelativeTime ordering
        time_violations = 0
        timestamp_violations = 0

        for i in range(1, len(self.events_df)):
            curr = self.events_df.iloc[i]
            prev = self.events_df.iloc[i-1]

            if curr['RelativeTime'] < prev['RelativeTime']:
                time_violations += 1

            if 'Timestamp' in self.events_df.columns:
                if curr['Timestamp'] is not None and prev['Timestamp'] is not None:
                    if curr['Timestamp'] < prev['Timestamp']:
                        timestamp_violations += 1

        if time_violations > 0:
            self.results.add_fail(
                test_name,
                f"{time_violations} events out of chronological order",
                {
                    'relative_time_violations': time_violations,
                    'timestamp_violations': timestamp_violations
                }
            )
        else:
            self.results.add_pass(
                test_name,
                f"All {len(self.events_df)} events in correct order"
            )

    def test_human_realistic_timing(self):
        """Check timing is human-possible"""
        test_name = "Human Realistic Timing"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        timing_issues = []
        total_completions = 0

        for seq_idx, sequence in enumerate(self.sequences):
            for comp_idx, completion in enumerate(sequence.completions):
                total_completions += 1
                issues = []

                # Check reaction time (min ~150ms for humans)
                if completion.reaction_time:
                    if completion.reaction_time < 0.15:
                        issues.append(f"Superhuman reaction: {completion.reaction_time:.3f}s")
                    elif completion.reaction_time > 30:
                        issues.append(f"Very slow reaction: {completion.reaction_time:.3f}s")

                # Check total completion time
                if completion.total_time:
                    if completion.total_time < 0.5:
                        issues.append(f"Too fast completion: {completion.total_time:.3f}s")
                    elif completion.total_time > 60:
                        issues.append(f"Very slow completion: {completion.total_time:.3f}s")

                # Check movement efficiency
                if hasattr(completion, 'movement_efficiency'):
                    if completion.movement_efficiency > 1.0:
                        issues.append(f"Efficiency > 100%: {completion.movement_efficiency:.2f}")

                if issues:
                    timing_issues.append({
                        'sequence': seq_idx,
                        'completion': comp_idx,
                        'issues': issues
                    })

        if timing_issues:
            self.results.add_warning(
                test_name,
                f"{len(timing_issues)}/{total_completions} completions with timing issues",
                {'issues': timing_issues[:3]}
            )
        elif total_completions > 0:
            self.results.add_pass(
                test_name,
                f"All {total_completions} completions have realistic timing"
            )
        else:
            self.results.add_skip(test_name, "No completions to check")

    def test_required_events(self):
        """Check session has minimum required event types"""
        test_name = "Required Events Present"

        if self.events_df is None or self.events_df.empty:
            self.results.add_skip(test_name, "No events available")
            return

        event_types = set(self.events_df['Type'].unique())

        # Critical events for game
        required = {
            EventType.TASK_UPDATE: "Task updates (sequences)",
            EventType.CORRECT_PLACEMENT: "Correct placements",
            EventType.SCORE_CHANGE: "Score changes"
        }

        # Nice to have events
        optional = {
            EventType.RED_BUTTON_PRESS: "Red button presses",
            EventType.BIRD_SPAWN: "Bird spawns",
            EventType.SEQUENCE_CHECK: "Sequence checks"
        }

        missing_required = []
        missing_optional = []

        for event_type, desc in required.items():
            if event_type not in event_types:
                missing_required.append(desc)

        for event_type, desc in optional.items():
            if event_type not in event_types:
                missing_optional.append(desc)

        if missing_required:
            self.results.add_fail(
                test_name,
                f"Missing required: {', '.join(missing_required)}",
                {
                    'missing_required': missing_required,
                    'missing_optional': missing_optional
                }
            )
        elif missing_optional:
            self.results.add_warning(
                test_name,
                f"Missing optional: {', '.join(missing_optional)}",
                {'missing': missing_optional}
            )
        else:
            self.results.add_pass(
                test_name,
                f"All required events present ({len(event_types)} types total)"
            )

    def test_orphaned_events(self):
        """Check for unmatched START/END pairs"""
        test_name = "Orphaned Events"

        if self.events_df is None or self.events_df.empty:
            self.results.add_skip(test_name, "No events available")
            return

        # Check OBJECT_MOVE_START/END pairs
        move_starts = len(self.events_df[self.events_df['Type'] == EventType.OBJECT_MOVE_START])
        move_ends = len(self.events_df[self.events_df['Type'] == EventType.OBJECT_MOVE_END])

        move_diff = abs(move_starts - move_ends)

        # Check other paired events if they exist
        issues = []

        if move_diff > 5:  # Allow small discrepancy
            issues.append(f"Movement: {move_starts} starts, {move_ends} ends (diff={move_diff})")

        if issues:
            self.results.add_fail(
                test_name,
                f"Unmatched event pairs found",
                {
                    'issues': issues,
                    'move_starts': move_starts,
                    'move_ends': move_ends
                }
            )
        elif move_diff > 0:
            self.results.add_warning(
                test_name,
                f"Small discrepancy in event pairs (diff={move_diff})",
                {'move_diff': move_diff}
            )
        else:
            self.results.add_pass(
                test_name,
                "All event pairs properly matched"
            )

    def test_event_completeness(self):
        """Test completeness of event data fields"""
        test_name = "Event Data Completeness"

        if self.events_df is None or self.events_df.empty:
            self.results.add_skip(test_name, "No events available")
            return

        missing_data = 0
        empty_data = 0
        total_events = len(self.events_df)

        for idx, event in self.events_df.iterrows():
            # Check for missing Data field
            data = event.get('Data')
            if data is None:
                missing_data += 1
            elif isinstance(data, dict) and len(data) == 0:
                empty_data += 1

        completeness_ratio = 1 - (missing_data + empty_data) / total_events

        if missing_data > 0:
            self.results.add_fail(
                test_name,
                f"{missing_data} events missing data field",
                {
                    'missing': missing_data,
                    'empty': empty_data,
                    'total': total_events
                }
            )
        elif empty_data > total_events * 0.5:  # If >50% have empty data
            self.results.add_warning(
                test_name,
                f"{empty_data}/{total_events} events have empty data",
                {'empty_ratio': empty_data / total_events}
            )
        else:
            self.results.add_pass(
                test_name,
                f"Data completeness: {completeness_ratio:.1%}"
            )

    def test_session_duration(self):
        """Test that session duration is reasonable (~20 minutes)"""
        test_name = "Session Duration"

        if self.events_df is None or self.events_df.empty:
            self.results.add_skip(test_name, "No events available")
            return

        duration = self.events_df['RelativeTime'].max()
        duration_minutes = duration / 60

        if duration_minutes < 10:
            self.results.add_warning(
                test_name,
                f"Short session: {duration_minutes:.1f} minutes",
                {'duration_seconds': duration}
            )
        elif duration_minutes > 30:
            self.results.add_warning(
                test_name,
                f"Long session: {duration_minutes:.1f} minutes",
                {'duration_seconds': duration}
            )
        else:
            self.results.add_pass(
                test_name,
                f"Session duration: {duration_minutes:.1f} minutes"
            )

    def test_data_ranges(self):
        """Test that all values are within valid ranges"""
        test_name = "Data Range Validation"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        range_violations = []

        for seq_idx, sequence in enumerate(self.sequences):
            # Check sequence score
            if sequence.total_score < 0:
                range_violations.append({
                    'type': 'negative_score',
                    'sequence': seq_idx,
                    'value': sequence.total_score
                })
            elif sequence.total_score > 21:
                range_violations.append({
                    'type': 'excessive_score',
                    'sequence': seq_idx,
                    'value': sequence.total_score
                })

            # Check efficiency
            if hasattr(sequence, 'efficiency'):
                if sequence.efficiency < 0 or sequence.efficiency > 1:
                    range_violations.append({
                        'type': 'invalid_efficiency',
                        'sequence': seq_idx,
                        'value': sequence.efficiency
                    })

            # Check completion success rates
            if sequence.num_completed > 0:
                success_rate = sequence.num_correct / sequence.num_completed
                if success_rate > 1.0:
                    range_violations.append({
                        'type': 'impossible_success_rate',
                        'sequence': seq_idx,
                        'value': success_rate
                    })

        if range_violations:
            self.results.add_fail(
                test_name,
                f"{len(range_violations)} range violations found",
                {'violations': range_violations[:5]}
            )
        else:
            self.results.add_pass(
                test_name,
                "All values within valid ranges"
            )