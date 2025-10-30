# AR Memory Game Analysis Roadmap

**Purpose:** Comprehensive list of all possible analyses and dashboard pages
**Status:** Planning document - prioritize and implement incrementally

---

## 📊 Current Dashboard Pages (Implemented)

### ✅ 1. Overview
- Cross-participant comparison
- Score progression (initial → final)
- Efficiency metrics (currently using max possible score calculation)
- Learning pattern classification

**Status:** Needs overhaul with task complexity metrics

### ✅ 2. Participant Deep Dive
- Individual session progression
- Score/efficiency/multiplier trends
- Session-by-session breakdown

**Status:** Working, could add task complexity breakdown

### ✅ 3. Reading Time Explorer
- HMD movement-based reading time detection
- Threshold slider for customization
- Sequence check timing analysis

**Status:** Complete

### ✅ 4. 3D Movement Tracking
- HMD and controller spatial paths
- Session overlay capability
- Side-by-side and same-space visualization

**Status:** Complete, could add gaze rays

### ✅ 5. Statistical Comparison
- Side-by-side participant comparison
- Multiple metric selection

**Status:** Complete

---

## 🚀 High-Priority New Pages (Implement First)

### Priority 1: Task Complexity Analysis 🔥
**Why:** Most impactful - uses newly discovered rich task data

**Visualizations:**
1. **Performance by Bird Count**
   - Average time: 1-bird vs 2-bird vs 3-bird tasks
   - Success rate by bird count
   - Score accumulation rate

2. **Control Type Adaptation**
   - Direct vs Inverted control performance
   - Learning curves across sessions
   - Error rate comparison
   - Time difference evolution

3. **Scenario Difficulty Breakdown**
   - Performance on Scenarios 1-6
   - Heatmap: Participant × Scenario
   - Difficulty ranking validation

4. **Complexity Score Analysis**
   - Performance by complexity (1-4 scale)
   - Time per complexity level
   - Check frequency by complexity

**Data Sources:**
- Type 10 (TASK_UPDATE): NumberOfBirds, BirdBathShape, Scenario
- Type 11/12 (placement outcomes)
- Type 4 (IsMirrored flag)

**Implementation Estimate:** 4-6 hours

---

### Priority 2: Eye Tracking Dashboard 🔥
**Why:** Unique data, high research value

**Visualizations:**
1. **Gaze Patterns**
   - 3D gaze ray visualization (overlay on movement page)
   - Heatmap of gazed objects
   - Fixation locations over time

2. **Cognitive Load Indicators**
   - Pupil diameter by task complexity
   - Pupil dilation timeline
   - Load spikes during difficult tasks

3. **Gaze Behavior Analysis**
   - Fixation vs Saccade vs Pursuit distribution
   - Saccade velocity (fatigue indicator)
   - Fixation duration by object type

4. **Visual Search Efficiency**
   - Gaze-to-action latency (time from looking → grabbing)
   - Fixation count before correct action
   - Visual scanning patterns (correct vs incorrect trials)

**Data Sources:**
- Type 9 EyeTracking: GazePosition, GazeDirection, PupilData, GazeBehavior
- Type 4/5/6 (object manipulation timing)

**Implementation Estimate:** 6-8 hours

---

### Priority 3: Control Adaptation Learning Curves 🔥
**Why:** Key behavioral question - motor learning over time

**Visualizations:**
1. **Adaptation Timeline**
   - Session-by-session improvement on inverted controls
   - Direct vs Inverted performance gap closure
   - Within-session learning (early vs late trials)

2. **Individual Learning Trajectories**
   - Participant-specific adaptation rates
   - Fast vs slow adapters classification
   - Plateau detection

3. **Transfer Effects**
   - Does improvement on 1-bird inverted transfer to 3-bird inverted?
   - Cross-session retention

4. **Movement Quality Metrics**
   - Path smoothness (jerk)
   - Movement efficiency (actual/optimal distance)
   - Speed-accuracy tradeoff

**Data Sources:**
- Type 4/5/6 (movement with IsMirrored flag)
- Type 11/12 (success/failure outcomes)
- Type 10 (task complexity context)

**Implementation Estimate:** 5-7 hours

