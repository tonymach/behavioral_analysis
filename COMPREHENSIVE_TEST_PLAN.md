# Comprehensive Test Plan - Code & Data Validation

## Part A: Core Game Logic Tests (from TEST_PLAN.md)
- Score calculation
- Sequence tracking
- Task configuration
- Menu position detection

## Part B: Data Quality & Sanity Checks

### 1. Temporal Consistency Tests
**Goal**: Ensure time makes sense

#### Test B1A: Chronological Order
```python
def test_chronological_order(events):
    """Events should be in time order."""
    for i in range(1, len(events)):
        assert events[i]['RelativeTime'] >= events[i-1]['RelativeTime']
        assert events[i]['Timestamp'] >= events[i-1]['Timestamp']
```

#### Test B1B: Human-Realistic Timing
```python
def test_human_reaction_times(completion):
    """Reaction times should be human-possible."""
    # Humans can't react faster than ~150ms
    assert completion.reaction_time > 0.15 or completion.reaction_time is None

    # Can't complete station in under 1 second
    assert completion.total_time > 1.0

    # Can't move faster than ~2 m/s in VR
    if completion.movement_distance and completion.movement_duration:
        velocity = completion.movement_distance / completion.movement_duration
        assert velocity < 2.0
```

#### Test B1C: Session Duration
```python
def test_session_duration(events):
    """Session should be ~20 minutes."""
    duration = events['RelativeTime'].max()
    assert 15*60 < duration < 25*60  # 15-25 minutes reasonable
```

### 2. Completeness Tests
**Goal**: Ensure we're not missing critical data

#### Test B2A: Required Event Types
```python
def test_has_required_events(events):
    """Every session needs certain events."""
    event_types = set(events['Type'].unique())

    required = {
        EventType.TASK_UPDATE,  # Must show sequences
        EventType.CORRECT_PLACEMENT,  # At least some success
        EventType.SCORE_CHANGE  # Must track score
    }

    assert required.issubset(event_types)
```

#### Test B2B: Orphaned Events
```python
def test_no_orphaned_events(events):
    """Every START should have an END."""
    starts = events[events['Type'] == EventType.OBJECT_MOVE_START]
    ends = events[events['Type'] == EventType.OBJECT_MOVE_END]

    # Should be roughly equal (some tolerance for edge cases)
    assert abs(len(starts) - len(ends)) < 5
```

#### Test B2C: Complete Sequences
```python
def test_sequence_completeness(sequence):
    """Sequences should have expected structure."""
    # Should have 6 digits
    assert len(sequence.digits) == 6

    # Should have some completions (unless user quit)
    if sequence.end_time:
        assert len(sequence.completions) > 0

    # Completions shouldn't exceed 6
    assert len(sequence.completions) <= 6
```

### 3. Data Integrity Tests
**Goal**: Catch impossible states

#### Test B3A: Valid Ranges
```python
def test_valid_ranges(sequence):
    """All values in valid ranges."""
    # Digits must be 1-6
    assert all(1 <= d <= 6 for d in sequence.digits)

    # Multiplier can't exceed 6
    for change in sequence.multiplier_changes:
        assert change.get('value', 0) <= 6

    # Score can't exceed 21 per sequence
    assert sequence.total_score <= 21

    # Success rate must be 0-1
    rate = sequence.num_correct / sequence.num_completed if sequence.num_completed else 0
    assert 0 <= rate <= 1
```

#### Test B3B: Logical Consistency
```python
def test_logical_consistency(completion):
    """States should be logically consistent."""
    # Can't have grab_time without start_time
    if completion.grab_time:
        assert completion.start_time is not None
        assert completion.grab_time > completion.start_time

    # Can't succeed without completing
    if completion.success:
        assert completion.complete_time is not None

    # Movement efficiency should be <= 1
    assert completion.movement_efficiency <= 1.0
```

#### Test B3C: Score Monotonicity
```python
def test_score_never_decreases(events):
    """Score should NEVER decrease - only increase or stay same."""
    score_events = events[events['Type'] == EventType.SCORE_CHANGE].sort_values('RelativeTime')

    previous_score = 0
    for _, event in score_events.iterrows():
        if isinstance(event['Data'], dict):
            current_score = event['Data'].get('NewScore', event['Data'].get('TotalScore', 0))

            # Score must be >= previous score
            assert current_score >= previous_score, f"Score decreased from {previous_score} to {current_score} at time {event['RelativeTime']}"

            previous_score = current_score

    return True
```

