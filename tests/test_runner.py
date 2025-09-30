"""
Test Runner - Main entry point for running all tests
"""

import sys
import argparse
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import TestSuite, TestResults
from tests.test_score_validation import ScoreValidationTests
from tests.test_sequence_tracking import SequenceTrackingTests
from tests.test_task_configuration import TaskConfigurationTests
from tests.test_data_quality import DataQualityTests

from core.data_loader import DataLoader
from core.event_processor import EventProcessor


class GameTestRunner:
    """Main test runner for the game validation suite"""

    def __init__(self, base_path: str = None):
        self.loader = DataLoader(base_path)
        self.results_history = []

    def create_test_suite(self, suite_name: str = None) -> TestSuite:
        """Create a complete test suite with all test cases"""
        suite = TestSuite(suite_name or "Complete Game Validation")

        # Add all test cases
        suite.add_test_case(ScoreValidationTests())
        suite.add_test_case(SequenceTrackingTests())
        suite.add_test_case(TaskConfigurationTests())
        suite.add_test_case(DataQualityTests())

        return suite

    def run_participant_tests(self, participant: str, session: str,
                            test_categories: List[str] = None) -> Dict:
        """Run tests for a specific participant/session"""
        print(f"\n{'='*60}")
        print(f"Testing {participant}/{session}")
        print(f"{'='*60}")

        result = {
            'participant': participant,
            'session': session,
            'timestamp': datetime.now().isoformat(),
            'status': 'failed',
            'tests': {},
            'summary': {}
        }

        try:
            # Load data
            print("Loading data...")
            events_df = self.loader.load_events(participant, session)

            if events_df.empty:
                print(f"❌ No data found for {participant}/{session}")
                result['status'] = 'no_data'
                return result

            print(f"✓ Loaded {len(events_df)} events")

            # Process sequences
            print("Processing sequences...")
            processor = EventProcessor(events_df)
            sequences = processor.get_sequences()

            if not sequences:
                print(f"⚠ No sequences extracted")
                result['status'] = 'no_sequences'
            else:
                print(f"✓ Found {len(sequences)} sequences")

            # Create and setup test suite
            suite = TestSuite(f"{participant}/{session} Tests")

            # Add specific test categories or all
            if not test_categories:
                test_categories = ['score', 'sequence', 'task', 'quality']

            if 'score' in test_categories:
                suite.add_test_case(ScoreValidationTests())
            if 'sequence' in test_categories:
                suite.add_test_case(SequenceTrackingTests())
            if 'task' in test_categories:
                suite.add_test_case(TaskConfigurationTests())
            if 'quality' in test_categories:
                suite.add_test_case(DataQualityTests())

            # Setup with data
            suite.setup_all(events_df, sequences)

            # Run tests
            test_results = suite.run()

            # Store results
            result['status'] = 'passed' if test_results.is_successful() else 'failed'
            result['summary'] = test_results.get_summary()
            result['tests'] = {
                'passed': len(test_results.results) - len(test_results.get_failures()),
                'failed': len(test_results.get_failures()),
                'warnings': len(test_results.get_warnings()),
                'total': len(test_results.results)
            }

            # Store detailed failures if any
            if test_results.get_failures():
                result['failures'] = [
                    {
                        'test': r.test_name,
                        'message': r.message,
                        'details': r.details
                    }
                    for r in test_results.get_failures()[:10]  # First 10 failures
                ]

        except Exception as e:
            print(f"❌ Error: {e}")
            result['status'] = 'error'
            result['error'] = str(e)

        return result

    def run_batch_tests(self, participants: List[str] = None,
                       sessions: List[str] = None) -> Dict:
        """Run tests for multiple participants/sessions"""
        if not participants:
            participants = self.loader.get_participants()[:5]  # First 5

        if not sessions:
            sessions = ['I1', 'I2', 'I3']

        batch_results = {
            'timestamp': datetime.now().isoformat(),
            'total_tested': 0,
            'passed': 0,
            'failed': 0,
            'no_data': 0,
            'errors': 0,
            'details': []
        }

        for participant in participants:
            for session in sessions:
                result = self.run_participant_tests(participant, session)
                batch_results['total_tested'] += 1
                batch_results['details'].append(result)

                # Update counters
                if result['status'] == 'passed':
                    batch_results['passed'] += 1
                elif result['status'] == 'failed':
                    batch_results['failed'] += 1
                elif result['status'] == 'no_data':
                    batch_results['no_data'] += 1
                else:
                    batch_results['errors'] += 1

        # Print summary
        print(f"\n{'='*60}")
        print("BATCH TEST SUMMARY")
        print(f"{'='*60}")
        print(f"Total Tested: {batch_results['total_tested']}")
        print(f"✓ Passed: {batch_results['passed']}")
        print(f"✗ Failed: {batch_results['failed']}")
        print(f"○ No Data: {batch_results['no_data']}")
        print(f"⚠ Errors: {batch_results['errors']}")

        return batch_results

    def save_results(self, results: Dict, output_file: str = None):
        """Save test results to file"""
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"test_results_{timestamp}.json"

        output_path = Path("test_results") / output_file
        output_path.parent.mkdir(exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)

        print(f"\nResults saved to: {output_path}")
        return output_path


def run_tests(participant: str = None, session: str = None,
             categories: List[str] = None, save: bool = False) -> Dict:
    """Main entry point for running tests"""
    runner = GameTestRunner()

    if participant and session:
        # Test specific participant/session
        results = runner.run_participant_tests(participant, session, categories)
    else:
        # Run batch tests
        results = runner.run_batch_tests()

    if save:
        runner.save_results(results)

    return results


def run_participant_tests(participant: str, session: str) -> bool:
    """Quick function to test a single participant"""
    runner = GameTestRunner()
    result = runner.run_participant_tests(participant, session)
    return result['status'] == 'passed'


def main():
    """Command-line interface"""
    parser = argparse.ArgumentParser(
        description='Run validation tests for 6-digit sequence game'
    )
    parser.add_argument(
        '--participant', '-p',
        help='Participant ID (e.g., FAR6)'
    )
    parser.add_argument(
        '--session', '-s',
        help='Session ID (e.g., I1)'
    )
    parser.add_argument(
        '--categories', '-c',
        nargs='+',
        choices=['score', 'sequence', 'task', 'quality'],
        help='Test categories to run'
    )
    parser.add_argument(
        '--batch', '-b',
        action='store_true',
        help='Run batch tests on multiple participants'
    )
    parser.add_argument(
        '--save', '-o',
        action='store_true',
        help='Save results to file'
    )
    parser.add_argument(
        '--participants', '-P',
        nargs='+',
        help='List of participants for batch testing'
    )
    parser.add_argument(
        '--sessions', '-S',
        nargs='+',
        help='List of sessions for batch testing'
    )

    args = parser.parse_args()

    runner = GameTestRunner()

    if args.batch or args.participants:
        # Batch mode
        results = runner.run_batch_tests(args.participants, args.sessions)
    elif args.participant and args.session:
        # Single participant/session
        results = runner.run_participant_tests(
            args.participant,
            args.session,
            args.categories
        )
    else:
        # Default: test first participant found
        participants = runner.loader.get_participants()
        if participants:
            print(f"Testing first participant: {participants[0]}")
            results = runner.run_participant_tests(participants[0], 'I1')
        else:
            print("No participants found in data directory")
            return 1

    if args.save:
        runner.save_results(results)

    # Return exit code based on results
    if isinstance(results, dict):
        return 0 if results.get('status') == 'passed' else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())