---

## 🎯 Medium-Priority Pages

### Priority 4: Strategic Decision Making
**Focus:** Memory checking behavior and risk-reward optimization

**Visualizations:**
1. **Check Frequency Analysis**
   - Pre-emptive vs reactive vs memory-based checking
   - Check frequency by upcoming task complexity
   - Check timing relative to sequence position

2. **Risk-Reward Behavior**
   - Multiplier usage patterns
   - When do they sacrifice multiplier for certainty?
   - Optimal vs actual checking strategy

3. **Memory Capacity Estimation**
   - How many stations completed without checking?
   - Individual working memory limits
   - Sequence position effects (primacy/recency)

**Data Sources:**
- Type 18 (menu checks)
- Type 10 (upcoming task difficulty)
- Type 14 (multiplier progression)

**Implementation Estimate:** 4-5 hours

---

### Priority 5: Spatial Navigation Analysis
**Focus:** Movement efficiency and planning

**Visualizations:**
1. **Path Efficiency**
   - Actual vs optimal path distance
   - Station-to-station navigation time
   - Path straightness index

2. **Anticipatory Behavior**
   - Head rotation toward next station
   - Gaze direction during navigation
   - Planning ahead indicators

3. **Navigation Strategy Evolution**
   - Early sessions: exploratory
   - Late sessions: efficient/direct

**Data Sources:**
- Type 9 (HMDPos, GazeDirection)
- Type 10 (station sequence)

**Implementation Estimate:** 5-6 hours

---

### Priority 6: Error Analysis Deep Dive
**Focus:** Understanding failure modes

**Visualizations:**
1. **Error Distribution**
   - Error rate by task complexity
   - Error rate by control type
   - Error rate by sequence position

2. **Error Recovery**
   - Time to correct after error
   - Retry patterns
   - Error clustering (cascade effects)

3. **Predictive Signals**
   - Gaze patterns before errors
   - Movement hesitation before errors
   - Pupil dilation before errors

**Data Sources:**
- Type 12 (incorrect placements)
- Type 9 (eye tracking, movement data)
- Type 10 (task context)

**Implementation Estimate:** 4-5 hours

---

## 📈 Advanced Analytics (Research-Grade)

### Priority 7: Multimodal Performance Prediction
**Machine Learning Application**

**Goal:** Predict performance from early signals

**Features:**
- Pupil diameter
- Gaze patterns
- Movement smoothness
- Previous trial performance

**Targets:**
- Success/failure prediction
- Completion time prediction
- Cognitive load estimation

**Implementation Estimate:** 10-15 hours (requires ML pipeline)

---

### Priority 8: Fatigue & Time-on-Task Effects
**Longitudinal within-session analysis**

**Visualizations:**
1. **Performance Degradation**
   - Early vs late within session
   - Time-on-task effects (20-minute duration)

2. **Physiological Fatigue Markers**
   - Saccade velocity decline
   - Blink rate increase
   - Movement quality degradation

3. **Recovery Patterns**
   - Performance after rest periods
   - Session-to-session recovery

**Data Sources:**
- All events with RelativeTime
- Within-session trends

**Implementation Estimate:** 5-6 hours

---

### Priority 9: Individual Difference Clustering
**Behavioral phenotyping**

**Analyses:**
1. **Clustering participants** by:
   - Learning rate
   - Memory capacity
   - Risk-taking behavior
   - Adaptation speed

2. **Phenotype profiles:**
   - High Performer
   - Cautious Checker
   - Impulsive Rusher
   - Adaptive Learner

3. **Feature importance:**
   - Which metrics best differentiate groups?

**Implementation Estimate:** 8-10 hours

---

## 🛠️ Technical Enhancements

### Priority 10: Data Export & Reporting
**Enable external analysis**

**Features:**
- CSV export for all metrics
- PDF report generation
- Summary statistics tables
- Publication-ready figures

**Implementation Estimate:** 3-4 hours

---

### Priority 11: Real-Time Metric Calculation
**Performance optimization**

**Improvements:**
- Pre-calculate all metrics on load
- Cache intermediate results
- Batch processing for multiple participants

**Implementation Estimate:** 2-3 hours

---

