# Unity Event Structure & fNIRS Alignment

## Summary

**EXCELLENT NEWS:** Unity events and fNIRS data are **perfectly synchronized** with <25ms offset!

## XDF Stream Alignment

### FAR1 intervention_01 Example

| Stream | Name | Type | Start (s) | End (s) | Duration | Samples | Rate |
|--------|------|------|-----------|---------|----------|---------|------|
| 0 | OxySoft | NIRS | 15800.64 | 17221.62 | 1421.0s (23.7 min) | 71,051 | 50 Hz |
| 1 | UnityDataLogger_GameEvents | Unity.GameEvents | 15800.62 | 17221.60 | 1421.0s | 143,771 events | ~100 Hz |
| 2 | UnityDataLogger_Events | Unity.Events | 15800.61 | 17221.60 | 1421.0s | 143,771 events | ~100 Hz |
| 3 | UnityDataLogger_Continuous | Unity.ContinuousData | 15777.89 | 17249.11 | 1471.2s | 72,406 | 100 Hz |
| 4 | UnityDataLogger_EyeTracking | Unity.EyeTracking | - | - | - | - | 100 Hz |

**Synchronization Quality:**
- **fNIRS vs Unity Game Events:** 23ms start offset, 22ms end offset
- **Verdict:** ✅ PERFECTLY ALIGNED - Can directly match events to fNIRS samples

---

## Event Types & Frequencies

### Event Distribution (143,771 total events in intervention_01)

| Event Type | Count | % | Description |
|------------|-------|---|-------------|
| DeviceStats | 72,406 | 50.4% | HMD/controller position, rotation (50 Hz) |
| ObjectMove | 66,703 | 46.4% | Bird transport continuous updates |
| ObjectMoveStart | 2,158 | 1.5% | Bird pickup initiated |
| ObjectMoveEnd | 2,158 | 1.5% | Bird drop completed |
| **TaskUpdate** | **59** | 0.0% | **⭐ TASK COMPLETION - KEY EVENT** |
| CorrectBirdPlacement | 59 | 0.0% | Correct bird delivery |
| ScoreChange | 59 | 0.0% | Score updated |
| MultiplierChange | 59 | 0.0% | Multiplier updated |
| **GameStateUpdate** | **59** | 0.0% | **⭐ GAME STATE - KEY EVENT** |
| IncorrectBirdPlacement | 28 | 0.0% | Incorrect delivery (errors) |
| ButtonPress | 19 | 0.0% | UI interaction |
| GameStart | 1 | 0.0% | Session start |
| TandemWalkingStart | 1 | 0.0% | Tandem walking phase start |
| TandemWalkingEnd | 1 | 0.0% | Tandem walking phase end |
| GameEnd | 1 | 0.0% | Session end |

---

## KEY Events for fNIRS Segmentation

### 1. TaskUpdate (59 events)
**Purpose:** Marks completion of each task/sequence delivery

**Timing:** Every 5-82 seconds (mean: 17.5s, std: 15.3s)

**Content:**
```json
{
  "CurrentStep": <int>,
  "CurrentScore": <int>,
  "CurrentMultiplier": <int>,
  "IsTandemWalking": <bool>,
  "Tasks": [...]
}
```

**Use for fNIRS:**
- **Task period end marker**
- Segment fNIRS into 59 task completion epochs
- Each TaskUpdate → TaskUpdate interval = one active task period
- Can extract task-locked fNIRS activation

**Example intervals (FAR1):**
- Shortest task: 5.0s (task 27)
- Longest task: 81.7s (task 42)
- Mean: 17.5s ± 15.3s

### 2. GameStateUpdate (59 events - paired with TaskUpdate)
**Purpose:** Reports game state after task completion

**Timing:** Same as TaskUpdate (~23ms before)

**Content:**
```json
{
  "CurrentScore": 1,
  "RecallMultiplier": 2,
  "CompletedTaskID": 3,
  "CompletedNestID": 4,
  "NextTaskIndex": 1,
  "RemainingTime": 1186.74,
  "IsTandemWalking": false
}
```

**Use for fNIRS:**
- Confirms task completion
- Provides task difficulty context (multiplier)
- Performance outcome (score change)

### 3. TandemWalkingStart/End (1 pair per session)
**Purpose:** Marks tandem walking baseline period

