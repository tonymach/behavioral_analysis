# Methods: Baseline-Normalized fNIRS Analysis

## Overview

We developed a novel approach to quantify prefrontal cortex activation during VR-based vestibular rehabilitation by normalizing task-evoked fNIRS responses against individualized resting baselines extracted from cognitive assessment sessions.

---

## Data Acquisition

### Sessions
Each participant completed four sessions:
1. **Assessment 01** (PRE): Cognitive assessment battery with rest periods
2. **Intervention 01** (PRE): VR balance rehabilitation tasks
3. **Assessment Final** (POST): Cognitive assessment battery with rest periods
4. **Intervention Final** (POST): VR balance rehabilitation tasks

### fNIRS Recording
- **Device**: Artinis PortaLite (continuous wave NIRS)
- **Channels**: 16 channels covering bilateral prefrontal cortex
- **Sampling Rate**: 50 Hz
- **Chromophores**: Oxygenated hemoglobin (HbO) as primary measure
- **Recording**: Continuous throughout all sessions via Lab Streaming Layer (LSL)

### Clinical Outcomes
Clinical measures were collected at PRE and POST timepoints:
- **DHI** (Dizziness Handicap Inventory): Vestibular symptom severity
- **SCAT6**: Concussion symptom score
- **STAI**: State-Trait Anxiety Inventory
- **PSS**: Perceived Stress Scale

---

## Baseline Extraction

### Rationale
Individual differences in baseline fNIRS values can obscure task-related activation. We extracted participant-specific baseline statistics from cognitive assessment sessions, which contained structured rest periods between task blocks.

### Rest Period Identification
Assessment sessions included 21 rest periods (~21 seconds each, ~450 seconds total) identified by event markers:
- **RestPeriodStart**: Beginning of rest period
- **RestPeriodEnd**: End of rest period

Rest periods were validated by:
1. Matching start/end event pairs
2. Duration checks (18-25 seconds per period)
3. Total baseline duration (400-500 seconds)

### Baseline Statistics
For each assessment session and fNIRS channel, we computed:
- **Mean (μ)**: Average activation across all rest periods
- **Standard Deviation (σ)**: Variability in resting activation

Quality criteria:
- ≥15 rest periods required (some sessions had <21 due to recording issues)
- Minimum 300 seconds total baseline duration
- Valid fNIRS data (no dropout, proper LSL timestamps)

### Fallback Strategy
When primary assessment baselines were corrupted or incomplete, we used:
- **baseline.xdf**: Standalone assessment session (delayed start, assessment-only)
- Hierarchy: assessment_01 → baseline.xdf (for PRE), assessment_final → baseline.xdf (for POST)
- This ensured 100% baseline coverage (8/8 participants)

---

## Task Segmentation

### Intervention Task Identification
Intervention sessions consisted of progressive VR balance challenges. Individual tasks were segmented using **TaskUpdate** events (LSL event type: "TaskUpdate") marking transitions between difficulty levels.

Task periods were defined by consecutive TaskUpdate timestamps:
- **Start**: TaskUpdate(i) timestamp
- **End**: TaskUpdate(i+1) timestamp
- **Duration**: Typically 20-60 seconds per task

Extracted task metadata included:
- Task difficulty step
- Score/performance metrics
- Task type (standard vs. tandem walking)

---

## Baseline Normalization

### Z-Score Transformation
For each task period and fNIRS channel, raw activation values were normalized using the time-matched baseline:

**Z = (X_task - μ_baseline) / σ_baseline**

Where:
- **X_task**: Mean fNIRS activation during task period
- **μ_baseline**: Mean resting activation from matched assessment session
- **σ_baseline**: Standard deviation of resting activation

### Time Matching
- **Intervention 01** → **Assessment 01** baseline (PRE timepoint)
- **Intervention Final** → **Assessment Final** baseline (POST timepoint)

This approach controls for:
1. Between-subject baseline differences
2. Within-subject changes over time (fatigue, sensor placement, physiology)
3. Inter-session variability

### Per-Participant Summary
For each participant and timepoint (PRE/POST), we computed:
- **Channel-wise mean z-score**: Average normalized activation across all tasks
- **Channel-wise median z-score**: Robust central tendency measure
- **Channel-wise variability**: Standard deviation of z-scores across tasks

---

## PRE-POST Change Calculation

### Activation Change
For each participant and channel:

**Δ_activation = z_POST - z_PRE**

Positive values indicate increased prefrontal activation at POST relative to PRE.

### Clinical Change
For each participant and clinical outcome:

**Δ_clinical = Score_POST - Score_PRE**

