# Metrics Playground Guide

**Date:** 2025-10-01
**Purpose:** How to use the Metrics Playground to explore capabilities

---

## 🎯 What is the Metrics Playground?

A new dashboard page that **tests and showcases** all the sophisticated metrics modules you have.

**Key Features:**
1. **Interactive Testing** - Select participant/session and run all metrics
2. **Visual Results** - See what each module outputs
3. **Adapter Validation** - Tests if UnifiedDataLoader → EventProcessor bridge works
4. **Capability Discovery** - Understand what analyses you can do

---

## 🚀 How to Use

### Step 1: Open Dashboard
```bash
streamlit run dashboard.py
```

Navigate to: **🎮 Metrics Playground**

### Step 2: Select Participant & Session
- Pick a participant (FAR1-4, FAR6-8)
- Pick a session (I1, I2, etc.)
- Click **"🚀 Run All Metrics Tests"**

### Step 3: Explore Results

The page has **4 tabs**, each testing a different metrics module:

#### Tab 1: 🎯 Control Adaptation
**Tests:** `metrics/control_adaptation.py`

**What It Shows:**
- ✅ Direct control success rate
- ✅ Inverted control success rate
- ✅ Adaptation rate (how well they adapt)
- ✅ Movement efficiency comparison
- ✅ Completion times

**If It Works:**
- You'll see charts comparing direct vs inverted performance
- Green success message
- Detailed metrics

**If It Fails:**
- Red error message
- Checkbox to show traceback
- Indicates adapter needs fixes

**Clinical Relevance:**
- ✅ **Hypothesis 1:** Early Adaptation Predicts Recovery
- ✅ **Hypothesis 4:** Efficiency Recovers Before Speed

---

#### Tab 2: 🧠 Working Memory
**Tests:** `metrics/working_memory.py`

**What It Shows:**
- Memory capacity estimation
- Checking patterns
- Memory decay rate

**Clinical Relevance:**
- ✅ **Hypothesis 3:** Strategic Checking U-Curve

---

#### Tab 3: ❌ Error Recovery
**Tests:** `metrics/error_recovery.py`

**What It Shows:**
- Error type classification
- Recovery strategy identification
- Learning from mistakes

**Clinical Relevance:**
- ✅ **Hypothesis 5:** Error Type Evolution

---

#### Tab 4: 📍 Station Analysis
**Tests:** `metrics/station_analysis.py`

**What It Shows:**
- Per-station difficulty
- Station patterns
- Position effects

**Clinical Relevance:**
- General context (not core hypotheses)

---

## 🔬 What to Look For

### ✅ Success Indicators
- Green "✅ Adapter works!" message
- Charts and visualizations display
- Metrics show reasonable values (0-1 range, not NaN)
- Number of sequences analyzed > 0

### ❌ Failure Indicators
- Red error message
- "No sequences found in data"
- Python tracebacks
- NaN or None values everywhere

### Common Issues

**Issue 1: "No sequences found"**
- **Cause:** EventProcessor.get_sequences() not finding Type 10/18 events
- **Debug:** Check event type distribution (shown in expander)
- **Fix:** May need to adjust SequenceTracker logic for data format

**Issue 2: "TypeError: unsupported operand"**
- **Cause:** Data structure mismatch (DataFrame vs List[Dict])
- **Debug:** Check adapter conversion in traceback
- **Fix:** Add type conversions in adapter layer

**Issue 3: Module crashes**
- **Cause:** Metrics module expects different data structure
- **Debug:** Click "Show traceback" checkbox
- **Fix:** May need to modify metrics module OR write custom implementation

---

## 📊 Event Type Distribution

The playground shows event type distribution to help debug:

```
Type 4 (OBJECT_MOVE_START): 234
Type 5 (OBJECT_MOVE_END): 234
Type 9 (DEVICE_STATS): 12450
Type 10 (TASK_UPDATE): 39
Type 11 (CORRECT_PLACEMENT): 180
Type 12 (INCORRECT_PLACEMENT): 54
Type 13 (SCORE_CHANGE): 180
Type 14 (MULTIPLIER_CHANGE): 180
Type 18 (BUTTON_PRESS): 39
```

**Key Events for Metrics:**
- **Type 4:** IsMirrored flag for control type
- **Type 10:** Task configuration (NumberOfBirds, BirdBathShape)
- **Type 11/12:** Success/failure (for adaptation, learning)
- **Type 18:** Menu checks (for memory analysis)

If these are missing or low, metrics will fail.

---

## 🎯 Next Steps After Testing

### If Adapter Works (Ideal Scenario)
1. ✅ Adapter successfully bridges UnifiedDataLoader → EventProcessor
2. ✅ Metrics modules produce valid results
3. ✅ Visualizations display correctly

**Action:** Use metrics modules directly in Clinical Hypotheses page!

**Implementation:**
```python
# pages/clinical_hypotheses.py

from pages.metrics_playground import (
    convert_events_to_dataframe,
    test_control_adaptation
)

def calculate_hypothesis_1(participant, sessions):
    """Hypothesis 1: Early Adaptation"""
    early_sessions = sessions[:3]  # Sessions 1-3

    results = []
    for session in early_sessions:
        events = loader.load_events(participant, session)
        metrics = test_control_adaptation(events)
        results.append(metrics)

    # Calculate early adaptation rate
    avg_adaptation = np.mean([r['adaptation_rate'] for r in results])
    return avg_adaptation
```

---

### If Adapter Fails (Fallback Scenario)
1. ❌ Adapter can't bridge the two systems
2. ❌ Data structure mismatches
3. ❌ Metrics modules incompatible

**Action:** Extract algorithms, rewrite in dashboard style

