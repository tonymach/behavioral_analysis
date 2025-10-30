# Metrics Module Audit & Integration Strategy

**Date:** 2025-10-01
**Purpose:** Assess existing metrics modules vs actual event data and determine integration path

---

## 🔍 Executive Summary

**KEY FINDING:** The metrics modules ARE relevant and well-designed, BUT they use a different architecture than the dashboard.

**Two Parallel Systems Exist:**

1. **Dashboard System** (pages/\*.py)
   - Uses `UnifiedDataLoader` → raw events (List[Dict])
   - Custom calculations in `data_utils.py`
   - Simple, direct event filtering
   - Works perfectly for current 5 pages

2. **CLI Analysis System** (main.py + metrics/\*.py)
   - Uses `DataLoader` → `EventProcessor` → `SequenceTracker` → `SequenceAttempt` objects
   - Sophisticated metrics modules (10 files, 250KB code)
   - Rich data structures (`BirdSpawn`, `StationCompletion`, etc.)
   - Designed for deep analysis but NOT wired to dashboard

---

## 📦 Metrics Modules Inventory

### ✅ High-Value, Clinically Relevant Modules

#### 1. **control_adaptation.py** (16KB) ⭐⭐⭐
**Purpose:** Analyze direct vs inverted control performance
**Key Features:**
- `ControlAdaptationAnalyzer.analyze_direct_performance()`
- `analyze_inverted_performance()`
- `calculate_adaptation_rate()` - EXACTLY what Hypothesis 1 needs!
- `identify_control_confusion_events()`
- Learning rate calculation
- Movement efficiency tracking

**Relevance to Hypotheses:**
- ✅ **Hypothesis 1:** Early Adaptation Predicts Recovery
- ✅ **Hypothesis 4:** Efficiency Recovers Before Speed (movement metrics)

**Data Structures Expected:**
```python
ControlAdaptationAnalyzer(sequences: List[SequenceAttempt])
# sequences contain:
#   - StationCompletion objects
#   - BirdSpawn with control_type field
#   - Movement metrics (distance, duration, efficiency)
```

**Verdict:** **USE THIS!** Directly relevant to clinical hypotheses.

---

#### 2. **learning_curves.py** (32KB) ⭐⭐⭐
**Purpose:** Extract learning trajectories and skill acquisition patterns
**Key Features:**
- `LearningCurveExtractor.extract_all_curves()`
- Learning phase detection (INITIAL_EXPOSURE, RAPID_IMPROVEMENT, PLATEAU, BREAKTHROUGH, MASTERY)
- Within-session vs across-session learning
- Skill transfer analysis
- Curve fitting (exponential, power law, logistic)

**Relevance to Hypotheses:**
- ✅ **Hypothesis 1:** Early adaptation rate measurement
- ✅ **Hypothesis 2:** Complexity breakdown threshold detection

**Classes:**
```python
class LearningPhase(Enum):
    INITIAL_EXPOSURE
    RAPID_IMPROVEMENT
    REFINEMENT
    PLATEAU
    BREAKTHROUGH
    MASTERY
    OVERLEARNING

class SessionLearning:
    shows_within_session_learning()
    breakthrough_points
    plateau_regions
```

**Verdict:** **HIGH VALUE!** Perfect for longitudinal analysis.

---

#### 3. **error_recovery.py** (33KB) ⭐⭐
**Purpose:** Analyze error detection and recovery patterns
**Key Features:**
- `ErrorRecoveryAnalyzer.analyze_all_errors()`
- Error type classification
- Recovery strategy identification
- Learning from mistakes tracking
- Emotional regulation indicators

**Relevance to Hypotheses:**
- ✅ **Hypothesis 5:** Error Type Evolution

**Classes:**
```python
class RecoveryStrategy(Enum):
    IMMEDIATE_RETRY
    PAUSE_AND_PLAN
    ALTERNATIVE_APPROACH
    SEEK_ASSISTANCE
    PERSIST_INCORRECT
    ABANDON_TASK

class ErrorEvent:
    detection_latency
    error_cascade
    severity
```

**Verdict:** **USE FOR HYPOTHESIS 5!** Exactly what you need.

---

#### 4. **working_memory.py** (16KB) ⭐⭐
**Purpose:** Analyze memory capacity and checking behavior
**Key Features:**
- `WorkingMemoryAnalyzer.analyze_checking_patterns()`
- Memory span estimation
- Check frequency analysis
- Working memory load estimation

**Relevance to Hypotheses:**
- ✅ **Hypothesis 3:** Strategic Checking U-Curve

**Verdict:** **USE THIS!** Perfect for menu checking hypothesis.

---

#### 5. **station_analysis.py** (28KB) ⭐
**Purpose:** Per-station difficulty and performance
**Key Features:**
- Station-by-station completion rates
- Difficulty scoring
- Sequence position effects

