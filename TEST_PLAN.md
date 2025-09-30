# Essential Test Plan - 6-Digit Sequence Game

## Critical Test Cases

### 1. Score & Multiplier Validation
**Goal**: Verify score calculation matches game rules (1+2+3+4+5+6 = 21)

#### Test 1A: Perfect Run (No Checks)
- User completes all 6 stations without checking
- Expected: Scores = 1, 2, 3, 4, 5, 6 (total 21)
- Verify: Each SCORE_CHANGE matches expected multiplier

#### Test 1B: Check Reset Behavior
- User completes 2 stations (scores 1+2=3)
- User checks sequence (menu button)
- User completes next 2 (should score 1+2=3, NOT 3+4)
- Verify: Multiplier resets to 1 after check

#### Test 1C: Error Impact
- User gets station 3 wrong
- Question: Does multiplier reset? Continue?
- Need to verify actual game behavior

### 2. Sequence Tracking
**Goal**: Always know which 6-digit sequence user is working on

#### Test 2A: Sequence Boundaries
- Track from RED_BUTTON_PRESS → TASK_UPDATE → completions
- Verify: Can identify which sequence each completion belongs to
- Verify: No completions orphaned between sequences

#### Test 2B: Multiple Checks Within Sequence
- User checks at position 2, 4, and 5
- Verify: All checks associated with correct sequence
- Verify: Can reconstruct full sequence despite checks

### 3. Task Configuration Extraction
**Goal**: Know exact task at each station (control type, bird count)

#### Test 3A: Control Type Detection
- For each station visit, extract:
  - Bath shape (circle/square)
  - Control type (direct/inverted)
- Verify: Every completion has control type

#### Test 3B: Bird Configuration
- For each station visit, extract:
  - Number of birds (1, 2, or 3)
  - Bird colors
  - Bath color (for multi-bird)
- Verify: Can determine task difficulty

### 4. Menu Button Position Detection
**Goal**: Know where in sequence when menu pressed

#### Test 4A: Position Tracking
- User at station 3 of sequence [4,2,5,1,6,3]
- User presses menu
- Verify: Can determine they're at position 3
- Verify: Can determine they're at physical station 5

#### Test 4B: Between-Station Checks
- User completes station 2
- User checks while walking to station 3
- Verify: Can detect check happened between stations
- Verify: Know last completed was position 2

## Test Data Requirements

### Minimal Valid Sequence
```
Events needed:
1. RED_BUTTON_PRESS or TASK_UPDATE with digits [3,1,5,2,6,4]
2. For each position:
   - BIRD_SPAWN (bath_shape, bird_count)
   - OBJECT_MOVE_START
   - OBJECT_MOVE_END
   - CORRECT_PLACEMENT or INCORRECT_PLACEMENT
   - SCORE_CHANGE
   - MULTIPLIER_CHANGE (if exists)
3. Optional: SEQUENCE_CHECK events
```

### Edge Cases to Test
1. Sequence with no completions
2. Sequence with partial completions
3. Back-to-back sequences
4. Check before any completions
5. Multiple checks in a row

## Validation Functions Needed

```python
def validate_score_progression(sequence):
    """Verify score follows multiplier rules."""
    expected_score = 0
    multiplier = 1

    for completion in sequence.completions:
        if completion.checked_before:
            multiplier = 1
        if completion.success:
            expected_score += multiplier
            multiplier = min(multiplier + 1, 6)

    assert sequence.total_score == expected_score

def validate_sequence_integrity(sequence):
    """Verify sequence data is complete."""
    assert len(sequence.digits) == 6
    assert all(1 <= d <= 6 for d in sequence.digits)
    assert sequence.sequence_show_time < sequence.sequence_hide_time

def validate_task_extraction(completion):
    """Verify we captured task configuration."""
    assert completion.bird_spawn.control_type in ['direct', 'inverted']
    assert 1 <= completion.bird_spawn.bird_count <= 3
    assert completion.station_id in sequence.digits

def validate_check_position(check_time, sequence):
    """Verify we know position when check occurred."""
    # Find how many stations completed before check
    completed_before = sum(1 for c in sequence.completions
                         if c.complete_time < check_time)
    # This is the position they checked at
    return completed_before + 1
```

## Priority Order

1. **MUST HAVE**: Score calculation correctness
2. **MUST HAVE**: Sequence-completion association
3. **MUST HAVE**: Control type extraction
4. **NICE TO HAVE**: Exact check position
5. **NICE TO HAVE**: Between-station detection

## Next Steps

1. Create synthetic test data matching these scenarios
2. Run validation functions on real data
3. Fix any mismatches between expected and actual
4. Add assertions to main code to catch violations