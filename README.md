# 6-Digit Sequence AR Memory Game Analysis

## Overview
Complete analysis pipeline for the AR memory game where users memorize 6-digit sequences and place virtual birds at stations with varying control schemes.

## Game Description
1. **Sequence Phase**: User clicks red button → 6 digits appear for 8 seconds
2. **Execution Phase**: Visit stations (1-6) in order of digits
3. **At Each Station**:
   - 1-3 birds spawn
   - Circle bath = direct controls, Square bath = inverted controls
   - Place birds in matching colored nests
4. **Scoring**: 1+2+3+4+5+6 = 21 points max (without checking)
   - Menu button shows sequence again but resets multiplier

## Project Structure

```
behavioral_analysis/
│
├── sequence_game_analyzer.py    # Main analyzer class
│
├── config/
│   ├── event_types.py           # Event type definitions (updated)
│   └── constants.py             # Game constants
│
├── core/
│   ├── data_structures.py       # Core data models (NEW)
│   ├── sequence_tracker.py      # 6-digit sequence extraction (NEW)
│   ├── event_processor.py       # Event processing (cleaned)
│   └── data_loader.py           # Data loading utilities
│
├── metrics/
│   ├── working_memory.py        # Memory span analysis (updated)
│   ├── control_adaptation.py    # Direct vs inverted control (NEW)
│   ├── scoring_analysis.py      # Multiplier & risk analysis (NEW)
│   └── station_analysis.py      # Station-specific metrics (updated)
│
└── models/
    └── clinical_predictor.py    # Clinical predictions
```

## Installation

```bash
# Install required packages
pip install pandas numpy scipy matplotlib
```

## Usage

### Basic Analysis

```python
from sequence_game_analyzer import SequenceGameAnalyzer

# Initialize analyzer
analyzer = SequenceGameAnalyzer(base_path="/path/to/data")

# Analyze a participant session
results = analyzer.analyze_participant('FAR6', 'I1')

# Generate report
report = analyzer.generate_report(results)
print(report)
```

### Key Metrics Extracted

#### Sequence Metrics
- Total sequences attempted
- Completion rate (how many stations visited per sequence)
- Accuracy per position (1-6)
- Score efficiency (actual/maximum)

#### Memory Performance
- Effective memory span (items remembered without checking)
- Serial position effects (primacy/recency)
- Decay patterns
- Checking strategy impact

#### Control Adaptation
- Direct control success rate
- Inverted control success rate
- Adaptation rate (inverted/direct ratio)
- Control confusion events
- Switching costs

#### Scoring Analysis
- Total score vs theoretical maximum
- Risk tolerance (checking frequency)
- Multiplier progression
- Optimal checking points
- Learning trends

#### Station Analysis
- Per-station success rates
- Control-specific performance by station
- Single vs multi-bird scenarios
- Color matching errors

## Data Format

### Input: JSONL Event Files
```
/participant_id/Intervention/session_id/data_*.txt
```

### Event Types
- `RED_BUTTON_PRESS (28)`: Sequence initiation
- `TASK_UPDATE (10)`: 6-digit sequence shown
- `SEQUENCE_CHECK (29)`: User checks sequence
- `BIRD_SPAWN (30)`: Birds appear at station
- `CORRECT_PLACEMENT (11)`: Successful placement
- `INCORRECT_PLACEMENT (12)`: Failed placement
- `SCORE_CHANGE (13)`: Score update
- `MULTIPLIER_CHANGE (14)`: Multiplier update

## Key Classes

### SequenceAttempt
Represents a single 6-digit sequence attempt:
- `digits`: The 6 digits shown
- `completions`: Station completion attempts
- `check_times`: When user checked sequence
- `total_score`: Points earned
- `efficiency`: Score/maximum ratio

### StationCompletion
Single station visit:
- `station_id`: Which station (1-6)
- `sequence_position`: Position in sequence (1-6)
- `bird_spawn`: Bird configuration details
- `control_type`: Direct or inverted
- `success`: Whether placement was correct

### BirdSpawn
Bird spawning details:
- `bird_count`: Number of birds (1-3)
- `bath_shape`: Circle (direct) or square (inverted)
- `control_type`: Control scheme

## Player Profiles

The analyzer identifies player strategies:
- **Risk Taker**: Rarely checks, goes for high multipliers
- **Cautious**: Frequently checks, prioritizes accuracy
- **Balanced**: Strategic checking for optimal score
- **Adaptive**: Changes strategy based on performance

## Output

### JSON Results
Complete analysis saved as JSON with all metrics.

### Human-Readable Report
```
PERFORMANCE SUMMARY
Total Score: 315/420
Efficiency: 75.0%
Player Profile: Balanced
Learning Trend: Improving
Perfect Sequences: 3
```

## Removed Components

The following components from the old spatial navigation game have been removed:
- `metrics/path_efficiency.py` - Spatial path analysis
- Old trial definitions
- Spatial pattern detection
- Grid-based station positioning

## Future Enhancements

- [ ] Real-time analysis during gameplay
- [ ] Predictive modeling for next action
- [ ] Adaptive difficulty recommendations
- [ ] Cross-session learning curves
- [ ] Population-level comparisons