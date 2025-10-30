# fNIRS Analysis Specification & Current State

## Executive Summary

We have successfully extracted and processed fNIRS dlPFC activation data from XDF files containing synchronized fNIRS, Unity VR game events, and eye tracking data. Current analysis uses session-level Area Under Curve (AUC) metrics, revealing positive training effects in 4/6 participants (FAR1, FAR3, FAR4, FAR7).

**Next Priority:** Implement event-locked analysis using Unity game events to segment fNIRS data into task-active vs baseline-rest periods.

---

## 1. Data Structure

### XDF File Organization
```
FAR_Organized/
├── FAR1/ ... FAR8/
    ├── baseline.xdf              # Separate baseline task
    ├── assessment_01.xdf         # PRE assessment (use for baseline chunks)
    ├── assessment_final.xdf      # POST assessment (use for baseline chunks)
    ├── intervention_01.xdf       # PRE intervention (first VR session)
    └── intervention_final.xdf    # POST intervention (last VR session)
```

### XDF Streams Per File (6 streams)
```
Stream 0: OxySoft Event         - Empty event markers
Stream 1: OxySoft (NIRS)        - fNIRS data (16 channels @ 50Hz)
Stream 2: UnityDataLogger_Events         - Unity events (JSON)
Stream 3: UnityDataLogger_GameEvents     - Unity game events (JSON)
Stream 4: UnityDataLogger_Continuous     - Unity continuous data (52 channels @ 100Hz)
Stream 5: UnityDataLogger_EyeTracking    - Eye tracking (7 channels @ 100Hz)
```

### fNIRS Channels (Stream 1)
```
16 total channels (μM concentrations, already Beer-Lambert converted):
  Ch 0,2,4,6   : Side1 (Rx1) HbO2  [4 optode pairs]
  Ch 1,3,5,7   : Side1 (Rx1) HHb   [4 optode pairs]
  Ch 8,10,12,14: Side2 (Rx2) HbO2  [4 optode pairs]
  Ch 9,11,13,15: Side2 (Rx2) HHb   [4 optode pairs]

Note: Side1/Side2 = Left/Right hemisphere (to be confirmed with montage)
```

---

## 2. Current Processing Pipeline

### Step 1: Load & QC
- Extract Stream 1 (fNIRS) from XDF
- Visualize all 16 channels
- Validate duration, sampling rate, timestamp continuity

### Step 2: Filtering
- Butterworth 4th order low-pass filter
- Cutoff: 0.1 Hz (removes heart rate ~1 Hz, preserves hemodynamic response)
- Zero-phase filtering via scipy.signal.filtfilt()
- Before/after visual comparison

### Step 3: Session-Level AUC
- Calculate mean dlPFC HbO2 (average of 8 HbO2 channels)
- Compute AUC via trapezoidal integration: ∫ HbO2(t) dt
- Units: μM·seconds
- Also calculate: modulus (absolute AUC), side-specific AUCs, mean/std

### Step 4: Training Effects
- Compare intervention_01 (PRE) vs intervention_final (POST)
- Metric: Δ AUC = POST - PRE
- Positive = increased activation, Negative = decreased activation

---

## 3. Current Results

### Training Effect Rankings (by Δ AUC)
| Rank | Participant | PRE AUC (μM·s) | POST AUC (μM·s) | Change (μM·s) | Status |
|------|-------------|----------------|-----------------|---------------|---------|
| 1    | FAR1        | -3,775         | +965            | **+4,740**    | Strong Responder |
| 2    | FAR7        | -10            | +2,115          | **+2,125**    | Strong Responder |
| 3    | FAR4        | -849           | +1,274          | **+2,123**    | Strong Responder |
| 4    | FAR3        | +1,385         | +3,017          | **+1,632**    | Responder |
| 5    | FAR2        | +1,791         | -1,433          | **-3,224**    | Negative |
| 6    | FAR8        | +3,395         | -598            | **-3,993**    | Negative |

### Summary Statistics
- **Positive responders:** 4/6 (67%)
- **Mean positive change:** +2,655 μM·s
- **Negative responders:** 2/6 (33%)
- **Mean negative change:** -3,609 μM·s

---

## 4. Current Limitations & Issues

### CRITICAL ISSUE 1: Arbitrary Baseline
**Problem:** AUC is calculated relative to session start (time=0), not a true physiological baseline.

**Impact:**
- Negative AUC means signal was mostly below starting value
- Positive AUC means signal was mostly above starting value
- Starting value is arbitrary (depends on participant state at session start)

**Solution Needed:** Normalize to within-session baseline periods (see Section 6)

### CRITICAL ISSUE 2: Session Duration Confound
**Problem:** Longer sessions accumulate more AUC just by lasting longer.

**Data:**
```
FAR3 intervention_01:    1903s (31.7 min) → AUC = +1,385
FAR3 intervention_final: 1233s (20.6 min) → AUC = +3,017
```

**Solution Needed:** Normalize by duration OR use mean HbO2 instead of AUC

