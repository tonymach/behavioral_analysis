# Time Series Analysis & Longitudinal Visualization Plan
## Magic Leap Behavioral Data Analysis

---

## Core Analysis Paradigms

### 1. Event-Centric Time Series Analysis
**Concept**: Align all continuous data streams around discrete behavioral events

```python
# Event windows approach
event_windows = {
    "task_attempt": [-2, +5],  # 2s before, 5s after task start
    "error_moment": [-1, +3],   # 1s before, 3s after error
    "success_event": [-3, +2],  # 3s before, 2s after success
    "gaze_fixation": [-0.5, +1.5]  # 500ms before, 1.5s after fixation
}
```

**Key Metrics to Extract**:
- Pre-event baseline (cognitive preparation)
- Event response latency
- Post-event recovery/stabilization
- Cross-event correlations

### 2. State-Space Representation
**Concept**: Model participant behavior as transitions through discrete states

```
States:
- IDLE: No active task engagement
- SEARCHING: Visual scanning for targets
- REACHING: Controller movement toward object
- MANIPULATING: Active object interaction
- EVALUATING: Decision making
- RECOVERING: Post-error adjustment
```

**Transition Analysis**:
- State duration distributions
- Transition probability matrices
- State-specific performance metrics
- Abnormal state sequences (errors)

### 3. Multi-Scale Temporal Analysis

#### Micro-Scale (10-1000ms)
- Saccade dynamics
- Reaction times
- Tremor frequencies
- Button press patterns

#### Meso-Scale (1-60 seconds)
- Task completion trajectories
- Error-correction cycles
- Attention switching patterns
- Working memory load indicators

#### Macro-Scale (Minutes to Hours)
- Fatigue effects
- Learning consolidation
- Strategy evolution
- Session-wide performance trends

#### Mega-Scale (Days to Weeks)
- Cross-session improvements
- Intervention efficacy
- Long-term retention
- Recovery trajectories

---

## Structured Analysis Approaches

### Approach 1: Hierarchical Event Decomposition

```python
class HierarchicalEventAnalyzer:
    """
    Decompose complex behaviors into nested event hierarchies
    """

    hierarchy = {
        "session": {
            "blocks": {
                "trials": {
                    "subtasks": {
                        "movements": {
                            "microevents": ["saccades", "fixations", "reaches"]
                        }
                    }
                }
            }
        }
    }

    def analyze_level(self, level_name):
        # Extract patterns at each hierarchical level
        # Roll up metrics from micro to macro
        pass
```

**Benefits**:
- Natural behavioral segmentation
- Multi-resolution analysis
- Clear performance attribution
- Scalable complexity

### Approach 2: Continuous Performance Manifold

```python
# Define performance as trajectory through multi-dimensional space
performance_dimensions = [
    "accuracy",           # Task success rate
    "efficiency",         # Path optimality
    "speed",             # Completion time
    "stability",         # Movement smoothness
    "cognitive_load",    # Pupil-derived
    "exploration"        # Visual scanning extent
]

# Track movement through this space over time
# Identify optimal performance regions
# Detect deviation patterns
```

**Visualization**: 3D trajectories with time as animation parameter

### Approach 3: Event-Triggered Ensemble Averaging

```python
def event_triggered_average(data, event_times, window=[-1, 2]):
    """
    Average response patterns across multiple event instances
    """
    aligned_segments = []
    for event_t in event_times:
        segment = data[event_t + window[0] : event_t + window[1]]
        aligned_segments.append(segment)

    ensemble_mean = np.mean(aligned_segments, axis=0)
    ensemble_std = np.std(aligned_segments, axis=0)
    return ensemble_mean, ensemble_std
```

**Applications**:
- Identify consistent response patterns
- Detect learning-related changes
- Compare between conditions
- Extract neural-like ERPs from behavioral data

### Approach 4: Sliding Window Dynamics

```python
class SlidingWindowAnalyzer:
    def __init__(self, window_size=30, step_size=5):
        self.window = window_size  # seconds
        self.step = step_size      # seconds

    def compute_metrics(self, data):
        metrics_timeline = []
        for t in range(0, len(data)-self.window, self.step):
            window_data = data[t:t+self.window]
            metrics = {
                'entropy': calculate_entropy(window_data),
                'complexity': calculate_complexity(window_data),
                'variability': calculate_variability(window_data),
                'efficiency': calculate_efficiency(window_data)
            }
            metrics_timeline.append(metrics)
        return metrics_timeline
```

---

## Longitudinal Tracking Framework

### 1. Session Progression Metrics

```python
session_metrics = {
    "learning_rate": "Δperformance / Δsession",
    "retention": "performance[n] - performance[n-1]",
    "consistency": "1 / variance(performance)",
    "plateau_detection": "sessions where Δ < threshold",
    "breakthrough_moments": "sudden performance jumps"
}
```

### 2. Trajectory Clustering

Group participants by progression patterns:
- **Fast Learners**: Steep initial improvement
- **Slow Steady**: Gradual consistent gains
- **Plateau-Breakthrough**: Periods of stasis then jumps
- **Variable**: High session-to-session variance
- **Non-Responders**: Minimal improvement

### 3. Phase-Based Analysis

