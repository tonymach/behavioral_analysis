# Codebase Assessment & Implementation Strategy

**Date:** 2025-10-01
**Purpose:** Assess current state and resolve the "catch-22" in todos

---

## 📦 Current Codebase Inventory

### ✅ What Actually Works Right Now

**1. Core Infrastructure (SOLID)**
- `core/unified_loader.py` - Loads all 3 data formats (XDF, LSL JSON, JSONL) ✅
- `core/data_structures.py` - Data models ✅
- `core/sequence_tracker.py` - Tracks game sequences ✅
- `core/event_processor.py` - Processes events ✅

**2. Dashboard (WORKING)**
- `dashboard.py` - Main Streamlit app ✅
- `pages/overview.py` - Cross-participant comparison ✅
- `pages/participant_detail.py` - Individual progression ✅
- `pages/reading_time.py` - HMD-based reading time ✅
- `pages/movement_3d.py` - 3D spatial visualization (with same-space view) ✅
- `pages/statistical_comparison.py` - Side-by-side stats ✅
- `pages/data_utils.py` - Data loading utilities ✅

**3. Metrics Modules (EXIST BUT UNCLEAR IF USED)**
- `metrics/behavioral_signatures.py` (31KB) - Behavior pattern analysis
- `metrics/control_adaptation.py` (16KB) - Control scheme adaptation
- `metrics/error_recovery.py` (33KB) - Error analysis
- `metrics/learning_curves.py` (32KB) - Learning progression
- `metrics/phenotype_classifier.py` (22KB) - Participant clustering
- `metrics/scoring_analysis.py` (17KB) - Score analysis
- `metrics/station_analysis.py` (28KB) - Station-level analysis
- `metrics/temporal_windows.py` (22KB) - Time-based windows
- `metrics/uncertainty.py` (12KB) - Uncertainty quantification
- `metrics/working_memory.py` (16KB) - Memory capacity

**4. Tests (EXIST)**
- `tests/test_score_validation.py`
- `tests/test_sequence_tracking.py`
- `tests/test_task_configuration.py`
- `tests/test_data_quality.py`

**5. Data (AVAILABLE)**
- `participant_questionnaire_data.csv` - PRE/POST assessments ✅
- Raw participant data in various formats ✅

---

## 🎯 Current Todo List Analysis

### The Catch-22 Situation

Looking at the current todos:

```
1. [in_progress] Create Clinical Hypotheses Dashboard page (Phase 0 - HIGHEST PRIORITY)
2. [pending] Implement Hypothesis 1: Early Adaptation Predicts Recovery
3. [pending] Implement Hypothesis 2: Complexity Breakdown Point Shifts
4. [pending] Implement Hypothesis 3: Strategic Checking U-Curve
5. [pending] Implement Hypothesis 4: Efficiency Recovers Before Speed
6. [pending] Implement Hypothesis 5: Error Type Evolution
7. [pending] Update dashboard.py to include clinical hypotheses page
```

**The Problem:** These todos are from the ROADMAP which listed MANY priorities:
- Phase 0: Clinical Hypotheses (NEW highest priority)
- Phase 1: Task Complexity Analysis, Control Adaptation
- Phase 2: Eye Tracking Dashboard
- Priority 4: Strategic Decision Making
- Priority 5: Spatial Navigation
- Priority 6: Error Analysis
- Plus: Unit tests, data export, etc.

**The Catch-22:**
You have **existing metrics modules** that likely already do some of this work, BUT:
1. You don't know if they're wired up to the dashboard
2. You don't know if they actually work with the data
3. The roadmap wants NEW pages, but you may already have code for them
4. Building from scratch = duplicating work
5. Using existing code = potential bugs/incompatibility

---

## 🔍 Key Questions to Answer

### Question 1: Are the metrics modules actually used?
Let me check if any dashboard pages import them...

**Finding:** The dashboard pages use `data_utils.py` which has custom metric calculations, NOT the metrics modules.

**Implication:** The metrics/ folder is **orphaned code** - possibly from an earlier version or parallel development.

### Question 2: What data is actually available in events?

From COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md:
- ✅ Type 4/5/6: Object movement with `IsMirrored` flag (for control adaptation)
- ✅ Type 9: Eye tracking data (gaze, pupil, behavior)
- ✅ Type 10: Task updates with `NumberOfBirds`, `BirdBathShape`, `Scenario`
- ✅ Type 11/12: Correct/incorrect placements
- ✅ Type 13/14: Score/multiplier changes
- ✅ Type 18: Menu checks

**All the data you need IS available in the events!**

### Question 3: What's the simplest path forward?

**Two options:**

**Option A: Use Existing Metrics Modules (IF they work)**
- Pros: Don't duplicate work, leverage existing code
- Cons: Need to verify they work, wire them up to dashboard, debug issues
- Risk: High - code may be outdated/broken