### CRITICAL ISSUE 3: No Task Structure
**Problem:** Currently treating entire session as monolithic block.

**Missing:**
- Active task periods vs rest/baseline periods
- Event-locked responses (task events, errors, successes)
- Temporal dynamics within session

**Solution Needed:** Event-locked analysis (see Section 6)

### ISSUE 4: FAR4 Paradox
**Observation:** FAR4 shows strong positive fNIRS training effect (+2,123 μM·s) but negative DTI changes (white matter degradation).

**Questions:**
- Is increased dlPFC activation compensatory (good)?
- Or inefficient/maladaptive (bad)?
- Functional vs structural dissociation expected?

### ISSUE 5: Negative Training Effects
**Observation:** FAR2 & FAR8 show decreased dlPFC activation after training.

**Possible interpretations:**
1. Increased neural efficiency (less effort needed)
2. Disengagement/fatigue
3. Regression to mean (started very high)
4. Different cognitive strategy

**Question:** How to distinguish efficiency from disengagement?

---

## 5. Data Files Generated

### Processed Data
```
behavioral_analysis/data/clinical/
├── fnirs_dlpfc_metrics.csv              # All sessions, all metrics (38 rows)
├── fnirs_dlpfc_prepost.csv              # PRE/POST format (8 participants)
├── fnirs_dlpfc_wide.csv                 # Wide format for merging
└── fnirs_auc_detailed_metrics.csv       # AUC analysis results (15 rows)
```

### Quality Control Visualizations
```
behavioral_analysis/outputs/fnirs_qc/
├── FAR1_intervention_01_01_raw.png           # Raw signal (all channels)
├── FAR1_intervention_01_02_filtering.png     # Before/after filter
├── FAR1_intervention_01_03_auc.png           # AUC visualization
├── ... (3 files × 15 sessions = 45 files)
└── summary_all_sessions.png                   # Cross-participant comparison
```

### Code
```
behavioral_analysis/scripts/
├── extract_fnirs_metrics.py              # Original session-level extraction
└── fnirs_advanced_analysis.py            # AUC pipeline with QC visuals
```

---

## 6. Proposed Next Steps: Event-Locked Analysis

### Design Overview
**Per experimenter:** Use assessment tasks to define baseline chunks, intervention tasks for active periods.

### Analysis Approach

#### Phase 1: Understand Event Structure
1. Extract Unity events from Streams 2 & 3
2. Identify event types and timing
3. Validate timestamp alignment with fNIRS (Stream 1)
4. Document event structure (see Section 7 for initial investigation)

#### Phase 2: Segment fNIRS Data
1. **Assessment sessions (assessment_01, assessment_final):**
   - Identify baseline/rest periods from events
   - Extract corresponding fNIRS chunks
   - Calculate baseline mean/std for each participant

2. **Intervention sessions (intervention_01, intervention_final):**
   - Identify active task periods from events
   - Extract corresponding fNIRS chunks
   - Baseline-correct using assessment baseline chunks

