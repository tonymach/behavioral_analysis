# FAR6 Data Exclusion Documentation

**Date**: 2025-10-08
**Issue**: Clock desynchronization in intervention_01.xdf
**Impact**: FAR6 excluded from PRE-POST fNIRS analysis

---

## Problem Description

FAR6's `intervention_01.xdf` file contains a **LSL clock synchronization failure** that makes the fNIRS data unusable for task-locked analysis.

### Evidence

```
fNIRS Stream:
  Start: 486083.91s
  End: 5616.26s
  Duration: -480467.65s (NEGATIVE!)
  Samples: 31548

Task Events:
  Start: 2335.13s
  End: 3450.76s
  Duration: 1115.63s

Overlap: 0/26 tasks within fNIRS timestamp range
```

The fNIRS stream timestamps **wrap around** (start > end), indicating the LSL clock reset during recording or wasn't properly synchronized between devices.

### Impact

- **Baselines**: ✓ assessment_01 and assessment_final work fine (21 rest periods each)
- **POST intervention**: ✓ intervention_final works fine (42 tasks, all fNIRS data present)
- **PRE intervention**: ✗ intervention_01 fNIRS timestamps don't overlap with task events

### Result

FAR6 cannot be included in PRE-POST comparisons because:
1. No valid PRE (intervention_01) fNIRS data during tasks
2. POST (intervention_final) data exists but has nothing to compare to

**Final n**: 6 participants (FAR1, 4, and 8 also excluded for other reasons)

---

## Technical Details

### What Worked

1. `extract_baseline_metrics()` successfully extracts from assessment sessions
   - assessment_01: 16 channels, 22503 samples ✓
   - assessment_final: 16 channels, 22504 samples ✓

2. `extract_task_metrics()` successfully extracts from intervention_final
   - 42 tasks processed
   - All 16 fNIRS channels present
   - Z-scores calculated correctly

### What Failed

`extract_task_metrics()` for intervention_01 finds:
- Movement metrics (HMD velocity) ✓
- fNIRS channels: **MISSING** ✗

Reason: The timestamp mask `(timestamps >= task_start) & (timestamps <= task_end)` returns zero samples because fNIRS timestamps (486083→5616) don't overlap with task timestamps (2335→3450).

---

## Recommendation

**Exclude FAR6 from PRE-POST analysis.**

Alternative approaches:
1. ~~Attempt XDF clock correction~~ - Not reliable for research data
2. ~~Use only POST data~~ - No PRE baseline to compare
3. **Accept n=6** - Most conservative and scientifically sound

---

## Verified By

Debug script: `behavioral_analysis/scripts/check_far6_fnirs_timing.py`

```bash
python behavioral_analysis/scripts/check_far6_fnirs_timing.py
```

Output confirms zero task-fNIRS overlap due to clock wrap-around.