**Relevance to Hypotheses:**
- ⚠️ Partial - general difficulty analysis

**Verdict:** **MAYBE USEFUL** for context, not core hypotheses.

---

### 🔬 Research-Grade Modules (Not Immediate Clinical Value)

#### 6. **behavioral_signatures.py** (31KB)
**Purpose:** Multi-dimensional behavioral phenotyping
**Classes:** `CognitiveSignature`, `SpatialSignature`, `VisualSignature`, `MotorSignature`
**Verdict:** **ADVANCED** - Use later for clustering/phenotyping (Roadmap Priority 9)

#### 7. **phenotype_classifier.py** (22KB)
**Purpose:** Classify participants into behavioral phenotypes
**Verdict:** **ADVANCED** - Roadmap Priority 9

#### 8. **temporal_windows.py** (22KB)
**Purpose:** Sliding window analysis
**Verdict:** **UTILITY** - Helper for time-based analysis

#### 9. **uncertainty.py** (12KB)
**Purpose:** Detect cognitive uncertainty markers
**Verdict:** **INTERESTING** - Could supplement error analysis

#### 10. **scoring_analysis.py** (17KB)
**Purpose:** Score optimization strategies
**Verdict:** **CURRENT DASHBOARD COVERS THIS** - Already have efficiency metrics

---

## 🏗️ Architecture Comparison

### Current Dashboard Architecture
```python
# Streamlit page
from core.unified_loader import UnifiedDataLoader

loader = UnifiedDataLoader()
events = loader.load_events(participant, session)  # Returns List[Dict]

# Direct event filtering
type_10_events = [e for e in events if e.get('Type') == 10]
type_11_events = [e for e in events if e.get('Type') == 11]

# Custom calculations
for event in type_10_events:
    data = event.get('Data', {})
    bird_count = data.get('NumberOfBirds')
    # ... calculate metrics
```

### CLI Analysis Architecture
```python
# main.py
from core.data_loader import DataLoader
from core.event_processor import EventProcessor

loader = DataLoader()
events_df = loader.load_events(participant, session)  # Returns DataFrame

processor = EventProcessor(events_df)
sequences = processor.get_sequences()  # Returns List[SequenceAttempt]

# Rich data structures
for seq in sequences:
    for completion in seq.completions:
        control_type = completion.bird_spawn.control_type  # 'direct' or 'inverted'
        success = completion.success
        movement_efficiency = completion.movement_efficiency
        # ... sophisticated analysis
```

### Key Differences

| Aspect | Dashboard | CLI Analysis |
|--------|-----------|--------------|
| **Data Loader** | `UnifiedDataLoader` | `DataLoader` |
| **Event Format** | `List[Dict]` | `DataFrame` |
| **Processing** | Direct filtering | `EventProcessor` → `SequenceTracker` |
| **Data Structures** | Raw events | `SequenceAttempt`, `StationCompletion`, `BirdSpawn` |
| **Metrics** | Custom in `data_utils.py` | Sophisticated modules |
| **Complexity** | Simple, direct | Rich, structured |

---

## 🤔 The Integration Question

**Do we bridge the two systems or keep them separate?**

### Option A: Convert Dashboard to Use Metrics Modules (HIGH RISK)
**Approach:** Refactor dashboard to use `EventProcessor` → metrics modules

**Pros:**
- Leverage sophisticated metrics code
- Consistent analysis across CLI and dashboard
- Rich data structures enable complex queries

**Cons:**
- Major refactor of working dashboard
- Risk breaking existing pages
- `DataLoader` vs `UnifiedDataLoader` compatibility unknown
- High development time (days)

**Risk:** 🔴 **HIGH** - Could break everything

---

### Option B: Create Adapter Layer (MEDIUM RISK)
**Approach:** Build bridge functions that convert events → data structures

```python
# pages/hypothesis_utils.py

from core.event_processor import EventProcessor
from metrics.control_adaptation import ControlAdaptationAnalyzer

def get_control_adaptation_metrics(events: List[Dict]) -> Dict:
    """
    Adapter: Convert unified loader events → EventProcessor format → metrics
    """
    # Convert List[Dict] to DataFrame
    df = pd.DataFrame(events)

    # Use EventProcessor
    processor = EventProcessor(df)
    sequences = processor.get_sequences()

    # Run metrics analysis
    analyzer = ControlAdaptationAnalyzer(sequences)
    direct_metrics = analyzer.analyze_direct_performance()
    inverted_metrics = analyzer.analyze_inverted_performance()

    return {
        'adaptation_rate': analyzer.calculate_adaptation_rate(),
        'direct_success_rate': direct_metrics.success_rate,
        'inverted_success_rate': inverted_metrics.success_rate,
        # ... etc
    }
```

