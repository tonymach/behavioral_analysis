# Complete Code Documentation - 6-Digit Sequence AR Memory Game

## Overview
This system analyzes data from an AR memory game where users memorize 6-digit sequences and place virtual birds at stations with varying control schemes. The analysis extracts metrics about memory capacity, control adaptation, scoring strategies, and learning progression.

## Game Flow
1. User clicks red button → 6 digits appear for 8 seconds
2. User visits stations (1-6) in order of the digits shown
3. At each station: birds spawn with direct (circle bath) or inverted (square bath) controls
4. User places birds in color-matched nests
5. Scoring: 1+2+3+4+5+6 = 21 points max (resets on sequence check)

---

## 📁 config/ - Configuration Files

### 📄 config/event_types.py
**Purpose**: Defines all event types that can occur in the game

#### Key Events for Our Game:
- `RED_BUTTON_PRESS (28)`: Starts a new sequence
- `TASK_UPDATE (10)`: 6 digits shown to user
- `SEQUENCE_CHECK (29)`: User checks the sequence (resets multiplier)
- `BIRD_SPAWN (30)`: Birds appear at a station
- `OBJECT_MOVE_START/END (4/6)`: User grabs/releases bird
- `CORRECT/INCORRECT_PLACEMENT (11/12)`: Placement result
- `SCORE_CHANGE (13)`: Points added
- `MULTIPLIER_CHANGE (14)`: Multiplier updated

#### Event Groups:
- `SEQUENCE_EVENTS`: Red button, task update, sequence check
- `CONTROL_EVENTS`: Bird spawn, control type changes
- `MOVEMENT_EVENTS`: Object manipulation tracking

#### Functions:
- `get_event_name(event_type)`: Converts event number to readable name
  - Input: Integer or EventType
  - Output: String name (e.g., "RED_BUTTON_PRESS")

### 📄 config/constants.py
**Purpose**: Global constants and configuration settings

#### Game Parameters:
- `NUM_STATIONS = 6`: We have 6 stations
- `SEQUENCE_LENGTH = 6`: Always 6 digits
- `MENU_BUTTON_CODE = 18`: Menu button event type

#### Time Windows:
- `PRE_EVENT_WINDOW = 2.0`: Look 2 seconds before events
- `POST_EVENT_WINDOW = 5.0`: Look 5 seconds after events

#### Performance Thresholds:
- `HIGH_PERFORMER_THRESHOLD = 0.80`: 80% success = high performer
- `FREQUENT_CHECKER_THRESHOLD = 0.75`: Top 25% of checkers

#### File Paths:
- `BASE_PATH`: Root directory for data
- `OUTPUT_PATH`: Where to save results
- `CACHE_PATH`: Cache directory for processed data

---

## 📁 core/ - Core Processing Modules

### 📄 core/data_structures.py
**Purpose**: The fundamental data objects that represent game elements

#### BirdSpawn
Represents birds appearing at a station:
```python
BirdSpawn:
├── station_id: int (1-6)
├── bird_count: int (1-3)
├── bird_colors: List[str] (e.g., ['red', 'blue'])
├── bath_color: Optional[str] (for multi-bird)
├── bath_shape: str ('circle' or 'square')
├── control_type: str ('direct' or 'inverted')
└── spawn_time: float
```

#### StationCompletion
Single station visit and completion:
```python
StationCompletion:
├── station_id: int (which station)
├── sequence_position: int (1st, 2nd... 6th in sequence)
├── bird_spawn: BirdSpawn (details above)
├── start_time: float (arrived at station)
├── grab_time: float (grabbed bird)
├── complete_time: float (placed bird)
├── success: bool (correct placement?)
├── bird_selected: str (which bird color)
├── target_nest: str (which nest targeted)
├── movement_duration: float
├── movement_distance: float
├── movement_efficiency: float (0-1)
├── checked_before: bool (did they check sequence?)
└── errors_before: int (previous errors)

Properties:
  - reaction_time: grab_time - start_time
  - total_time: complete_time - start_time
```