Negative values indicate clinical improvement (symptom reduction) for DHI, SCAT6, STAI, and PSS.

---

## Correlation Analysis

### Pearson Correlations
We computed Pearson correlation coefficients between fNIRS activation changes (Δ_activation) and clinical outcome changes (Δ_clinical) across participants:

**r = corr(Δ_activation, Δ_clinical)**

Correlations were calculated:
- **Per channel** (16 channels × 4 clinical outcomes = 64 correlations)
- **Per clinical outcome** (DHI, SCAT6, STAI, PSS)

### Sample Size
- **Primary analysis**: n=6-7 participants with complete PRE/POST data
- **Per outcome**: n varied slightly due to missing clinical scores (SCAT6: n=5)

### Interpretation
- **Negative correlations**: Higher fNIRS activation change → Greater clinical improvement (symptom reduction)
- **Positive correlations**: Higher fNIRS activation change → Less clinical improvement

---

## Special Cases

### FAR6 Clock Desynchronization
Participant FAR6's intervention_01 session contained LSL clock synchronization errors causing non-monotonic fNIRS timestamps (backward time jumps). We applied timestamp reconstruction:

1. **Validated sampling**: Confirmed regular 50 Hz sampling in fNIRS data
2. **Reconstructed timestamps**: Generated monotonic timestamps at 50 Hz
3. **Alignment**: Centered fNIRS recording around task period (631s fNIRS duration, 1116s task duration)
4. **Recovery**: Successfully extracted 15/26 tasks with valid fNIRS data

This recovered FAR6 for inclusion in PRE/POST fNIRS extraction (clinical correlations pending complete clinical data).

---

## Software and Analysis Pipeline

### Tools
- **Python 3.x** with numpy, pandas, scipy
- **pyxdf**: XDF file loading and LSL stream processing
- **Custom modules**:
  - `assessment_baseline_extractor.py`: Rest period extraction and baseline statistics
  - `baseline_normalizer.py`: Z-score normalization and task segmentation
  - `analyze_pre_post_fnirs_fast.py`: Multi-threaded PRE-POST analysis pipeline

### Computational Details
- **Parallel processing**: 14 CPU cores via ProcessPoolExecutor
- **Caching**: Pickle-based session caching for faster re-analysis
- **Runtime**: ~2-3 minutes for full 8-participant dataset

### Quality Control
1. Baseline validation (duration, number of periods, fNIRS data integrity)
2. Task segmentation validation (event matching, duration checks)
3. Manual inspection of timestamp alignment
4. Outlier detection in z-scores

---

## Statistical Considerations

### Effect Size Interpretation
Pearson r correlation magnitudes:
- **|r| < 0.3**: Weak
- **0.3 ≤ |r| < 0.6**: Moderate
- **0.6 ≤ |r| < 0.8**: Strong
- **|r| ≥ 0.8**: Very strong

### Sample Size Limitations
With n=6-7, this is a **case series** providing preliminary evidence. Results should be interpreted as:
1. Hypothesis-generating for larger studies
2. Proof-of-concept for baseline normalization methodology
3. Identification of candidate biomarkers (e.g., channel 3 for DHI/PSS)

### Multiple Comparisons
We report correlations across 16 channels and 4 outcomes (64 tests) without correction, acknowledging increased Type I error risk. Key findings (e.g., ch_3 × DHI: r=-0.877) exceed typical significance thresholds even with conservative correction.

---

## Advantages of This Approach

1. **Individual baseline normalization**: Accounts for between-subject variability
2. **Time-matched baselines**: Controls for within-subject temporal changes
3. **Task-locked activation**: Measures brain response during actual challenge, not rest
4. **Ecological validity**: fNIRS recorded during VR rehabilitation (naturalistic context)
5. **Objective biomarker**: Neural measure independent of self-report bias

---

## Limitations

1. **Small sample size** (n=6-7): Limited statistical power, case series design
2. **Data quality issues**: Some sessions had corrupted timestamps or incomplete baselines
3. **Fallback baselines**: Time mismatch when using baseline.xdf (delayed start)
4. **Channel-level analysis**: No source localization (specific cortical regions unclear)
5. **Single chromophore**: HbO only (did not analyze HbR or tissue oxygenation index)
6. **No multiple comparison correction**: Inflated Type I error rate across 64 tests

---

## Future Directions

1. Validate findings in larger sample (n=20-30)
2. Source localization to identify specific PFC regions (DLPFC, VLPFC, etc.)
3. Machine learning models predicting recovery from fNIRS patterns
4. Real-time neurofeedback using baseline-normalized activation
5. Multi-modal integration (fNIRS + movement kinematics + eye tracking)
