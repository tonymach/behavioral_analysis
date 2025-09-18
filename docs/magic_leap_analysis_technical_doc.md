# Magic Leap Data Analysis Technical Documentation

## Overview
This document outlines the Python analysis system for processing Magic Leap AR experiment data collected during the FlightAR intervention study. The system will analyze multi-modal behavioral and physiological data from multiple participants to extract insights about task performance, eye tracking patterns, and user interactions.

## Data Structure

### Directory Organization
```
Flight/
├── FAR[1-8]/                 # Each participant folder
│   ├── Intervention/         # Main intervention data folder
│   │   ├── I[1-16]/         # Individual intervention sessions
│   │   │   ├── data_XXX.txt # JSON event logs (chunked)
│   │   │   ├── lsl_*.json  # Lab Streaming Layer data files
│   │   │   └── *.xdf       # XDF format data files
│   ├── Assessment/
│   ├── Baseline/
│   └── fMRI/
└── behavioral_analysis/      # Analysis output directory
```

### Data File Types

#### 1. Event Log Files (`data_XXX.txt`)
- **Format**: Line-delimited JSON (JSONL)
- **Content**: Game events, device tracking, eye tracking data
- **Structure**: Each line contains:
  ```json
  {
    "Timestamp": "ISO-8601 timestamp",
    "Type": EventType (integer),
    "Data": {event-specific payload}
  }
  ```

#### 2. LSL Stream Files
- `lsl_continuous_*.json`: High-frequency device tracking data (100Hz)
- `lsl_event_*.json`: Discrete game events
- `lsl_eyetracking_*.json`: Eye tracking metrics
- `lsl_game_event_*.json`: Game-specific events

### Event Types (from C# EventLogger)

| Type ID | Event Name | Description |
|---------|------------|-------------|
| 0 | GameStart | Game session initiated |
| 1 | GameEnd | Game session completed |
| 2 | SessionStart | Experiment session started |
| 3 | SessionEnd | Experiment session ended |
| 4 | ObjectMoveStart | Object manipulation began |
| 5 | ObjectMove | Object position update |
| 6 | ObjectMoveEnd | Object manipulation completed |
| 7 | BirdReturn | Bird returned to nest (task specific) |
| 8 | CustomEvent | User-defined event |
| 9 | DeviceStats | Device telemetry snapshot |
| 10 | TaskUpdate | Task state change |
| 11 | CorrectBirdPlacement | Successful task completion |
| 12 | IncorrectBirdPlacement | Task error |
| 13 | ScoreChange | Score update |
| 14 | MultiplierChange | Score multiplier changed |
| 15 | GameStateUpdate | Overall game state change |
| 16 | TandemWalkingStart | Dual-task walking started |
| 17 | TandemWalkingEnd | Dual-task walking ended |
| 18 | ButtonPress | Controller input |
| 19-27 | Assessment Events | Block/trial/hold events for assessment tasks |

### Core Data Structures

#### Device Tracking Data
```python
{
    "Timestamp": datetime,
    "HMDPos": {"x": float, "y": float, "z": float},
    "HMDRot": {"x": float, "y": float, "z": float, "w": float},
    "DevicePos": Vector3,  # Controller position
    "DeviceVel": Vector3,  # Controller velocity
    "DeviceAngVel": Vector3,  # Angular velocity
    "Trigger": float,  # 0-1 trigger pressure
    "GripButton": float,
    "Primary2DAxis": {"x": float, "y": float}
}
```

#### Eye Tracking Data
```python
{
    "IsTracked": bool,
    "GazePosition": Vector3,
    "GazeRotation": Quaternion,
    "GazeDirection": Vector3,
    "GeometricData": [
        {"Eye": "Left/Right", "EyeOpenness": float, "EyeInSkullPosition": Vector3}
    ],
    "PupilData": [
        {"Eye": "Left/Right", "PupilDiameter": float}  # in mm
    ],
    "GazeBehavior": {
        "Type": "Fixation/Saccade/Pursuit",
        "Duration": int,  # nanoseconds
        "Amplitude": float,
        "Velocity": float
    },
    "CurrentGazedObject": str,
    "GazeTimer": float
}
```

## Python Analysis Module Design

### Core Components

#### 1. Data Loader Module (`data_loader.py`)
```python
class MagicLeapDataLoader:
    def __init__(self, base_path: str):
        """Initialize with path to Flight directory"""

    def load_participant(self, participant_id: str) -> ParticipantData:
        """Load all data for a single participant"""

    def load_intervention_session(self, participant_id: str, session_id: str) -> SessionData:
        """Load data from a specific intervention session"""

    def parse_event_log(self, filepath: str) -> pd.DataFrame:
        """Parse JSONL event log file into DataFrame"""

    def parse_lsl_streams(self, session_path: str) -> Dict[str, pd.DataFrame]:
        """Load and align all LSL stream data"""
```

#### 2. Event Processor (`event_processor.py`)
```python
class EventProcessor:
    def __init__(self, event_data: pd.DataFrame):
        """Initialize with event DataFrame"""

    def extract_task_sequences(self) -> List[TaskSequence]:
        """Identify and extract task completion sequences"""

    def calculate_performance_metrics(self) -> Dict:
        """Compute accuracy, reaction times, error rates"""

    def identify_movement_patterns(self) -> MovementMetrics:
        """Analyze object manipulation behaviors"""
```