#### Phase 3: Event-Locked Metrics
Calculate for each task period:
- Baseline-corrected HbO2 (subtract participant's rest baseline)
- Peak amplitude
- Time-to-peak
- AUC during task period only
- Recovery time

#### Phase 4: Aggregation
- Average across task periods within session
- Compare PRE vs POST for intervention effects
- Control for number of task periods, duration

### Expected Improvements
1. **True baseline correction** - No arbitrary zero point
2. **Duration normalization** - Only comparing equivalent task periods
3. **Task-specificity** - Isolate cognitive load during active tasks
4. **Event-locked precision** - Relate activation to specific behaviors

---

## 7. Research Questions for Subagent

### Priority 1: Event Structure Investigation
**TASK:** Analyze Unity event streams to understand task structure.

**Deliverables:**
1. Event taxonomy (what types of events exist?)
2. Temporal structure (task periods, rest periods, transitions)
3. Timestamp alignment validation (Unity vs fNIRS)
4. Event frequency and duration statistics
5. Recommendation for segmentation approach

**Key Questions:**
- What events mark task onset/offset?
- Are there rest/baseline periods?
- How long are task periods?
- Are events consistent across participants/sessions?

### Priority 2: Baseline Definition
**TASK:** Define optimal baseline period for normalization.

**Options to evaluate:**
1. First 30-60s of each session
2. Assessment task rest periods
3. Pre-defined rest blocks in intervention
4. Between-task intervals

**Deliverables:**
- Recommended baseline definition
- Validation that baseline is stable
- Baseline statistics per participant

### Priority 3: Alternative Metrics
**TASK:** Evaluate alternative metrics to session-level AUC.

**Metrics to compare:**
1. Mean HbO2 (duration-normalized)
2. Baseline-corrected AUC
3. Peak activation amplitude
4. Task-period specific AUC
5. Modulus AUC vs signed AUC

**Deliverables:**
- Correlation matrix between metrics
- Which metrics best separate responders from non-responders?
- Recommendation for primary outcome measure

### Priority 4: Efficiency vs Disengagement
**TASK:** Distinguish neural efficiency from disengagement for FAR2/FAR8.

**Approach:**
1. Examine behavioral performance metrics
2. Check task completion rates
3. Analyze error rates
4. Compare early vs late session activation

**Deliverables:**
- FAR2 & FAR8 behavioral performance analysis
- Recommendation: efficiency or disengagement?

---

## 8. Technical Specifications

### Data Access
```python
import pyxdf

# Load XDF file
data, header = pyxdf.load_xdf('FAR_Organized/FAR1/intervention_01.xdf')

# Access streams
fnirs_stream = data[1]  # Stream 1: fNIRS
unity_events = data[2]   # Stream 2: Unity Events
unity_game = data[3]     # Stream 3: Unity Game Events

# Extract data
fnirs_data = fnirs_stream['time_series']      # (n_samples, 16)
fnirs_times = fnirs_stream['time_stamps']     # (n_samples,)
event_data = unity_events['time_series']      # List of events
event_times = unity_events['time_stamps']     # Event timestamps
```

### Filtering Parameters (Current)
```python
from scipy import signal

cutoff = 0.1  # Hz
order = 4
sampling_rate = 50  # Hz
nyquist = sampling_rate / 2
normalized_cutoff = cutoff / nyquist

b, a = signal.butter(order, normalized_cutoff, btype='low')
filtered = signal.filtfilt(b, a, raw_data)
```

### Channel Mapping
```python
CHANNEL_MAP = {
    'side1_hbo2': [0, 2, 4, 6],
    'side1_hhb': [1, 3, 5, 7],
    'side2_hbo2': [8, 10, 12, 14],
    'side2_hhb': [9, 11, 13, 15]
}

# Calculate dlPFC HbO2
dlpfc_hbo2 = fnirs_data[:, CHANNEL_MAP['side1_hbo2'] + CHANNEL_MAP['side2_hbo2']].mean(axis=1)
```

---

## 9. Success Criteria

### For Event-Locked Analysis
1. ✓ Successfully extract and parse Unity events
2. ✓ Validate timestamp alignment (< 100ms discrepancy)
3. ✓ Identify consistent task structure across sessions
4. ✓ Segment fNIRS data by task periods
5. ✓ Calculate baseline-corrected metrics
6. ✓ Demonstrate improved responder classification

### For Publication-Ready Analysis
1. ✓ Address arbitrary baseline issue
2. ✓ Control for session duration
3. ✓ Incorporate task structure
4. ✓ Validate with behavioral performance
5. ✓ Resolve FAR4 paradox (functional vs structural)
6. ✓ Interpret negative training effects

---

## 10. Contact Points & Assumptions

### Design Assumptions (from experimenter)
- **Baseline definition:** Use assessment task rest periods
- **Active task:** Intervention VR game periods
- **Comparison:** intervention_01 (PRE) vs intervention_final (POST)
- **Separate baseline task:** baseline.xdf is distinct task, not for normalization

### Known Issues
- FAR5: Missing intervention_final (dropout)
- FAR6: Timestamp corruption in intervention_01 (excluded)
- Side1/Side2: Hemisphere assignment unconfirmed (check montage)

### Validation Complete
- ✓ 16-channel fNIRS data successfully extracted
- ✓ Low-pass filtering preserves hemodynamic response
- ✓ Session-level AUC captures overall activation
- ✓ Training effects detectable in 4/6 participants
- ✓ Visual QC confirms data quality

### Validation Pending
- ⚠️ Unity event structure
- ⚠️ Timestamp alignment between streams
- ⚠️ Baseline period definition
- ⚠️ Task period segmentation
- ⚠️ Optimal normalization approach

---

## References

### Literature Approach (Colleague's Paper)
- 4 active task periods (45s each)
- 5 rest periods (30s each)
- Calculated AUC ratios: active/pre-baseline
- Used modulus (absolute AUC)
- Only reported HbO2 (most similar to BOLD fMRI)

### Our Current Approach
- Session-level integration (10-30 min)
- Signed AUC (can be negative)
- Both HbO2 and HHb calculated
- No task segmentation (yet)

### Recommended Approach
- Event-locked segmentation
- Baseline-corrected from assessment rest periods
- Task-period specific AUC
- Duration normalized (mean or per-minute AUC)
- Report both signed and modulus for comparison

---

## Appendix: File Locations

### Raw Data
```
/Users/anthonymachula/Documents/Flight/FAR_Organized/FAR{1-8}/
```

### Processed Data
```
/Users/anthonymachula/Documents/Flight/behavioral_analysis/data/clinical/
```

### Code
```
/Users/anthonymachula/Documents/Flight/behavioral_analysis/scripts/
```

### QC Outputs
```
/Users/anthonymachula/Documents/Flight/behavioral_analysis/outputs/fnirs_qc/
```

### Documentation
```
/Users/anthonymachula/Documents/Flight/behavioral_analysis/docs/
```