#### Test B3D: Score Increment Validation
```python
def test_score_increments(sequence):
    """Score should only increase by valid amounts (1-6 points)."""
    score_changes = sequence.score_changes

    for i, change in enumerate(score_changes):
        if i > 0:
            prev_score = score_changes[i-1].get('NewScore', 0)
            curr_score = change.get('NewScore', 0)
            increment = curr_score - prev_score

            # Score can only increase by 0 (error) or 1-6 (success with multiplier)
            assert increment in [0, 1, 2, 3, 4, 5, 6], f"Invalid score increment: {increment}"

            # If increment > 0, there should be a success
            if increment > 0:
                # Find the completion that caused this score
                completion_time = change.get('Time', change.get('RelativeTime'))
                recent_completion = next((c for c in sequence.completions
                                        if abs(c.complete_time - completion_time) < 1.0), None)
                assert recent_completion and recent_completion.success
```

## Part C: Analysis Pipeline Tests

### 1. Calculation Accuracy
**Goal**: Verify our calculations are correct

#### Test C1A: Score Calculation
```python
def test_score_calculation(sequence):
    """Verify score matches sum of points earned."""
    calculated_score = 0
    multiplier = 1

    for completion in sequence.completions:
        if completion.checked_before:
            multiplier = 1
        if completion.success:
            calculated_score += multiplier
            multiplier = min(multiplier + 1, 6)

    assert calculated_score == sequence.total_score
```

#### Test C1B: Memory Span Calculation
```python
def test_memory_span(analyzer):
    """Memory span should match actual performance."""
    span = analyzer.calculate_effective_memory_span()

    # Should be between 0 and 6
    assert 0 <= span <= 6

    # If they never check, span should be ~6
    if all(s.num_checks == 0 for s in analyzer.sequences):
        assert span > 4  # Should be high
```

#### Test C1C: Control Adaptation
```python
def test_adaptation_rate(analyzer):
    """Adaptation rate should be ratio of performances."""
    metrics = analyzer.analyze_control_adaptation()

    # If no inverted controls, adaptation should be 0
    if metrics['inverted']['total_attempts'] == 0:
        assert metrics['adaptation_ratio'] == 0

    # Adaptation can't exceed 1.0
    assert metrics['adaptation_ratio'] <= 1.0
```

### 2. Edge Case Handling
**Goal**: System shouldn't crash on weird data

#### Test C2A: Empty Data
```python
def test_empty_handling():
    """Should handle empty datasets gracefully."""
    analyzer = SequenceGameAnalyzer()

    # Empty events
    results = analyzer.analyze_participant('FAKE', 'NONE')
    assert results == {} or 'error' in results

    # No sequences
    processor = EventProcessor(pd.DataFrame())
    assert processor.get_sequences() == []
```

#### Test C2B: Single Event Types
```python
def test_single_event_type(events):
    """Should handle files with only one event type."""
    # Only DEVICE_STATS events
    device_only = events[events['Type'] == EventType.DEVICE_STATS]
    processor = EventProcessor(device_only)

    # Should return empty sequences, not crash
    assert processor.get_sequences() == []
```

#### Test C2C: Extreme Values
```python
def test_extreme_values():
    """Should handle extreme but valid values."""
    # Very long sequence (user took 5 minutes)
    long_completion = StationCompletion(
        total_time=300.0,  # 5 minutes
        success=True
    )
    assert long_completion.total_time == 300.0

    # Perfect player
    perfect_seq = SequenceAttempt(total_score=21, num_completed=6)
    assert perfect_seq.efficiency == 1.0
```

## Part D: Statistical Validity Tests

### 1. Distribution Tests
**Goal**: Check if metrics make statistical sense