**Timing:**
- FAR1 example: Start early in session, End before GameEnd

**Use for fNIRS:**
- **⭐ POTENTIAL BASELINE PERIOD**
- If assessment sessions have tandem walking, could use as rest baseline
- Check assessment_01.xdf and assessment_final.xdf for these events

### 4. CorrectBirdPlacement / IncorrectBirdPlacement
**Purpose:** Bird delivery outcome

**Frequency:**
- Correct: 59 (matches TaskUpdate)
- Incorrect: 28 (errors)

**Use for fNIRS:**
- Separate correct vs error trials
- Error-related activation analysis

---

## Proposed Event-Locked Analysis Strategy

### Option A: Task-Period Segmentation (RECOMMENDED)

**Approach:**
1. Extract all TaskUpdate timestamps
2. Define task periods as inter-TaskUpdate intervals
3. For each task period:
   - Extract corresponding fNIRS chunk
   - Calculate task-locked metrics (mean, peak, AUC)
4. Average across all task periods within session
5. Compare PRE (intervention_01) vs POST (intervention_final)

**Advantages:**
- Uses natural task structure
- 59 trials per session = good statistical power
- Accounts for variable task duration
- Can separate by performance (correct vs error)

**Challenges:**
- No explicit baseline/rest periods in intervention
- Task difficulty varies (multiplier changes)

### Option B: Baseline from Assessment Sessions

**Approach:**
1. Check assessment_01.xdf and assessment_final.xdf for TandemWalking events
2. If present, extract TandemWalking periods as baseline
3. Calculate participant-specific baseline (mean, std)
4. Use this baseline to normalize intervention task periods