**Implementation:**
```python
# pages/clinical_hypotheses.py

def calculate_adaptation_rate_custom(events: List[Dict]) -> float:
    """
    Custom implementation inspired by control_adaptation.py
    But using simple event filtering (dashboard style)
    """
    # Filter for placement events
    placements = [e for e in events if e.get('Type') in [11, 12]]

    # Get control types from Type 4 events
    control_map = {}
    for e in events:
        if e.get('Type') == 4:
            time = e.get('RelativeTime', 0)
            is_mirrored = e.get('Data', {}).get('IsMirrored', False)
            control_map[time] = 'inverted' if is_mirrored else 'direct'

    # Calculate success rates
    direct_success = 0
    direct_total = 0
    inverted_success = 0
    inverted_total = 0

    for p in placements:
        # Match to nearest control event
        p_time = p.get('RelativeTime', 0)
        control = 'direct'  # default

        # Find closest control type
        closest_time = min(control_map.keys(),
                          key=lambda t: abs(t - p_time),
                          default=None)
        if closest_time and abs(closest_time - p_time) < 10:
            control = control_map[closest_time]

        if control == 'direct':
            direct_total += 1
            if p.get('Type') == 11:  # CORRECT
                direct_success += 1
        else:
            inverted_total += 1
            if p.get('Type') == 11:
                inverted_success += 1

    direct_rate = direct_success / direct_total if direct_total > 0 else 0
    inverted_rate = inverted_success / inverted_total if inverted_total > 0 else 0

    adaptation_rate = inverted_rate / direct_rate if direct_rate > 0 else 0
    return min(adaptation_rate, 1.0)
```

**Pros:**
- ✅ Fully control implementation
- ✅ Match existing dashboard style
- ✅ Easy to debug
- ✅ No dependency on metrics modules

**Cons:**
- ❌ Duplicate some logic
- ❌ Less sophisticated
- ❌ More code to maintain

---

## 🧪 Testing Strategy

### Test with These Participants (Known Good Data):

1. **FAR7** - Full dataset, good performance
2. **FAR6** - Full dataset, varied performance
3. **FAR1** - XDF format (test format compatibility)
4. **FAR4** - LSL JSON format (test format compatibility)

### What to Test:

**Test 1: Format Compatibility**
- Try FAR1 (XDF), FAR4 (JSON), FAR6 (JSONL)
- Ensure adapter works for all 3 formats
- Check if sequence extraction consistent

**Test 2: Data Quality**
- Try sessions with many sequences (I1, I2)
- Try sessions with few sequences (I12+)
- Check handling of edge cases

**Test 3: Results Validation**
- Do adaptation rates make sense? (0-1 range)
- Do success rates look reasonable? (40-90%)
- Do charts display correctly?

---

## 📝 Documentation Template

After testing, fill this out:

```markdown
## Metrics Module Test Results

**Participant:** FAR6
**Session:** I1
**Date:** 2025-10-01

### control_adaptation.py
- **Status:** ✅ Works / ❌ Fails
- **Sequences Found:** 12
- **Direct Success Rate:** 85%
- **Inverted Success Rate:** 65%
- **Adaptation Rate:** 0.76
- **Issues:** None / [describe issues]
- **Use for Hypotheses:** Yes / No

### working_memory.py
- **Status:** ✅ Works / ❌ Fails
- **Memory Capacity:** 4.2
- **Primary Strategy:** "Frequent Checking"
- **Issues:** None / [describe issues]
- **Use for Hypotheses:** Yes / No

### error_recovery.py
- **Status:** ✅ Works / ❌ Fails
- **Errors Found:** 8
- **Recovery Rate:** 75%
- **Issues:** None / [describe issues]
- **Use for Hypotheses:** Yes / No

### station_analysis.py
- **Status:** ✅ Works / ❌ Fails
- **Hardest Station:** Station 4
- **Issues:** None / [describe issues]
- **Use for Hypotheses:** No (context only)

---

**Decision:** Use adapter / Use custom implementations
**Next Step:** Build Clinical Hypotheses page
```

---

## 🎯 Expected Outcomes

### Best Case Scenario
- ✅ All 4 modules work
- ✅ Adapter is solid
- ✅ Results make clinical sense
- ✅ Can use metrics directly in hypotheses

**Timeline:** Clinical Hypotheses page in 1-2 days

---

### Realistic Scenario
- ✅ 2-3 modules work
- ⚠️ 1-2 modules need fixes
- ✅ Adapter mostly works with tweaks
- ⚠️ Need hybrid approach (adapter + custom)

**Timeline:** Clinical Hypotheses page in 3-4 days

---

### Worst Case Scenario
- ❌ Adapter fundamentally broken
- ❌ Data structures incompatible
- ❌ Metrics modules need major refactor

**Timeline:** Fall back to custom implementations (5-7 days)

---

## 📚 Related Documentation

- `METRICS_AUDIT.md` - Detailed module analysis
- `CODEBASE_ASSESSMENT.md` - Architecture overview
- `ANALYSIS_ROADMAP.md` - Clinical hypotheses specifications
- `COMPLETE_GAME_MECHANICS_AND_DATA_GUIDE.md` - Event types reference

---

## ✅ Checklist

Before moving to Clinical Hypotheses page:

- [ ] Tested Metrics Playground with FAR7/I1
- [ ] Tested with FAR6/I1 (different participant)
- [ ] Tested with FAR1/I1 (XDF format)
- [ ] Tested with FAR4/I1 (JSON format)
- [ ] Documented which modules work
- [ ] Decided: Use adapter OR custom implementations
- [ ] Identified any data quality issues
- [ ] Validated results make clinical sense

---

**Ready to build Clinical Hypotheses page once testing complete!**

