# Test Suite for 6-Digit Sequence Game

## Overview
Modular test suite for validating the 6-digit sequence AR memory game data and analysis pipeline.

## Structure

```
tests/
├── __init__.py                    # Package initialization
├── base.py                        # Base test framework classes
├── test_score_validation.py      # Score & multiplier tests
├── test_sequence_tracking.py     # Sequence extraction tests
├── test_task_configuration.py    # Control type & bird tests
├── test_data_quality.py          # Data integrity tests
├── test_runner.py                # Main test runner
├── synthetic_data.py              # Test data generator
└── README.md                      # This file
```

## Test Categories

### 1. Score Validation
- Score calculation accuracy
- Score monotonicity (never decreases)
- Multiplier progression (1→2→3→4→5→6)
- Multiplier reset on check
- Maximum score constraint (≤21)
- Valid score increments (0-6)

### 2. Sequence Tracking
- Sequence boundary detection
- 6-digit validity (all digits 1-6)
- Sequence completeness
- Completion ownership
- Check position tracking
- Between-station check detection

### 3. Task Configuration
- Control type detection (direct/inverted)
- Bath shape mapping (circle/square)
- Bird configuration completeness
- Bird count distribution (1-3 birds)
- Control switching patterns
- Station-task mapping

### 4. Data Quality
- Temporal consistency
- Human-realistic timing
- Required events present
- Orphaned event detection
- Event data completeness
- Session duration validation
- Data range validation

## Usage

### Command Line Interface

```bash
# Test specific participant/session
python tests/test_runner.py -p FAR6 -s I1

# Test specific categories
python tests/test_runner.py -p FAR6 -s I1 -c score sequence

# Run batch tests
python tests/test_runner.py --batch

# Save results to file
python tests/test_runner.py -p FAR6 -s I1 --save

# Test multiple participants
python tests/test_runner.py --batch -P FAR1 FAR2 FAR3 -S I1 I2
```

### Python API

```python
from tests import run_tests, run_participant_tests

# Test single participant
success = run_participant_tests('FAR6', 'I1')

# Run full test suite
results = run_tests(participant='FAR6', session='I1',
                   categories=['score', 'sequence'])

# Save results
results = run_tests(participant='FAR6', session='I1', save=True)
```

### Creating Custom Tests

```python
from tests.base import TestCase

class MyCustomTests(TestCase):
    def __init__(self):
        super().__init__("My Custom Tests")

    def run(self):
        # Add your test logic
        self.test_something()
        return self.results

    def test_something(self):
        test_name = "Custom Test"

        # Use assertion helpers
        self.assert_equal(actual, expected, test_name)
        self.assert_true(condition, test_name)
        self.assert_in_range(value, 0, 10, test_name)
```

## Test Results

### Result Structure
```json
{
  "participant": "FAR6",
  "session": "I1",
  "timestamp": "2024-01-15T10:30:00",
  "status": "passed|failed|no_data|error",
  "summary": {
    "total": 50,
    "passed": 48,
    "failed": 0,
    "warnings": 2,
    "duration": 3.5
  },
  "failures": [...]
}
```

### Result Types
- **Pass** (✓): Test succeeded
- **Fail** (✗): Test failed, needs attention
- **Warning** (⚠): Potential issue, but not critical
- **Skip** (○): Test skipped due to missing data

## Synthetic Data Generation

Generate test data with known patterns:

```python
from tests.synthetic_data import SyntheticDataGenerator

generator = SyntheticDataGenerator()

# Create perfect sequence (score = 21)
perfect = generator.create_perfect_sequence()

# Create sequence with checks
with_checks = generator.create_sequence_with_checks()

# Create full session
session = generator.generate_full_session(num_sequences=10)

# Save to file
generator.save_to_file(session, "test_session.jsonl")
```

## Test Scenarios

### Perfect Run
- No sequence checks
- All correct placements
- Score = 21 (1+2+3+4+5+6)

### Strategic Checking
- Check at position 3
- Reset multiplier
- Score = 12 (1+2+3+1+2+3)

### With Errors
- Some incorrect placements
- Score depends on success pattern

### Mixed Controls
- Alternating direct/inverted
- Tests control adaptation

## Critical Tests

These tests MUST pass for valid data:
1. Score never decreases
2. Score increments are 0-6
3. Sequence digits are 1-6
4. Max score per sequence ≤ 21
5. Events in chronological order

## Running Tests in CI/CD

```yaml
# Example GitHub Actions workflow
- name: Run Game Tests
  run: |
    python tests/test_runner.py --batch --save

- name: Upload Results
  uses: actions/upload-artifact@v2
  with:
    name: test-results
    path: test_results/*.json
```

## Interpreting Results

### Common Issues

1. **Score Monotonicity Failures**
   - Score decreased between events
   - Check SCORE_CHANGE event ordering

2. **Missing Bird Spawn Data**
   - Control type can't be determined
   - Check BIRD_SPAWN events

3. **Orphaned Completions**
   - Completions outside sequence bounds
   - Check sequence extraction logic

4. **Human Timing Violations**
   - Reaction times < 150ms
   - Might indicate data corruption

## Contributing

When adding new tests:
1. Inherit from `TestCase` base class
2. Implement `run()` method
3. Use provided assertion helpers
4. Add to appropriate test category file
5. Update this README

## Performance Benchmarks

Typical test suite performance:
- Single participant/session: ~2-5 seconds
- Batch (5 participants × 3 sessions): ~30-60 seconds
- Full validation (all participants): ~5-10 minutes