**Pros:**
- Keep dashboard architecture intact
- Use metrics modules where valuable
- Gradual integration
- Can test/validate incrementally

**Cons:**
- Extra conversion layer
- Some overhead
- Need to ensure data compatibility

**Risk:** 🟡 **MEDIUM** - Testable, reversible

---

### Option C: Cherry-Pick Logic, Rewrite for Dashboard (LOW RISK)
**Approach:** Read metrics modules for algorithms, rewrite in dashboard style

```python
# pages/clinical_hypotheses.py

def calculate_adaptation_rate(events: List[Dict]) -> float:
    """
    Inspired by metrics/control_adaptation.py but simplified for dashboard
    """
    # Filter for placement events
    placements = [e for e in events if e.get('Type') in [11, 12]]

    # Get control type from Type 4 events
    control_types = {}
    for e in events:
        if e.get('Type') == 4:  # OBJECT_MOVE_START
            data = e.get('Data', {})
            is_mirrored = data.get('IsMirrored', False)
            control_types[e.get('RelativeTime')] = 'inverted' if is_mirrored else 'direct'

    # Calculate success rates
    direct_success = 0
    direct_total = 0
    inverted_success = 0
    inverted_total = 0

    for placement in placements:
        # Find closest control type event
        placement_time = placement.get('RelativeTime', 0)
        control = 'direct'  # default
        # ... match control type

        if control == 'direct':
            direct_total += 1
            if placement.get('Type') == 11:  # CORRECT
                direct_success += 1
        else:
            inverted_total += 1
            if placement.get('Type') == 11:
                inverted_success += 1

    direct_rate = direct_success / direct_total if direct_total > 0 else 0
    inverted_rate = inverted_success / inverted_total if inverted_total > 0 else 0

    adaptation_rate = inverted_rate / direct_rate if direct_rate > 0 else 0
    return min(adaptation_rate, 1.0)
```

**Pros:**
- Zero risk to existing code
- Full control over implementation
- Match existing dashboard style
- Easy to understand and debug

**Cons:**
- Duplicate logic (maintain two versions)
- Lose sophistication of metrics modules
- More code to write

**Risk:** 🟢 **LOW** - Safe, proven pattern

---

## ✅ RECOMMENDED STRATEGY

### Phase 1: Start with Option C (LOW RISK) + Write Unit Tests
1. **Build Hypothesis 1 using dashboard style**
   - Read `control_adaptation.py` for algorithm ideas
   - Implement simplified version in `pages/clinical_hypotheses.py`
   - **Write unit test FIRST** to validate logic
   - Test with real participant data

2. **Write unit tests for each hypothesis as you build**
   - Create `tests/test_hypothesis_1.py`
   - Use synthetic data from `tests/synthetic_data.py`
   - Test edge cases (no data, all errors, perfect performance)

### Phase 2: Attempt Option B (ADAPTER) if Option C works
3. **Once 1 hypothesis works, try adapter approach**
   - Create `pages/hypothesis_utils.py` with adapter functions
   - Test if `EventProcessor` works with `UnifiedDataLoader` events
   - If successful: Use metrics modules for remaining hypotheses
   - If fails: Continue with Option C pattern

### Phase 3: Unit Tests for Full Pipeline
4. **After all 5 hypotheses work**
   - Write integration tests (`tests/test_clinical_hypotheses.py`)
   - Test with all participants
   - Validate correlations with questionnaire data

---

## 📋 Implementation Priority with TDD Approach

### Week 1: Hypothesis 1 + Tests
**Day 1-2:**
1. ✅ Write `tests/test_hypothesis_1_early_adaptation.py`
   - Test: Inverted control detection
   - Test: Success rate calculation
   - Test: Adaptation rate formula
   - Test: Correlation with questionnaire data

2. ✅ Implement Hypothesis 1 (make tests pass)
   - Create `pages/clinical_hypotheses.py`
   - Build early adaptation metrics (sessions 1-3)
   - Calculate final outcome (session 12+)
   - Correlation analysis

3. ✅ Test with real data
   - Run on FAR1, FAR2, FAR7 (known good data)
   - Validate results make clinical sense

**Day 3:**
4. ✅ Try adapter approach
   - Create `pages/hypothesis_utils.py`
   - Test `EventProcessor` compatibility
   - If works: Refactor to use `ControlAdaptationAnalyzer`
   - If fails: Document why, continue with custom implementation

### Week 2: Hypotheses 2-5 + Tests
**Day 4-5:**
5. ✅ Hypothesis 2: Complexity Breakdown + Tests
   - Write `tests/test_hypothesis_2_complexity.py`
   - Implement (use `learning_curves.py` logic or custom)

**Day 6:**
6. ✅ Hypothesis 3: Checking U-Curve + Tests
   - Write `tests/test_hypothesis_3_checking.py`
   - Implement (use `working_memory.py` logic)