### Priority 12: Unit Test Suite
**Code reliability**

**Coverage:**
- Data loading (all 3 formats)
- Metrics calculation
- Event matching logic
- Edge cases

**Implementation Estimate:** 6-8 hours

---

## 📋 Implementation Priority Matrix

| Priority | Page/Feature | Impact | Effort | Ratio |
|----------|-------------|--------|--------|-------|
| **1** | Task Complexity Analysis | Very High | Medium | 🔥🔥🔥 |
| **2** | Eye Tracking Dashboard | Very High | High | 🔥🔥 |
| **3** | Control Adaptation Curves | High | Medium | 🔥🔥 |
| **4** | Strategic Decision Making | High | Medium | 🔥🔥 |
| **5** | Spatial Navigation | Medium | Medium | 🔥 |
| **6** | Error Analysis | Medium | Medium | 🔥 |
| **7** | ML Prediction | High | Very High | 🔬 |
| **8** | Fatigue Analysis | Medium | Medium | 🔬 |
| **9** | Clustering | Medium | High | 🔬 |
| **10** | Export/Reporting | Low | Low | ✅ |
| **11** | Performance Optimization | Low | Low | ✅ |
| **12** | Unit Tests | Medium | High | ✅ |

**Legend:**
- 🔥 = High priority, implement ASAP
- 🔬 = Research-focused, implement later
- ✅ = Infrastructure, implement as needed

---

## 🏥 CLINICAL HYPOTHESES (Priority Addition)

### New Section: PPCS Recovery Hypotheses Dashboard

**Purpose:** Test 5 core behavioral hypotheses for post-persistent concussion syndrome recovery

**Implementation:** Single dashboard page with 5 hypothesis tests

#### Hypothesis 1: Early Adaptation Predicts Recovery ⭐⭐⭐
**Clinical Question:** Do patients who adapt faster to inverted controls in sessions 1-3 show greater overall improvement by session 12-16?

**Metrics:**
- Trials to baseline accuracy with inverted controls (sessions 1-3)
- Final composite score (session 12+)
- Correlation between early adaptation rate and final outcome

**Dashboard Output:**
- Per-patient: "Supports" / "Doesn't Support" (binary)
- Group: Correlation coefficient, p-value, scatterplot
- Clinical interpretation: "Fast early adapters show X% better outcomes"

**Data Sources:**
- Type 4 (IsMirrored flag)
- Type 11/12 (placement outcomes)
- Questionnaire data (pre/post scores)

---

#### Hypothesis 2: Complexity Breakdown Point Shifts ⭐⭐⭐
**Clinical Question:** Does the task complexity threshold (where performance collapses) increase with recovery?

**Metrics:**
- Accuracy on 1-bird vs 2-bird vs 3-bird tasks per session
- Complexity breakdown threshold: When accuracy drops >30%
- Threshold progression across sessions

**Dashboard Output:**
- Per-patient: Threshold shift graph (session × complexity)
- Binary: "Threshold increased" / "No change"
- Group: Average threshold improvement

**Data Sources:**
- Type 10 (NumberOfBirds)
- Type 11/12 (success/failure)

---

#### Hypothesis 3: Strategic Checking U-Curve ⭐⭐
**Clinical Question:** Does menu check frequency follow U-shape (high→low→high as patients gain confidence then push limits)?

**Metrics:**
- Menu checks per sequence attempt (Type 18)
- Session-by-session check frequency
- U-curve detection: Identify inflection points

**Dashboard Output:**
- Per-patient: Check frequency curve with U-pattern detection
- Binary: "Shows U-curve" / "Linear/Other pattern"
- Group: % showing U-pattern

**Data Sources:**
- Type 18 (menu checks)
- Type 10 (sequence starts)

---

#### Hypothesis 4: Efficiency Recovers Before Speed ⭐⭐
**Clinical Question:** Do patients regain smooth movement paths before regaining normal speed?

**Metrics:**
- Path efficiency: Actual distance / Optimal distance
- Movement speed: Distance / Duration
- Normalization rate comparison (efficiency vs speed)

**Dashboard Output:**
- Per-patient: Dual timeline (efficiency & speed recovery)
- Binary: "Efficiency first" / "Speed first" / "Together"
- Group: % showing efficiency-first pattern