#### SequenceAttempt
Complete 6-digit sequence attempt:
```python
SequenceAttempt:
├── sequence_id: str (unique ID)
├── digits: List[int] ([3,1,5,2,6,4] - the 6 digits shown)
├── button_press_time: float (red button)
├── sequence_show_time: float (digits appear)
├── sequence_hide_time: float (digits disappear, +8 sec)
├── completions: List[StationCompletion]
├── check_times: List[float] (when checked)
├── check_positions: List[int] (at which position)
├── score_changes: List[Dict]
└── multiplier_changes: List[Dict]

Properties:
  - num_completed: How many stations done
  - num_correct: How many correct
  - max_streak: Longest run without checking
  - total_score: Points earned (max 21)
  - efficiency: score/21

Methods:
  - get_control_performance(): Direct vs inverted stats
  - get_position_performance(): Performance by position 1-6
```

#### SessionData
Full session container:
```python
SessionData:
├── participant_id: str
├── session_id: str
├── sequences: List[SequenceAttempt]
└── aggregated metrics

Methods:
  - get_learning_curve(): Performance over time
```

### 📄 core/sequence_tracker.py
**Purpose**: Extracts 6-digit sequences from raw events

#### Key Functions:

**`extract_sequences()`**
- **Input**: Raw events DataFrame
- **Output**: List[SequenceAttempt]
- **Process**:
  1. Finds RED_BUTTON_PRESS or TASK_UPDATE events
  2. Extracts the 6 digits
  3. Tracks all completions until next sequence
  4. Links checks, scores, multipliers

**`_build_sequence(start_event, seq_index)`**
- Constructs a complete SequenceAttempt object
- Finds all station completions
- Tracks checking behavior
- Extracts scoring events

**`_extract_completions(sequence)`**
- Finds all bird spawns and placements
- Matches them to create StationCompletion objects
- Determines which station and position

**`calculate_multiplier_at_time(time, sequence)`**
- **Input**: Time point and sequence
- **Output**: Multiplier value (1-6)
- Tracks progression: 1→2→3→4→5→6
- Resets on check

**`get_checking_patterns()`**
- Analyzes checking strategies across all sequences
- Returns: proportions of never/always/strategic/panic checking

### 📄 core/event_processor.py
**Purpose**: High-level event processing and analysis

#### Key Functions:

**`get_sequences()`**
- Creates SequenceTracker if needed
- Returns all SequenceAttempt objects
- This is the main entry point for sequence data

**`get_menu_button_presses()`**
- Filters for BUTTON_PRESS events
- Checks Data['MenuButton'] > 0.5
- Returns DataFrame of menu presses

**`get_sequence_checks()`**
- Combines SEQUENCE_CHECK events + menu presses during sequences
- Returns all checking events

**`analyze_control_adaptation()`**
- Aggregates performance by control type
- Calculates adaptation ratio (inverted/direct success)
- Returns comprehensive control metrics

**`get_multiplier_progression()`**
- Tracks multiplier value over time
- Returns DataFrame with time, position, multiplier, success

### 📄 core/data_loader.py
**Purpose**: Loads JSONL event files from disk

#### Key Functions:

**`load_events(participant, session)`**
- **Input**: 'FAR6', 'I1'
- **Output**: DataFrame with columns: Timestamp, Type, Data, RelativeTime
- Process:
  1. Reads all data_*.txt files in session folder
  2. Parses each line as JSON
  3. Converts timestamps to datetime
  4. Calculates RelativeTime from session start

**`load_continuous(events_df)`**
- Extracts DEVICE_STATS events
- Parses nested data for HMD, controller, eye tracking
- Returns DataFrame with continuous metrics

**`get_participants()`**
- Scans for FAR* folders
- Returns list of participant IDs

---

## 📁 metrics/ - Analysis Modules

### 📄 metrics/working_memory.py
**Purpose**: Analyzes memory capacity and strategies

#### Key Functions:

**`calculate_memory_spans()`**
- **Returns**: List[MemorySpan]
- Identifies check-free periods
- Calculates success rate per span

**`analyze_sequence_positions()`**
- Analyzes performance at each position (1-6)
- Detects serial position effects:
  - `classic_u_shape`: Better at beginning and end
  - `primacy_only`: Better at beginning
  - `recency_only`: Better at end

**`calculate_decay_patterns()`**
- Analyzes how memory decays over time
- Returns decay type: rapid/gradual/stable/improvement

**`calculate_effective_memory_span()`**
- **Returns**: Float (average items remembered)
- Weights span length by success rate
- Key metric for memory capacity

**`identify_chunking_patterns()`**
- Detects if user groups digits (2-2-2 or 3-3)
- Returns dominant chunking pattern