#### Test D1A: Performance Distribution
```python
def test_performance_distribution(all_participants):
    """Success rates should be normally distributed."""
    success_rates = [p.success_rate for p in all_participants]

    # Most people between 50-90%
    assert 0.5 < np.median(success_rates) < 0.9

    # Standard deviation reasonable
    assert 0.1 < np.std(success_rates) < 0.3
```

#### Test D1B: Learning Effects
```python
def test_learning_effects(sequences):
    """Later sequences should be better than earlier."""
    first_half = sequences[:len(sequences)//2]
    second_half = sequences[len(sequences)//2:]

    first_scores = [s.efficiency for s in first_half]
    second_scores = [s.efficiency for s in second_half]

    # Second half should be better (or at least not worse)
    assert np.mean(second_scores) >= np.mean(first_scores) * 0.9
```

### 2. Outlier Detection
**Goal**: Flag suspicious data

#### Test D2A: Impossible Performance
```python
def test_impossible_performance(sequence):
    """Flag superhuman performance."""
    # Perfect score without any checks is suspicious
    if sequence.total_score == 21 and sequence.num_checks == 0:
        if sequence.num_completed == 6:
            # Flag for review - could be testing/cheating
            assert sequence.flag_for_review == True
```

#### Test D2B: Consistent Failure
```python
def test_consistent_failure(participant):
    """Flag if someone fails everything."""
    if participant.overall_success_rate < 0.1:
        # Might indicate technical issues
        assert participant.flag_technical_issue == True
```

## Part E: Cross-Validation Tests

### 1. Internal Consistency
**Goal**: Different metrics should align

#### Test E1A: Score vs Success Rate
```python
def test_score_success_correlation(results):
    """High scores should correlate with high success."""
    score = results['scoring_metrics']['total_score']
    success = results['sequence_metrics']['avg_accuracy']

    # If high score, should have decent success
    if score > 300:  # High score
        assert success > 0.6  # Should have >60% accuracy
```

#### Test E1B: Checking vs Memory Span
```python
def test_checking_memory_correlation(results):
    """Frequent checkers should have lower memory spans."""
    check_rate = results['sequence_metrics']['avg_checks_per_sequence']
    memory_span = results['memory_metrics']['effective_memory_span']

    # High checking should mean lower memory span
    if check_rate > 3:
        assert memory_span < 4
```

### 2. Event Count Validation
**Goal**: Event counts should make sense

#### Test E2A: Placement vs Movement
```python
def test_placement_movement_ratio(events):
    """Should have movements for each placement."""
    placements = len(events[events['Type'].isin([
        EventType.CORRECT_PLACEMENT,
        EventType.INCORRECT_PLACEMENT
    ])])

    movements = len(events[events['Type'] == EventType.OBJECT_MOVE_START])

    # Should be roughly equal
    assert 0.8 < (placements / movements) < 1.2
```

## Part F: Performance Tests

### 1. Processing Speed
```python
def test_processing_speed():
    """Analysis should complete in reasonable time."""
    import time

    start = time.time()
    analyzer = SequenceGameAnalyzer()
    results = analyzer.analyze_participant('FAR6', 'I1')
    duration = time.time() - start

    # Should process in under 10 seconds
    assert duration < 10
```

### 2. Memory Usage
```python
def test_memory_usage():
    """Shouldn't use excessive memory."""
    import tracemalloc

    tracemalloc.start()
    analyzer = SequenceGameAnalyzer()
    results = analyzer.analyze_participant('FAR6', 'I1')
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # Should use less than 500MB
    assert peak / 1024 / 1024 < 500
```

## Test Execution Priority

### Critical (Run Always):
1. Score calculation correctness
2. Temporal consistency
3. Valid ranges
4. Required events present

### Important (Run Frequently):
1. Human-realistic timing
2. Sequence completeness
3. Logical consistency
4. Memory span calculation

### Nice to Have (Run Periodically):
1. Statistical distributions
2. Performance benchmarks
3. Cross-validation checks

## Automated Test Suite Structure

```python
class TestSuite:
    def run_critical_tests(self, data):
        """Must pass for data to be valid."""
        pass

    def run_quality_tests(self, data):
        """Should pass for good data."""
        pass

    def run_statistical_tests(self, all_data):
        """Population-level checks."""
        pass

    def generate_report(self):
        """Summary of all test results."""
        pass
```