```python
intervention_phases = {
    "baseline": [1, 3],      # Sessions 1-3
    "early": [4, 6],         # Sessions 4-6
    "middle": [7, 10],       # Sessions 7-10
    "late": [11, 14],        # Sessions 11-14
    "consolidation": [15, 16] # Sessions 15-16
}

def analyze_phase_transitions():
    # Compare metrics between phases
    # Identify critical transition points
    # Predict future phases from early data
    pass
```

---

## Visualization Strategies

### 1. Stream Plot (River Plot)
```python
# Stacked area chart showing contribution of different event types over time
# Width represents frequency, color represents category
# Shows how behavioral composition changes
```

### 2. Raster Plots with Overlay
```python
# Top: Event raster (dots for discrete events)
# Middle: Continuous metrics (lines)
# Bottom: State bars (colored regions)
# Synchronized time axis
```

### 3. Spiral Plots for Cyclical Patterns
```python
# Map time to spiral radius
# Map metrics to color/height
# Reveals periodic patterns across sessions
```

### 4. Heat Map Matrices
```python
# Rows: Participants
# Columns: Time bins or sessions
# Color: Performance metric
# Dendrograms for clustering
```

### 5. Interactive Dashboard Components

```python
class InteractiveDashboard:
    components = {
        "timeline_slider": "Navigate through session time",
        "event_filter": "Show/hide event types",
        "metric_selector": "Choose displayed metrics",
        "participant_comparison": "Overlay multiple participants",
        "zoom_panels": "Detail view of selected regions",
        "annotation_layer": "Mark important moments"
    }
```

---

## Statistical Approaches

### 1. Change Point Detection
```python
from ruptures import Pelt

def find_behavioral_changes(time_series):
    # Detect when behavior fundamentally shifts
    model = Pelt(model="rbf", min_size=10)
    change_points = model.fit_predict(time_series)
    return change_points
```

### 2. Granger Causality
```python
# Test if one behavioral metric predicts another
# e.g., Does pupil dilation predict errors?
# Does head movement predict success?
```

### 3. Recurrence Analysis
```python
# Identify when behavioral patterns repeat
# Quantify behavioral stability/chaos
# Detect strategy consolidation
```

### 4. Dynamic Time Warping
```python
# Compare behavioral sequences of different lengths
# Find similar patterns despite timing differences
# Match strategies across participants
```

---

## Implementation Priority

### Phase 1: Foundation (Week 1)
1. **Data Parser**: Read and align JSONL streams
2. **Event Detector**: Identify all event types and times
3. **Basic Metrics**: Extract fundamental performance measures
4. **Simple Plots**: Time series of key variables

### Phase 2: Core Analysis (Week 2)
1. **Event Windows**: Implement peri-event analysis
2. **State Detection**: Classify behavioral states
3. **Session Comparison**: Track longitudinal changes
4. **Statistical Tests**: Basic significance testing

### Phase 3: Advanced Features (Week 3)
1. **Multi-scale Analysis**: Implement hierarchical decomposition
2. **Clustering**: Group similar behavioral patterns
3. **Predictive Models**: Forecast performance
4. **Interactive Viz**: Build dashboard

### Phase 4: Insights (Week 4)
1. **Report Generation**: Automated insights
2. **Anomaly Detection**: Flag unusual patterns
3. **Recommendation Engine**: Suggest interventions
4. **Cross-participant Models**: Population-level analysis

---

## Key Insights to Extract

### Clinical/Research Questions
1. **Learning Curves**: How quickly do participants improve?
2. **Error Patterns**: What triggers mistakes?
3. **Fatigue Indicators**: When does performance degrade?
4. **Strategy Evolution**: How do approaches change over time?
5. **Individual Differences**: What distinguishes high performers?
6. **Intervention Efficacy**: Which sessions show most improvement?
7. **Transfer Effects**: Do skills generalize across tasks?
8. **Retention**: How well are gains maintained?

### Behavioral Signatures
- **Pre-error signals**: Patterns preceding mistakes
- **Success predictors**: Behaviors leading to achievement
- **Cognitive load markers**: Indicators of mental effort
- **Flow states**: Periods of optimal performance
- **Recovery patterns**: Post-error adjustment strategies

---

## Example Analysis Pipeline

```python
class MagicLeapTimeSeries:
    def __init__(self, participant_id, session_range):
        self.participant = participant_id
        self.sessions = session_range

    def run_analysis(self):
        # 1. Load and parse data
        data = self.load_session_data()

        # 2. Extract event sequences
        events = self.detect_events(data)

        # 3. Compute continuous metrics
        metrics = self.calculate_metrics(data)

        # 4. Align to events
        aligned = self.event_align(metrics, events)

        # 5. Statistical analysis
        stats = self.run_statistics(aligned)

        # 6. Generate visualizations
        self.create_plots(aligned, stats)

        # 7. Export results
        self.save_results()
```

---

## Next Steps

1. **Pilot Analysis**: Test with one participant's data
2. **Refine Metrics**: Identify most informative measures
3. **Validate Approaches**: Ensure clinical relevance
4. **Scale Up**: Apply to all participants
5. **Iterate**: Refine based on initial findings