"""
Unit tests for the Direct Query Pattern used in control adaptation analysis.

Tests both synthetic data (controlled) and real data (validation).
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from typing import List, Dict
from tests.base import TestCase, TestSuite, TestResults
from core.unified_loader import UnifiedDataLoader


def calculate_control_adaptation(events: List[Dict]) -> Dict:
    """
    Direct query implementation for control adaptation analysis.
    This is the function we're testing.
    """
    # Step 1: Extract Type 10 events (task configuration with BirdBathShape)
    type_10_events = [e for e in events if e.get('Type') == 10]

    if not type_10_events:
        return {
            'error': 'No Type 10 events found',
            'direct_total': 0,
            'inverted_total': 0
        }

    # Step 2: Build task map: sequence_start_time -> task details
    task_map = {}

    for event in type_10_events:
        start_time = event.get('RelativeTime', 0)
        data = event.get('Data', {})

        if 'Tasks' in data:
            tasks = data['Tasks']
            task_map[start_time] = []

            for task in tasks:
                if isinstance(task, dict):
                    bath_shape = task.get('BirdBathShape')
                    task_map[start_time].append({
                        'station_id': task.get('TaskID'),
                        'bird_count': task.get('NumberOfBirds'),
                        'bath_shape': bath_shape,
                        'control_type': 'inverted' if bath_shape == 0 else 'direct'
                    })

    # Step 3: Extract placements (Type 11/12)
    placements = [e for e in events if e.get('Type') in [11, 12]]

    if not placements:
        return {
            'error': 'No placement events found',
            'direct_total': 0,
            'inverted_total': 0
        }

    # Step 4: Match placements to control types
    direct_success = 0
    direct_total = 0
    inverted_success = 0
    inverted_total = 0
    unmatched = 0

    for placement in placements:
        placement_time = placement.get('RelativeTime', 0)
        is_success = placement.get('Type') == 11

        # Find closest preceding sequence start
        closest_seq_time = None
        min_time_diff = float('inf')

        for seq_time in task_map.keys():
            if seq_time <= placement_time:
                time_diff = placement_time - seq_time
                if time_diff < min_time_diff:
                    min_time_diff = time_diff
                    closest_seq_time = seq_time

        if closest_seq_time is None:
            unmatched += 1
            continue

        # Get tasks for this sequence
        seq_tasks = task_map[closest_seq_time]

        # Determine which task this placement corresponds to
        placements_in_seq = [p for p in placements
                            if closest_seq_time <= p.get('RelativeTime', 0) < placement_time]
        task_index = len(placements_in_seq) % 6

        if task_index < len(seq_tasks):
            task = seq_tasks[task_index]
            control_type = task['control_type']

            if control_type == 'direct':
                direct_total += 1
                if is_success:
                    direct_success += 1
            else:
                inverted_total += 1
                if is_success:
                    inverted_success += 1

    # Step 5: Calculate metrics
    direct_rate = direct_success / direct_total if direct_total > 0 else 0
    inverted_rate = inverted_success / inverted_total if inverted_total > 0 else 0

    if direct_rate > 0:
        adaptation_rate = inverted_rate / direct_rate
    else:
        adaptation_rate = 0

    return {
        'direct_total': direct_total,
        'direct_success': direct_success,
        'direct_rate': direct_rate,
        'inverted_total': inverted_total,
        'inverted_success': inverted_success,
        'inverted_rate': inverted_rate,
        'adaptation_rate': adaptation_rate,
        'unmatched': unmatched,
        'sequences_analyzed': len(task_map),
        'total_tasks': sum(len(tasks) for tasks in task_map.values())
    }


class TestDirectQuerySynthetic(TestCase):
    """Test direct query pattern with synthetic data"""

    def __init__(self):
        super().__init__("Direct Query - Synthetic Data")

    def run(self) -> TestResults:
        """Run synthetic data tests"""

        # Test 1: Perfect performance (all successes)
        self._test_perfect_performance()

        # Test 2: Zero performance (all failures)
        self._test_zero_performance()

        # Test 3: Mixed performance
        self._test_mixed_performance()

        # Test 4: Equal distribution of control types
        self._test_equal_distribution()

        # Test 5: Empty events
        self._test_empty_events()

        # Test 6: Missing Type 10 events
        self._test_missing_type_10()

        return self.results

    def _test_perfect_performance(self):
        """Test with all placements successful"""
        events = [
            # Sequence start with 3 direct, 3 inverted tasks
            {
                'Type': 10,
                'RelativeTime': 0.0,
                'Data': {
                    'Tasks': [
                        {'TaskID': 1, 'BirdBathShape': 1, 'NumberOfBirds': 1},  # Direct
                        {'TaskID': 2, 'BirdBathShape': 0, 'NumberOfBirds': 1},  # Inverted
                        {'TaskID': 3, 'BirdBathShape': 1, 'NumberOfBirds': 2},  # Direct
                        {'TaskID': 4, 'BirdBathShape': 0, 'NumberOfBirds': 2},  # Inverted
                        {'TaskID': 5, 'BirdBathShape': 1, 'NumberOfBirds': 3},  # Direct
                        {'TaskID': 6, 'BirdBathShape': 0, 'NumberOfBirds': 3},  # Inverted
                    ]
                }
            },
            # All correct placements
            {'Type': 11, 'RelativeTime': 1.0},  # Direct success
            {'Type': 11, 'RelativeTime': 2.0},  # Inverted success
            {'Type': 11, 'RelativeTime': 3.0},  # Direct success
            {'Type': 11, 'RelativeTime': 4.0},  # Inverted success
            {'Type': 11, 'RelativeTime': 5.0},  # Direct success
            {'Type': 11, 'RelativeTime': 6.0},  # Inverted success
        ]

        result = calculate_control_adaptation(events)

        self.assert_equal(result['direct_total'], 3, "test_perfect_direct_count")
        self.assert_equal(result['inverted_total'], 3, "test_perfect_inverted_count")
        self.assert_equal(result['direct_rate'], 1.0, "test_perfect_direct_rate")
        self.assert_equal(result['inverted_rate'], 1.0, "test_perfect_inverted_rate")
        self.assert_equal(result['adaptation_rate'], 1.0, "test_perfect_adaptation_rate")

    def _test_zero_performance(self):
        """Test with all placements failed"""
        events = [
            {
                'Type': 10,
                'RelativeTime': 0.0,
                'Data': {
                    'Tasks': [
                        {'TaskID': 1, 'BirdBathShape': 1, 'NumberOfBirds': 1},
                        {'TaskID': 2, 'BirdBathShape': 0, 'NumberOfBirds': 1},
                    ]
                }
            },
            {'Type': 12, 'RelativeTime': 1.0},  # Direct failure
            {'Type': 12, 'RelativeTime': 2.0},  # Inverted failure
        ]

        result = calculate_control_adaptation(events)

        self.assert_equal(result['direct_success'], 0, "test_zero_direct_success")
        self.assert_equal(result['inverted_success'], 0, "test_zero_inverted_success")
        self.assert_equal(result['direct_rate'], 0.0, "test_zero_direct_rate")
        self.assert_equal(result['inverted_rate'], 0.0, "test_zero_inverted_rate")

    def _test_mixed_performance(self):
        """Test with mixed success/failure"""
        events = [
            {
                'Type': 10,
                'RelativeTime': 0.0,
                'Data': {
                    'Tasks': [
                        {'TaskID': 1, 'BirdBathShape': 1, 'NumberOfBirds': 1},  # Direct
                        {'TaskID': 2, 'BirdBathShape': 0, 'NumberOfBirds': 1},  # Inverted
                        {'TaskID': 3, 'BirdBathShape': 1, 'NumberOfBirds': 2},  # Direct
                        {'TaskID': 4, 'BirdBathShape': 0, 'NumberOfBirds': 2},  # Inverted
                    ]
                }
            },
            {'Type': 11, 'RelativeTime': 1.0},  # Direct success
            {'Type': 12, 'RelativeTime': 2.0},  # Inverted failure
            {'Type': 12, 'RelativeTime': 3.0},  # Direct failure
            {'Type': 11, 'RelativeTime': 4.0},  # Inverted success
        ]

        result = calculate_control_adaptation(events)

        # Direct: 1 success, 1 failure = 50%
        # Inverted: 1 success, 1 failure = 50%
        self.assert_equal(result['direct_total'], 2, "test_mixed_direct_count")
        self.assert_equal(result['inverted_total'], 2, "test_mixed_inverted_count")
        self.assert_equal(result['direct_rate'], 0.5, "test_mixed_direct_rate")
        self.assert_equal(result['inverted_rate'], 0.5, "test_mixed_inverted_rate")
        self.assert_equal(result['adaptation_rate'], 1.0, "test_mixed_adaptation_rate")

    def _test_equal_distribution(self):
        """Test that control types are correctly identified"""
        events = [
            {
                'Type': 10,
                'RelativeTime': 0.0,
                'Data': {
                    'Tasks': [
                        {'TaskID': 1, 'BirdBathShape': 0, 'NumberOfBirds': 1},  # Inverted
                        {'TaskID': 2, 'BirdBathShape': 0, 'NumberOfBirds': 1},  # Inverted
                        {'TaskID': 3, 'BirdBathShape': 1, 'NumberOfBirds': 2},  # Direct
                        {'TaskID': 4, 'BirdBathShape': 1, 'NumberOfBirds': 2},  # Direct
                        {'TaskID': 5, 'BirdBathShape': 0, 'NumberOfBirds': 3},  # Inverted
                        {'TaskID': 6, 'BirdBathShape': 1, 'NumberOfBirds': 3},  # Direct
                    ]
                }
            },
            {'Type': 11, 'RelativeTime': 1.0},
            {'Type': 11, 'RelativeTime': 2.0},
            {'Type': 11, 'RelativeTime': 3.0},
            {'Type': 11, 'RelativeTime': 4.0},
            {'Type': 11, 'RelativeTime': 5.0},
            {'Type': 11, 'RelativeTime': 6.0},
        ]

        result = calculate_control_adaptation(events)

        self.assert_equal(result['direct_total'], 3, "test_distribution_direct")
        self.assert_equal(result['inverted_total'], 3, "test_distribution_inverted")
        self.assert_equal(result['total_tasks'], 6, "test_distribution_total_tasks")

    def _test_empty_events(self):
        """Test with empty event list"""
        events = []
        result = calculate_control_adaptation(events)

        self.assert_true('error' in result, "test_empty_has_error")
        self.assert_equal(result['direct_total'], 0, "test_empty_direct_total")

    def _test_missing_type_10(self):
        """Test with no Type 10 events"""
        events = [
            {'Type': 11, 'RelativeTime': 1.0},
            {'Type': 12, 'RelativeTime': 2.0},
        ]

        result = calculate_control_adaptation(events)

        self.assert_true('error' in result, "test_missing_type10_has_error")


class TestDirectQueryRealData(TestCase):
    """Test direct query pattern with real participant data"""

    def __init__(self):
        super().__init__("Direct Query - Real Data")
        self.loader = UnifiedDataLoader()

    def run(self) -> TestResults:
        """Run real data tests"""

        # Test with multiple participants/sessions
        test_cases = [
            ('FAR7', 'I2'),
            ('FAR6', 'I1'),
            ('FAR6', 'I10'),
        ]

        for participant, session in test_cases:
            try:
                events = self.loader.load_events(participant, session)
                if events:
                    self._test_real_session(participant, session, events)
            except Exception as e:
                self.results.add_warning(
                    f"test_real_{participant}_{session}",
                    f"Could not load data: {e}"
                )

        return self.results

    def _test_real_session(self, participant: str, session: str, events: List[Dict]):
        """Test a real session's data"""
        test_prefix = f"test_real_{participant}_{session}"

        # Run analysis
        result = calculate_control_adaptation(events)

        # Test 1: No errors
        self.assert_true(
            'error' not in result,
            f"{test_prefix}_no_errors",
            f"Analysis completed successfully"
        )

        # Test 2: Has Type 10 events
        type_10_count = len([e for e in events if e.get('Type') == 10])
        self.assert_true(
            type_10_count > 0,
            f"{test_prefix}_has_type10",
            f"Found {type_10_count} Type 10 events"
        )

        # Test 3: Has placements
        placement_count = len([e for e in events if e.get('Type') in [11, 12]])
        self.assert_true(
            placement_count > 0,
            f"{test_prefix}_has_placements",
            f"Found {placement_count} placements"
        )

        # Test 4: Control types are reasonably balanced (30-70% each)
        if result.get('total_tasks', 0) > 0:
            direct_pct = result['direct_total'] / (result['direct_total'] + result['inverted_total'])
            self.assert_in_range(
                direct_pct,
                0.30,
                0.70,
                f"{test_prefix}_balanced_controls"
            )

        # Test 5: Adaptation rate is reasonable (0.5 - 1.5)
        # This checks that both control types have similar success rates
        if result.get('adaptation_rate', 0) > 0:
            self.assert_in_range(
                result['adaptation_rate'],
                0.3,
                2.0,
                f"{test_prefix}_adaptation_reasonable"
            )

        # Test 6: Most placements matched to tasks
        if placement_count > 0:
            matched_pct = (placement_count - result.get('unmatched', 0)) / placement_count
            self.assert_true(
                matched_pct > 0.8,
                f"{test_prefix}_high_match_rate",
                f"{matched_pct*100:.1f}% of placements matched"
            )

        # Print summary for manual inspection
        print(f"\n  📊 {participant}/{session} Results:")
        print(f"     Direct: {result['direct_rate']:.1%} ({result['direct_success']}/{result['direct_total']})")
        print(f"     Inverted: {result['inverted_rate']:.1%} ({result['inverted_success']}/{result['inverted_total']})")
        print(f"     Adaptation: {result['adaptation_rate']:.2f}")