**Option B: Build Dashboard Pages from Scratch Using data_utils.py Pattern**
- Pros: Clean, modern, matches existing dashboard style, you control everything
- Cons: More code to write, ignores existing work
- Risk: Low - proven pattern

---

## 💡 RECOMMENDED STRATEGY

### Phased Approach: Start Small, Validate, Expand

**Phase 0: Single-Page Validation (2-3 hours)**
Build ONE hypothesis on ONE new dashboard page as proof-of-concept:
- Create `pages/clinical_hypotheses.py`
- Implement ONLY Hypothesis 1: Early Adaptation Predicts Recovery
- Use simple event queries (like data_utils.py does)
- Show binary results for each participant
- Add to dashboard navigation

**Why start here:**
- Tests if the data actually supports the hypothesis
- Validates the approach works
- Small scope = easy to debug
- Proves value before investing more time

**Phase 1: Decide on Existing Code (1 hour)**
Once you have ONE working hypothesis:
- Check if `metrics/control_adaptation.py` has useful code
- If yes: Refactor it to match dashboard style
- If no: Continue with custom approach

**Phase 2: Expand Clinical Hypotheses (4-6 hours)**
Add the remaining 4 hypotheses to the same page:
- Hypothesis 2: Complexity breakdown
- Hypothesis 3: Checking U-curve
- Hypothesis 4: Efficiency vs speed
- Hypothesis 5: Error type evolution

**Phase 3: Address Other Roadmap Items (LATER)**
After clinical hypotheses work:
- Task Complexity Analysis page
- Eye Tracking Dashboard
- Unit tests
- Etc.

---

## 🎯 Immediate Action Plan

### What to Do Right Now

**1. Clear the Todo List (clean slate)**
Replace with focused, achievable todos:

```
1. Create pages/clinical_hypotheses.py with Hypothesis 1 only
2. Add hypothesis page to dashboard navigation
3. Test with real participant data
4. Validate results make sense
5. Expand to all 5 hypotheses
```

**2. Ignore These for Now**
- Existing metrics/ modules (revisit later)
- Roadmap Priorities 1-12 (clinical hypotheses are Phase 0)
- Unit tests (do after features work)
- Data export (nice-to-have)

**3. Focus on Clinical Value**
The clinical hypotheses page is:
- ⭐ Highest priority (Phase 0)
- 🎯 Clear research questions
- 📊 Simple outputs (binary + stats)
- 🏥 Real clinical value for PPCS recovery study

---

## 📋 Simplified Todo List

**NOW:**
1. Create `pages/clinical_hypotheses.py` with Hypothesis 1 only
2. Wire it into `dashboard.py` navigation
3. Test with participant data

**NEXT:**
4. Add Hypotheses 2-5 to same page
5. Load questionnaire data for correlations

**LATER:**
6. Evaluate existing metrics/ modules
7. Build other roadmap pages
8. Write unit tests

---

## 🔧 Technical Notes

### Data Access Pattern (Proven to Work)

```python
from core.unified_loader import UnifiedDataLoader
import pandas as pd

# Load data
loader = UnifiedDataLoader()
participants = [p for p in loader.get_participants() if p != 'FAR5']

for participant in participants:
    sessions = loader.get_sessions(participant)

    for session in sessions:
        events = loader.load_events(participant, session)

        # Filter events
        type_10_events = [e for e in events if e.get('Type') == 10]
        type_11_events = [e for e in events if e.get('Type') == 11]
        # etc.
```

### Hypothesis 1 Pseudocode

```python
# For each participant:
#   Early sessions (1-3):
#     - Find Type 4 events with IsMirrored=True
#     - Find Type 11/12 events (correct/incorrect)
#     - Calculate: trials_to_baseline_accuracy
#
#   Final session (12+):
#     - Calculate final composite score
#
#   Load questionnaire data (POST - PRE):
#     - Get improvement scores
#
#   Correlate:
#     - early_adaptation_rate vs final_outcome
#     - Report: r, p-value, "Supports"/"Doesn't Support"
```

---

## ✅ Resolution of Catch-22

**The catch-22 was:**
- Too many priorities
- Unclear if existing code works
- Fear of duplicating OR breaking things

**The resolution:**
1. **Prioritize ruthlessly** - Only Phase 0 clinical hypotheses
2. **Start small** - One hypothesis, one page
3. **Use proven patterns** - Copy data_utils.py style
4. **Ignore old code** - Revisit metrics/ modules later if needed
5. **Validate early** - Test with real data immediately

This gets you:
- ✅ Momentum (shipping features)
- ✅ Learning (what works with your data)
- ✅ Value (research-relevant outputs)
- ✅ Confidence (proven approach)

---

**Decision Point:** Do you want to proceed with building Hypothesis 1 on a new clinical_hypotheses page?