**Day 7:**
7. ✅ Hypothesis 4: Efficiency vs Speed + Tests
   - Write `tests/test_hypothesis_4_efficiency.py`
   - Implement

**Day 8:**
8. ✅ Hypothesis 5: Error Evolution + Tests
   - Write `tests/test_hypothesis_5_errors.py`
   - Implement (use `error_recovery.py` logic)

### Week 3: Integration + Full Test Suite
9. ✅ Write `tests/test_clinical_hypotheses_integration.py`
   - Test all 5 hypotheses together
   - Test with all participants
   - Test questionnaire correlation

10. ✅ Dashboard polish
    - Add to navigation
    - Improve visualizations
    - Export results

---

## 🎯 Decision Matrix

| Hypothesis | Relevant Metrics Module | Use Adapter? | Custom Implementation? |
|------------|------------------------|--------------|------------------------|
| **1. Early Adaptation** | `control_adaptation.py` ⭐⭐⭐ | **TRY YES** | Fallback |
| **2. Complexity Breakdown** | `learning_curves.py` ⭐⭐⭐ | **TRY YES** | Fallback |
| **3. Checking U-Curve** | `working_memory.py` ⭐⭐ | **TRY YES** | Fallback |
| **4. Efficiency vs Speed** | `control_adaptation.py` (partial) | Maybe | **CUSTOM** (simpler) |
| **5. Error Evolution** | `error_recovery.py` ⭐⭐⭐ | **TRY YES** | Fallback |

---

## 🧪 Test-Driven Development Strategy

### Test Structure
```
tests/
├── test_clinical_hypotheses/
│   ├── test_hypothesis_1_early_adaptation.py
│   ├── test_hypothesis_2_complexity.py
│   ├── test_hypothesis_3_checking.py
│   ├── test_hypothesis_4_efficiency.py
│   ├── test_hypothesis_5_errors.py
│   └── test_integration.py
├── fixtures/
│   ├── sample_events_inverted_control.json
│   ├── sample_events_checking_pattern.json
│   └── sample_questionnaire_data.csv
└── test_runner.py
```

### Example Test (Hypothesis 1)
```python
# tests/test_clinical_hypotheses/test_hypothesis_1_early_adaptation.py

import pytest
from pages.clinical_hypotheses import calculate_early_adaptation_rate

def test_perfect_adaptation():
    """Test participant who adapts perfectly to inverted controls"""
    events = load_fixture('perfect_adaptation.json')
    rate = calculate_early_adaptation_rate(events, sessions=[1, 2, 3])
    assert rate == 1.0  # Perfect adaptation

def test_no_adaptation():
    """Test participant who cannot adapt to inverted controls"""
    events = load_fixture('no_adaptation.json')
    rate = calculate_early_adaptation_rate(events, sessions=[1, 2, 3])
    assert 0 <= rate < 0.3  # Poor adaptation

def test_gradual_adaptation():
    """Test participant with gradual improvement"""
    events = load_fixture('gradual_adaptation.json')
    rate = calculate_early_adaptation_rate(events, sessions=[1, 2, 3])
    assert 0.5 <= rate <= 0.9  # Moderate adaptation

def test_missing_data():
    """Test handling of missing inverted control trials"""
    events = load_fixture('missing_data.json')
    rate = calculate_early_adaptation_rate(events, sessions=[1, 2, 3])
    assert rate is None or rate == 0  # Handle gracefully
```

---

## ✅ FINAL RECOMMENDATION

**PRIMARY APPROACH:** Option B (Adapter) with TDD, fallback to Option C

**RATIONALE:**
1. **Metrics modules ARE valuable** - especially `control_adaptation.py`, `learning_curves.py`, `error_recovery.py`
2. **Dashboard architecture is proven** - don't break what works
3. **Adapter is testable** - can validate incrementally
4. **TDD ensures correctness** - write tests first, then implementation
5. **Low risk fallback** - if adapter fails, use custom implementation

**DEVELOPMENT FLOW:**
```
For each hypothesis:
  1. Write unit tests first (TDD)
  2. Try adapter approach with metrics module
  3. If adapter works: Use it
  4. If adapter fails: Custom implementation (Option C)
  5. Ensure tests pass
  6. Move to next hypothesis
```

**ESTIMATED TIME:**
- Phase 1 (Hypothesis 1 + adapter attempt): 8-12 hours
- Phase 2 (Hypotheses 2-5): 16-20 hours
- Phase 3 (Integration + polish): 8-10 hours
- **Total:** 32-42 hours with comprehensive tests

This approach is **HIGH RISK BUT HIGH REWARD** - you get sophisticated metrics if adapter works, but safe fallback if it doesn't.

---

**Ready to proceed with Hypothesis 1 + TDD approach?**