**`analyze_checking_strategy_impact()`**
- Groups sequences by checking strategy:
  - `never_check`: Goes for max points
  - `early_check`: Checks at positions 1-2
  - `middle_check`: Checks at positions 3-4
  - `late_check`: Checks at positions 5-6
  - `frequent_check`: Checks ≥3 times

### 📄 metrics/control_adaptation.py
**Purpose**: Analyzes adaptation to direct vs inverted controls

#### ControlMetrics Class:
```python
- control_type: 'direct' or 'inverted'
- success_rate: Proportion successful
- avg_completion_time: Average time
- avg_movement_efficiency: Path efficiency
- recovery_time: Time to recover from error
- learning_rate: Improvement over time
```

#### Key Functions:

**`analyze_direct_performance()`**
- Returns ControlMetrics for circle baths
- Baseline performance metrics

**`analyze_inverted_performance()`**
- Returns ControlMetrics for square baths
- Shows adaptation challenge

**`calculate_adaptation_rate()`**
- **Returns**: Float (0-1)
- Ratio: inverted_success / direct_success
- 1.0 = perfect adaptation

**`identify_control_confusion_events()`**
- Finds errors after control switches
- Key for understanding adaptation failures

**`get_adaptation_curve()`**
- Time series of performance for both controls
- Finds crossover point

**`analyze_first_exposure_impact()`**
- Measures shock of first inverted control
- Returns performance drop and recovery time

### 📄 metrics/scoring_analysis.py
**Purpose**: Analyzes scoring patterns and risk/reward behavior

#### ScoringStrategy Class:
```python
- strategy_type: 'aggressive'/'conservative'/'balanced'/'erratic'
- avg_check_position: Where they typically check (1-6)
- check_frequency: Checks per sequence
- multiplier_achievement: Average max multiplier reached
- risk_tolerance: 0-1 (higher = more risk)
```

#### Key Functions:

**`calculate_theoretical_max_score()`**
- Returns: sequences * 21
- Maximum possible if never checking

**`calculate_scoring_efficiency()`**
- actual_score / theoretical_max
- Key performance metric

**`track_multiplier_progression()`**
- Returns DataFrame with multiplier over time
- Shows when checks reset progress

**`analyze_risk_reward_behavior()`**
- Returns:
  - `avg_streak_length`: Stations without checking
  - `max_multiplier_reached`: Highest achieved
  - `points_forfeited`: Lost due to checking
  - `risk_profile`: risk_taker/risk_averse/strategic

**`identify_checking_strategies()`**
- Classifies player strategy:
  - `aggressive`: Rarely checks, goes for 21
  - `conservative`: Frequent checks, safe
  - `balanced`: Strategic checking
  - `erratic`: Inconsistent pattern

**`find_optimal_checking_points()`**
- Calculates where checking maximizes expected score
- Based on success rates at each position

### 📄 metrics/station_analysis.py
**Purpose**: Analyzes performance at each of the 6 stations

#### StationMetrics Class:
```python
- station_id: 1-6
- total_visits: How many times visited
- success_rate: Overall success
- direct_control_performance: Success with circle bath
- inverted_control_performance: Success with square bath
- control_confusion_rate: Errors after control switch
- single_bird_success: 1 bird scenarios
- multi_bird_success: 2-3 bird scenarios
- position_performance: Dict[position→success_rate]
```

#### Key Functions:

**`analyze_stations()`**
- Returns Dict[station_id → StationMetrics]
- Comprehensive metrics per station

**`analyze_digit_station_mapping()`**
- How digits map to stations
- Identifies difficult stations and positions

---

## 📄 sequence_game_analyzer.py - Main Orchestrator

This is the main entry point that ties everything together!

### SequenceGameAnalyzer Class

#### `analyze_participant(participant_id, session_id)`
**The main analysis function!**

**Process Flow:**
```
1. Load Data
   └─> DataLoader.load_session_data()
       └─> Returns: events_df, continuous_df

2. Process Events
   └─> EventProcessor(events_df)
       └─> processor.get_sequences()
           └─> Returns: List[SequenceAttempt]

3. Run All Analyses
   ├─> _analyze_sequences(sequences)
   ├─> _analyze_memory(sequences)
   ├─> _analyze_control_adaptation(sequences)
   ├─> _analyze_scoring(sequences)
   └─> _analyze_stations(sequences)

4. Generate Summary
   └─> _generate_summary(sequences)

5. Return Results Dictionary
```