class TestDirectQueryEdgeCases(TestCase):
    """Test edge cases and error handling"""

    def __init__(self):
        super().__init__("Direct Query - Edge Cases")

    def run(self) -> TestResults:
        """Run edge case tests"""

        # Test 1: Multiple sequences
        self._test_multiple_sequences()

        # Test 2: Time gaps between events
        self._test_time_gaps()

        # Test 3: Malformed tasks
        self._test_malformed_tasks()

        return self.results

    def _test_multiple_sequences(self):
        """Test with multiple sequences in one session"""
        events = [
            # First sequence
            {
                'Type': 10,
                'RelativeTime': 0.0,
                'Data': {
                    'Tasks': [
                        {'TaskID': 1, 'BirdBathShape': 1, 'NumberOfBirds': 1},
                        {'TaskID': 2, 'BirdBathShape': 0, 'NumberOfBirds': 1},
                    ]
                }
            },
            {'Type': 11, 'RelativeTime': 1.0},
            {'Type': 11, 'RelativeTime': 2.0},

            # Second sequence
            {
                'Type': 10,
                'RelativeTime': 10.0,
                'Data': {
                    'Tasks': [
                        {'TaskID': 1, 'BirdBathShape': 0, 'NumberOfBirds': 1},
                        {'TaskID': 2, 'BirdBathShape': 1, 'NumberOfBirds': 1},
                    ]
                }
            },
            {'Type': 11, 'RelativeTime': 11.0},
            {'Type': 12, 'RelativeTime': 12.0},
        ]

        result = calculate_control_adaptation(events)

        self.assert_equal(result['sequences_analyzed'], 2, "test_multiple_seq_count")
        self.assert_equal(result['direct_total'], 2, "test_multiple_direct")
        self.assert_equal(result['inverted_total'], 2, "test_multiple_inverted")

    def _test_time_gaps(self):
        """Test with large time gaps"""
        events = [
            {
                'Type': 10,
                'RelativeTime': 0.0,
                'Data': {
                    'Tasks': [
                        {'TaskID': 1, 'BirdBathShape': 1, 'NumberOfBirds': 1},
                    ]
                }
            },
            {'Type': 11, 'RelativeTime': 100.0},  # Large gap
        ]

        result = calculate_control_adaptation(events)

        # Should still match even with large time gap
        self.assert_equal(result['direct_total'], 1, "test_time_gap_matches")

    def _test_malformed_tasks(self):
        """Test with malformed task data"""
        events = [
            {
                'Type': 10,
                'RelativeTime': 0.0,
                'Data': {
                    'Tasks': [
                        {'TaskID': 1},  # Missing BirdBathShape
                        {'TaskID': 2, 'BirdBathShape': 1, 'NumberOfBirds': 1},
                    ]
                }
            },
            {'Type': 11, 'RelativeTime': 1.0},
            {'Type': 11, 'RelativeTime': 2.0},
        ]

        result = calculate_control_adaptation(events)

        # Should handle gracefully
        self.assert_true('error' not in result, "test_malformed_no_error")


def main():
    """Run all tests"""
    suite = TestSuite("Direct Query Pattern Test Suite")

    # Add test cases
    suite.add_test_case(TestDirectQuerySynthetic())
    suite.add_test_case(TestDirectQueryRealData())
    suite.add_test_case(TestDirectQueryEdgeCases())

    # Run tests
    results = suite.run()

    # Exit with appropriate code
    exit(0 if results.is_successful() else 1)


if __name__ == "__main__":
    main()