#### 3. Eye Tracking Analyzer (`eye_tracking.py`)
```python
class EyeTrackingAnalyzer:
    def __init__(self, eye_data: pd.DataFrame):
        """Initialize with eye tracking data"""

    def compute_fixation_metrics(self) -> FixationMetrics:
        """Calculate fixation count, duration, locations"""

    def analyze_saccades(self) -> SaccadeMetrics:
        """Extract saccade amplitude, velocity, direction"""

    def calculate_pupil_dynamics(self) -> PupilMetrics:
        """Analyze pupil diameter changes over time"""

    def create_heatmaps(self) -> np.ndarray:
        """Generate gaze position heatmaps"""
```

#### 4. Movement Analyzer (`movement_analyzer.py`)
```python
class MovementAnalyzer:
    def __init__(self, tracking_data: pd.DataFrame):
        """Initialize with device tracking data"""

    def calculate_head_motion(self) -> HeadMotionMetrics:
        """Compute head position/rotation statistics"""

    def analyze_controller_movements(self) -> ControllerMetrics:
        """Extract reach patterns, velocity profiles"""

    def detect_tremor_patterns(self) -> TremorMetrics:
        """Identify and quantify tremor characteristics"""
```

#### 5. Cross-Participant Analysis (`group_analysis.py`)
```python
class GroupAnalyzer:
    def __init__(self, participants: List[ParticipantData]):
        """Initialize with multiple participant datasets"""

    def compare_performance(self) -> pd.DataFrame:
        """Generate performance comparison metrics"""

    def identify_learning_curves(self) -> Dict:
        """Track improvement across sessions"""

    def cluster_behavior_patterns(self) -> ClusterResults:
        """Identify common behavioral strategies"""
```

### Key Analysis Functions

#### Within-Participant Analyses
1. **Task Performance Tracking**
   - Success rate per session
   - Reaction time distributions
   - Error pattern analysis
   - Score progression

2. **Movement Quality Assessment**
   - Path efficiency metrics
   - Velocity profiles
   - Coordination measures
   - Tremor quantification

3. **Cognitive Load Indicators**
   - Pupil diameter variations
   - Fixation duration changes
   - Gaze entropy
   - Dual-task cost (tandem walking)

4. **Learning Progression**
   - Performance improvement curves
   - Strategy evolution
   - Error reduction rates
   - Efficiency gains

#### Between-Participant Analyses
1. **Performance Clustering**
   - Identify high/low performers
   - Strategy grouping
   - Response pattern classification

2. **Normative Metrics**
   - Population means and variances
   - Percentile rankings
   - Outlier detection

3. **Predictive Modeling**
   - Early performance predictors
   - Intervention response factors
   - Recovery trajectory modeling

### Output Formats

#### Processed Data Exports
```python
# Session summary
{
    "participant_id": str,
    "session_id": str,
    "duration": float,
    "task_count": int,
    "success_rate": float,
    "mean_reaction_time": float,
    "total_distance_moved": float,
    "mean_pupil_diameter": float,
    "fixation_count": int,
    # ... additional metrics
}
```

#### Visualization Outputs
1. Time series plots (performance over sessions)
2. Heat maps (gaze patterns)
3. 3D trajectory plots (movement paths)
4. Statistical comparisons (box plots, violin plots)
5. Correlation matrices (metric relationships)

### Implementation Considerations

#### Data Quality Checks
- Missing data detection and imputation strategies
- Outlier detection algorithms
- Signal quality metrics for eye tracking
- Temporal alignment validation

#### Performance Optimization
- Chunked file reading for large datasets
- Parallel processing for multi-participant analyses
- Caching of processed intermediate results
- Memory-efficient data structures

#### Statistical Methods
- Mixed-effects models for repeated measures
- Time series analysis for temporal patterns
- Machine learning for pattern classification
- Survival analysis for task completion times

### Usage Example

```python
from behavioral_analysis import MagicLeapAnalyzer

# Initialize analyzer
analyzer = MagicLeapAnalyzer(base_path="/Users/.../Flight")

# Load and process single participant
participant = analyzer.load_participant("FAR6")
metrics = participant.compute_all_metrics()

# Cross-participant analysis
all_participants = analyzer.load_all_participants()
group_results = analyzer.compare_participants(all_participants)

# Generate reports
analyzer.create_summary_report(output_dir="behavioral_analysis/reports")
analyzer.export_processed_data(format="csv")
```

## Dependencies

### Required Python Packages
- `pandas>=1.5.0` - Data manipulation
- `numpy>=1.23.0` - Numerical computing
- `scipy>=1.9.0` - Statistical analysis
- `matplotlib>=3.6.0` - Visualization
- `seaborn>=0.12.0` - Statistical plotting
- `plotly>=5.0.0` - Interactive visualizations
- `scikit-learn>=1.2.0` - Machine learning
- `pyxdf>=1.0.0` - XDF file reading (if needed)
- `json` - JSON parsing
- `datetime` - Timestamp handling

### Optional Packages
- `statsmodels` - Advanced statistical modeling
- `pingouin` - Statistical tests
- `mne` - Signal processing utilities
- `opencv-python` - Computer vision for heatmaps

## Next Steps

1. **Data Validation**: Implement data integrity checks
2. **Feature Engineering**: Develop task-specific metrics
3. **Statistical Pipeline**: Create analysis workflows
4. **Visualization Suite**: Build interactive dashboards
5. **Documentation**: Expand with analysis examples
6. **Testing Framework**: Unit tests for all modules