#### `generate_report(results)`
**Returns**: Human-readable text report

Example output:
```
============================================================
SEQUENCE GAME ANALYSIS REPORT
Participant: FAR6 | Session: I1
============================================================

PERFORMANCE SUMMARY
------------------------------
Total Score: 315/420
Efficiency: 75.0%
Player Profile: Balanced
Learning Trend: Improving

MEMORY PERFORMANCE
------------------------------
Effective Memory Span: 4.2 items
Serial Position Effect: classic_u_shape

CONTROL ADAPTATION
------------------------------
Direct Control Success: 85.0%
Inverted Control Success: 72.0%
Adaptation Rate: 84.7%
```

---

## Data Flow

### Input Structure:
```
FAR6/
└── Intervention/
    └── I1/
        ├── data_001.txt  (JSONL events)
        ├── data_002.txt
        └── ...
```

### Processing Pipeline:
```
1. JSONL Events
   ↓
2. DataLoader.load_events()
   ↓ (DataFrame: Timestamp, Type, Data, RelativeTime)
3. EventProcessor.get_sequences()
   ↓ (List[SequenceAttempt])
4. Various Analyzers
   ↓ (Metrics dictionaries)
5. Results & Report
```

### Key Data Transformations:

**Raw Event** →
```json
{
  "Timestamp": "2024-01-15T10:30:45",
  "Type": 10,
  "Data": {"sequence": [3,1,5,2,6,4]}
}
```

**SequenceAttempt** →
```python
SequenceAttempt(
  sequence_id="seq_0_1234",
  digits=[3,1,5,2,6,4],
  completions=[StationCompletion(...), ...],
  total_score=18,
  efficiency=0.857
)
```

**Analysis Result** →
```python
{
  'scoring_metrics': {
    'total_score': 315,
    'efficiency': 0.75,
    'strategy': {'type': 'balanced', ...}
  },
  'memory_metrics': {...},
  ...
}
```

---

## Usage Examples

### Basic Analysis:
```python
from sequence_game_analyzer import SequenceGameAnalyzer

analyzer = SequenceGameAnalyzer()
results = analyzer.analyze_participant('FAR6', 'I1')
print(f"Score: {results['scoring_metrics']['total_score']}")
```

### Batch Processing:
```python
analyzer = SequenceGameAnalyzer()
for participant in ['FAR1', 'FAR2', 'FAR3']:
    for session in ['I1', 'I2', 'I3']:
        results = analyzer.analyze_participant(participant, session)
        # Save or process results
```

### Custom Analysis:
```python
# Get raw sequences for custom analysis
processor = EventProcessor(events_df)
sequences = processor.get_sequences()

# Just analyze memory
memory_analyzer = WorkingMemoryAnalyzer(sequences)
memory_span = memory_analyzer.calculate_effective_memory_span()
```

---

## Output Metrics Summary

### Sequence Metrics
- Total sequences attempted
- Completion rate (stations visited / 6)
- Average accuracy
- Total score and efficiency

### Memory Metrics
- Effective memory span (weighted by success)
- Serial position effects
- Memory decay patterns
- Chunking strategies
- Checking strategy impact

### Control Adaptation Metrics
- Direct vs inverted success rates
- Adaptation rate (inverted/direct ratio)
- Control confusion events
- First exposure impact
- Switching costs
- Learning curves

### Scoring Metrics
- Total vs theoretical maximum
- Scoring efficiency
- Risk tolerance
- Multiplier statistics
- Optimal checking points

### Station Metrics
- Per-station success rates
- Control-specific performance
- Single vs multi-bird success
- Color error patterns

---

## Player Profiles

The system identifies four main player strategies:

1. **Risk Taker**
   - Rarely checks sequence
   - Goes for maximum multiplier
   - High risk tolerance
   - Variable performance

2. **Cautious**
   - Frequently checks
   - Prioritizes accuracy over score
   - Low risk tolerance
   - Consistent performance

3. **Balanced**
   - Strategic checking
   - Optimizes score vs accuracy
   - Moderate risk tolerance
   - Good overall performance

4. **Adaptive**
   - Changes strategy based on performance
   - Learns optimal approach
   - Improves over session