**Advantages:**
- True rest baseline (per experimenter's design)
- Participant-specific normalization
- Removes arbitrary zero point

**Challenges:**
- Requires assessment sessions to have tandem walking
- Need to validate that tandem = rest (not cognitive load)

### Option C: Hybrid Approach (BEST)

**Workflow:**

#### Step 1: Define Baseline
```
FOR each participant:
  Load assessment_01.xdf
  Extract TandemWalking period fNIRS
  Calculate:
    - baseline_mean_hbo2
    - baseline_std_hbo2
```

#### Step 2: Segment Intervention Tasks
```
FOR intervention_01 AND intervention_final:
  Extract TaskUpdate timestamps
  FOR each inter-TaskUpdate interval (59 tasks):
    Extract fNIRS chunk
    Baseline-correct: (hbo2 - baseline_mean) / baseline_std
    Calculate:
      - task_peak_hbo2
      - task_mean_hbo2
      - task_auc_hbo2
      - time_to_peak
```

#### Step 3: Aggregate & Compare
```
intervention_01_metrics = mean across 59 tasks
intervention_final_metrics = mean across 59 tasks

training_effect = intervention_final - intervention_01
```

**Advantages:**
- ✅ True baseline normalization
- ✅ Task-specific activation
- ✅ Duration normalized (averaging across tasks)
- ✅ Accounts for difficulty (can weight by multiplier)
- ✅ Can separate correct vs error trials

---

## Data Extraction Code Template

```python
import pyxdf
import numpy as np
import json

def extract_task_periods(xdf_path):
    """Extract task periods from Unity events"""
    data, header = pyxdf.load_xdf(xdf_path)

    # Find streams
    fnirs_stream = None
    unity_game_stream = None

    for stream in data:
        if 'NIRS' in stream['info']['type'][0]:
            fnirs_stream = stream
        elif stream['info']['name'][0] == 'UnityDataLogger_GameEvents':
            unity_game_stream = stream

    # Extract TaskUpdate events
    task_update_times = []
    for i, event in enumerate(unity_game_stream['time_series']):
        event_json = json.loads(event[0])
        if event_json.get('eventType') == 'TaskUpdate':
            task_update_times.append(unity_game_stream['time_stamps'][i])

    # Extract fNIRS data
    fnirs_data = fnirs_stream['time_series']
    fnirs_times = fnirs_stream['time_stamps']

    # Segment fNIRS by task periods
    task_periods = []
    for i in range(len(task_update_times) - 1):
        start_time = task_update_times[i]
        end_time = task_update_times[i + 1]

        # Find fNIRS samples in this period
        mask = (fnirs_times >= start_time) & (fnirs_times < end_time)
        task_fnirs = fnirs_data[mask]
        task_times = fnirs_times[mask]

        task_periods.append({
            'task_number': i + 1,
            'start_time': start_time,
            'end_time': end_time,
            'duration': end_time - start_time,
            'fnirs_data': task_fnirs,
            'fnirs_times': task_times
        })

    return task_periods

def extract_baseline_from_assessment(xdf_path):
    """Extract tandem walking baseline from assessment"""
    data, header = pyxdf.load_xdf(xdf_path)

    # Find streams
    fnirs_stream = None
    unity_game_stream = None

    for stream in data:
        if 'NIRS' in stream['info']['type'][0]:
            fnirs_stream = stream
        elif stream['info']['name'][0] == 'UnityDataLogger_GameEvents':
            unity_game_stream = stream

    # Find TandemWalking start/end
    tandem_start = None
    tandem_end = None

    for i, event in enumerate(unity_game_stream['time_series']):
        event_json = json.loads(event[0])
        if event_json.get('eventType') == 'TandemWalkingStart':
            tandem_start = unity_game_stream['time_stamps'][i]
        elif event_json.get('eventType') == 'TandemWalkingEnd':
            tandem_end = unity_game_stream['time_stamps'][i]

    if tandem_start and tandem_end:
        # Extract fNIRS during tandem walking
        fnirs_times = fnirs_stream['time_stamps']
        mask = (fnirs_times >= tandem_start) & (fnirs_times <= tandem_end)
        baseline_fnirs = fnirs_stream['time_series'][mask]

        # Calculate baseline statistics
        hbo2_channels = baseline_fnirs[:, [0, 2, 4, 6, 8, 10, 12, 14]]
        baseline_hbo2 = hbo2_channels.mean(axis=1)

        return {
            'baseline_mean': baseline_hbo2.mean(),
            'baseline_std': baseline_hbo2.std(),
            'duration': tandem_end - tandem_start,
            'n_samples': len(baseline_hbo2)
        }
    else:
        return None
```

---

## Next Steps

### Immediate Actions

1. **Check Assessment Sessions for Tandem Walking**
   ```bash
   # Run for all participants
   check_assessment_baseline(assessment_01.xdf)
   check_assessment_baseline(assessment_final.xdf)
   ```

2. **Validate Task Period Extraction**
   ```python
   # Test on FAR1 intervention_01
   task_periods = extract_task_periods('FAR_Organized/FAR1/intervention_01.xdf')
   print(f"Extracted {len(task_periods)} task periods")
   # Should get 58 periods (59 TaskUpdates = 58 intervals)
   ```

3. **Implement Event-Locked Pipeline**
   - Create `fnirs_event_locked_analysis.py`
   - Extract baselines from assessments
   - Segment intervention tasks
   - Calculate baseline-corrected metrics

### Research Questions to Answer

1. **Baseline Definition:**
   - Do assessment sessions have TandemWalking periods?
   - How long are they?
   - Are they suitable as rest baseline?

2. **Task Structure:**
   - Are task durations consistent across participants?
   - Does task difficulty (multiplier) correlate with fNIRS activation?
   - Should we weight tasks by multiplier or duration?

3. **Error Trials:**
   - How many IncorrectBirdPlacement events per participant?
   - Do error trials show different fNIRS patterns?
   - Should errors be excluded or analyzed separately?

4. **Comparison:**
   - Does event-locked analysis resolve FAR4 paradox?
   - Do FAR2/FAR8 show efficiency gains at task level?
   - Is task-level activation more predictive than session-level?

---

## File Locations

**Investigation Scripts:**
```
behavioral_analysis/docs/unity_event_structure.md (this file)
behavioral_analysis/docs/fnirs_analysis_specification.md (overview)
```

**Next to Create:**
```
behavioral_analysis/scripts/fnirs_event_locked_analysis.py
behavioral_analysis/scripts/check_assessment_baselines.py
```

**Data:**
```
FAR_Organized/FAR{1-8}/assessment_01.xdf       (for baseline)
FAR_Organized/FAR{1-8}/intervention_01.xdf     (PRE)
FAR_Organized/FAR{1-8}/intervention_final.xdf  (POST)
```

