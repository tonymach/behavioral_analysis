"""
Base test framework for modular test suite
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class TestResult:
    """Individual test result"""
    test_name: str
    status: str  # 'pass', 'fail', 'warning', 'skip'
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


class TestResults:
    """Collects and reports test results"""

    def __init__(self):
        self.results: List[TestResult] = []
        self.start_time = datetime.now()

    def add_result(self, test_name: str, status: str, message: str = "", details: Dict = None):
        """Add a test result"""
        result = TestResult(test_name, status, message, details or {})
        self.results.append(result)
        self._print_result(result)

    def add_pass(self, test_name: str, message: str = "", details: Dict = None):
        """Add passing test"""
        self.add_result(test_name, 'pass', message, details)

    def add_fail(self, test_name: str, message: str, details: Dict = None):
        """Add failing test"""
        self.add_result(test_name, 'fail', message, details)

    def add_warning(self, test_name: str, message: str, details: Dict = None):
        """Add warning"""
        self.add_result(test_name, 'warning', message, details)

    def add_skip(self, test_name: str, reason: str):
        """Add skipped test"""
        self.add_result(test_name, 'skip', reason)

    def _print_result(self, result: TestResult):
        """Print result as it's added"""
        symbols = {
            'pass': '✓',
            'fail': '✗',
            'warning': '⚠',
            'skip': '○'
        }
        symbol = symbols.get(result.status, '?')
        print(f"{symbol} {result.test_name}: {result.message if result.message else result.status.upper()}")

    def get_summary(self) -> Dict[str, Any]:
        """Get summary of results"""
        passed = sum(1 for r in self.results if r.status == 'pass')
        failed = sum(1 for r in self.results if r.status == 'fail')
        warnings = sum(1 for r in self.results if r.status == 'warning')
        skipped = sum(1 for r in self.results if r.status == 'skip')

        return {
            'total': len(self.results),
            'passed': passed,
            'failed': failed,
            'warnings': warnings,
            'skipped': skipped,
            'success_rate': passed / len(self.results) if self.results else 0,
            'duration': (datetime.now() - self.start_time).total_seconds()
        }

    def print_summary(self):
        """Print test summary"""
        summary = self.get_summary()
        print("\n" + "="*60)
        print(f"TEST SUMMARY: {summary['passed']}/{summary['total']} passed")
        if summary['failed'] > 0:
            print(f"Failed: {summary['failed']}")
        if summary['warnings'] > 0:
            print(f"Warnings: {summary['warnings']}")
        if summary['skipped'] > 0:
            print(f"Skipped: {summary['skipped']}")
        print(f"Duration: {summary['duration']:.2f} seconds")
        print("="*60)

    def get_failures(self) -> List[TestResult]:
        """Get all failed tests"""
        return [r for r in self.results if r.status == 'fail']

    def get_warnings(self) -> List[TestResult]:
        """Get all warnings"""
        return [r for r in self.results if r.status == 'warning']

    def is_successful(self) -> bool:
        """Check if all tests passed (warnings ok)"""
        return all(r.status in ['pass', 'warning', 'skip'] for r in self.results)


class TestCase(ABC):
    """Base class for all test cases"""

    def __init__(self, name: str = None):
        self.name = name or self.__class__.__name__
        self.results = TestResults()
        self.events_df = None
        self.sequences = []

    def setup(self, events_df = None, sequences: List = None):
        """Setup test with data"""
        self.events_df = events_df
        self.sequences = sequences or []

    @abstractmethod
    def run(self) -> TestResults:
        """Run all tests in this case"""
        pass

    def assert_equal(self, actual, expected, test_name: str, message: str = None):
        """Assert values are equal"""
        if actual == expected:
            self.results.add_pass(test_name, message or f"Values match: {actual}")
        else:
            self.results.add_fail(
                test_name,
                message or f"Expected {expected}, got {actual}"
            )

    def assert_true(self, condition: bool, test_name: str, message: str = None):
        """Assert condition is true"""
        if condition:
            self.results.add_pass(test_name, message or "Condition met")
        else:
            self.results.add_fail(test_name, message or "Condition not met")

    def assert_in_range(self, value, min_val, max_val, test_name: str):
        """Assert value is in range"""
        if min_val <= value <= max_val:
            self.results.add_pass(test_name, f"Value {value} in range [{min_val}, {max_val}]")
        else:
            self.results.add_fail(
                test_name,
                f"Value {value} outside range [{min_val}, {max_val}]"
            )

    def assert_not_empty(self, collection, test_name: str):
        """Assert collection is not empty"""
        if collection:
            self.results.add_pass(test_name, f"Collection has {len(collection)} items")
        else:
            self.results.add_fail(test_name, "Collection is empty")


class TestSuite:
    """Collection of test cases"""

    def __init__(self, name: str = "Test Suite"):
        self.name = name
        self.test_cases: List[TestCase] = []
        self.results = TestResults()

    def add_test_case(self, test_case: TestCase):
        """Add a test case to the suite"""
        self.test_cases.append(test_case)

    def setup_all(self, events_df = None, sequences: List = None):
        """Setup all test cases with data"""
        for test_case in self.test_cases:
            test_case.setup(events_df, sequences)

    def run(self) -> TestResults:
        """Run all test cases"""
        print(f"\n{'='*60}")
        print(f"RUNNING TEST SUITE: {self.name}")
        print(f"{'='*60}\n")

        suite_results = TestResults()

        for test_case in self.test_cases:
            print(f"\n--- {test_case.name} ---")
            case_results = test_case.run()

            # Aggregate results
            for result in case_results.results:
                suite_results.results.append(result)

        suite_results.print_summary()
        return suite_results

    def run_specific(self, test_names: List[str]) -> TestResults:
        """Run specific test cases by name"""
        suite_results = TestResults()

        for test_case in self.test_cases:
            if test_case.name in test_names:
                print(f"\n--- {test_case.name} ---")
                case_results = test_case.run()

                for result in case_results.results:
                    suite_results.results.append(result)

        return suite_results