**Data Sources:**
- Type 4/6 (TotalDistance, Duration)
- Type 9 (HMDPos for path reconstruction)

---

#### Hypothesis 5: Error Type Evolution ⭐⭐
**Clinical Question:** Do error patterns shift from random (confusion) to systematic (rushing) with recovery?

**Metrics:**
- Error type classification:
  - Random: No pattern in incorrect nest choices
  - Perseverative: Repeating same incorrect nest
  - Speed-accuracy tradeoff: Faster movements → errors
- Session-by-session error type distribution

**Dashboard Output:**
- Per-patient: Error type timeline (stacked bar chart)
- Binary: "Shows progression" / "No pattern change"
- Group: Dominant pattern trajectory

**Data Sources:**
- Type 12 (incorrect placements)
- Type 4/6 (movement speed)
- Type 10 (task context)

---

## 🎯 UPDATED Implementation Order

### Phase 0: Clinical Hypotheses (HIGHEST PRIORITY) 🏥
**NEW: Clinical Hypotheses Dashboard** - Single page, 5 hypothesis tests (8-10 hours)
- Hypothesis 1: Early adaptation predicts recovery
- Hypothesis 2: Complexity breakdown threshold shifts
- Hypothesis 3: Strategic checking U-curve
- Hypothesis 4: Efficiency recovers before speed
- Hypothesis 5: Error type evolution

**Output Format:**
```
┌─────────────────────────────────────┐
│ Hypothesis 1: Early Adaptation      │
├─────────────────────────────────────┤
│ FAR1: ✓ Supports (r=0.85, p<0.01)  │
│ FAR2: ✓ Supports (r=0.72, p<0.05)  │
│ FAR3: ✗ Doesn't Support (r=0.15)   │
│ FAR4: ✓ Supports (r=0.68, p<0.05)  │
│ ...                                 │
│                                     │
│ Group: 71% support (5/7 patients)   │
│ Mean r=0.65, p<0.01                 │
│                                     │
│ Clinical Interpretation:            │
│ Fast early adapters show 34% better │
│ outcomes on final assessments       │
└─────────────────────────────────────┘
```

### Phase 1: Core Task Analysis (Week 1)
1. ✅ Update Overview page with task complexity metrics
2. ✅ Create Task Complexity Analysis page
3. ✅ Create Control Adaptation page

### Phase 2: Advanced Behavioral (Week 2)
4. ✅ Create Eye Tracking Dashboard
5. ✅ Create Strategic Decision Making page
6. ✅ Add gaze rays to 3D Movement page

### Phase 3: Research Extensions (Week 3)
7. ✅ Spatial Navigation Analysis
8. ✅ Error Analysis Deep Dive
9. ✅ Fatigue & Time-on-Task

### Phase 4: Advanced Analytics (Week 4+)
10. ✅ Multimodal Prediction (ML)
11. ✅ Clustering & Phenotyping
12. ✅ Export & Reporting tools

---

## 💡 Quick Wins (Implement Today)

1. **Update Overview page** - Replace efficiency with task complexity metrics (2 hours)
2. **Add IsMirrored analysis** to existing pages (1 hour)
3. **Create COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md** ✅ Done!
4. **Git commit** all documentation (15 min)

---

## 📝 Next Session Checklist

When context window resets, consult:
1. ✅ `COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md` - Full game mechanics & data reference
2. ✅ `TASK_CONFIGURATION_GUIDE.md` - Scenario encoding details
3. ✅ `ANALYSIS_ROADMAP.md` - This document (implementation plan)
4. Current dashboard files in `pages/` directory

**Key data points to remember:**
- Type 10 events contain **NumberOfBirds** (1/2/3) and **BirdBathShape** (0=Inverted, 1=Direct)
- Type 9 events contain **full eye tracking data** (gaze, pupil, behavior)
- Type 4 events contain **IsMirrored flag** for control type
- Multiplier field varies: `NewMultiplier` (XDF) vs `RecallMultiplier` (JSONL)

---

**Last Updated:** 2025-10-01
**Status:** Complete planning document ready for implementation
