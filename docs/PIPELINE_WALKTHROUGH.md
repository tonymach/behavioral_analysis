# 🚀 Complete Pipeline Walkthrough - What Actually Happens

## Overview: The Journey of Your Data

```
Raw JSONL Files → Data Loading → Event Processing → 10 Analysis Modules → Results
```

Let me walk you through EXACTLY what happens when you run:
```python
pipeline.analyze_participant_session('FAR6', 'I1')
```

---

## Step 1: Data Loading 📁
**File: `core/data_loader.py`**

### What happens:
1. **Finds the files**: Goes to `/Flight/FAR6/Intervention/I1/`
2. **Reads JSONL chunks**: Opens `data_0.txt`, `data_1.txt`, etc.
3. **Parses each line**: Each line is a JSON event like:
   ```json
   {"EventType": 18, "Timestamp": "10:23:45.123", "Details": "ButtonPress"}
   ```
4. **Creates DataFrame**: Combines all events into one big table
5. **Caches it**: Saves processed data as `.pkl` file so next time is instant

**You get**: 179,000 events loaded in ~2 seconds

---

## Step 2: Event Processing 🎯
**File: `core/event_processor.py`**

### What happens:
1. **Separates event types**:
   - Button presses (menu checks)
   - Object manipulations (grab, move, release)
   - Errors
   - Task completions

2. **Aligns timestamps**: Converts all times to seconds from start

3. **Extracts sequences**: Groups events into meaningful chunks:
   ```
   [Menu Check] → [Station 1] → [Station 2] → [Station 3] → [Menu Check]
   ```

4. **Identifies trials**: Each 6-station sequence = 1 trial

**You get**: Organized event sequences ready for analysis

---

## Step 3: Working Memory Analysis 🧠
**File: `metrics/working_memory.py`**

### What happens:
1. **Counts stations between menu checks**:
   ```python
   menu_check_1 -----> 3 stations -----> menu_check_2
   # Memory span = 3
   ```

2. **Tracks forgetting patterns**:
   - Which positions get forgotten? (usually middle ones)
   - Serial position effects (remember first/last better)

3. **Detects chunking**:
   - Does person remember as "123-456" or "12-34-56"?

4. **Measures growth**:
   - Session start: remembers 2 stations
   - Session end: remembers 4 stations
   - Growth rate = improvement!

**You get**: `average_span: 3.4 stations`

---

## Step 4: Uncertainty Detection 😰
**File: `metrics/uncertainty.py`**

### What happens:
1. **Monitors controller path**:
   - Smooth path = confident
   - Wobbly path = uncertain

2. **Analyzes gaze patterns**:
   - Looking everywhere = confused
   - Focused gaze = knows what to do

3. **Detects cascade pattern**:
   ```
   T-3s: Hand starts wobbling
   T-2s: Eyes start wandering
   T-1s: Body position shifts
   T=0:  Gives up and checks menu
   ```

4. **Calculates confidence score**: 0 (lost) to 1 (certain)

**You get**: `uncertainty_episodes: 12, confidence: 0.72`

---

## Step 5: Path Efficiency 🎯
**File: `metrics/path_efficiency.py`**

### What happens:
1. **Measures actual vs optimal path**:
   ```
   Optimal: A ——————> B (straight line)
   Actual:  A ~~~∿∿~> B (curved path)
   Efficiency = optimal_distance / actual_distance
   ```

2. **Classifies movement strategy**:
   - Direct (efficient)
   - Curved (exploratory)
   - Hesitant (lots of stops)

3. **Tracks improvement**:
   - Early: 60% efficiency (lots of wandering)
   - Late: 85% efficiency (knows where to go)

**You get**: `global_efficiency: 0.68`

---

## Step 6: Station Analysis 📍
**File: `metrics/station_analysis.py`**

### What happens:
1. **Analyzes each of 6 stations**:
   - Success rate per station
   - Time spent at each
   - Common errors at each

2. **Creates difficulty heatmap**:
   ```
   Station 1: ████████ 80% success (easy!)
   Station 4: ██ 20% success (hard!)
   ```

3. **Tracks approach patterns**:
   - How do they approach each station?
   - Where do they look first?

**You get**: Station-by-station breakdown of performance

---

## Step 7: Behavioral Signatures 👤
**File: `metrics/behavioral_signatures.py`**

### What happens:
1. **Creates multi-dimensional profile**:
   - **Cognitive**: memory, flexibility, decision-making
   - **Spatial**: movement range, exploration
   - **Visual**: gaze efficiency, scan patterns
   - **Motor**: smoothness, accuracy, coordination

2. **Calculates composite scores**:
   ```python
   cognitive_score = 0.7 (good memory/flexibility)
   motor_score = 0.4 (shaky control)
   spatial_score = 0.8 (good navigation)
   ```

3. **Generates recommendations**:
   "Focus on motor control training"

**You get**: Complete behavioral profile

---

## Step 8: Phenotype Classification 🏷️
**File: `metrics/phenotype_classifier.py`**

### What happens:
1. **Matches behavior to 6 types**:
   - Cautious Checker (checks menu often)
   - Confident Performer (fast, some errors)
   - Error-Driven Checker (checks after mistakes)
   - Spatial Explorer (uses movement to remember)
   - Methodical Processor (systematic)
   - Adaptive Learner (improves quickly)

2. **Calculates match scores**:
   ```python
   cautious_score = check_frequency * accuracy
   confident_score = speed * (1 - check_frequency)
   # etc...
   ```

3. **Picks best match with confidence**

**You get**: `phenotype: "Adaptive Learner" (78% confidence)`

---

## Step 9: Temporal Windows ⏱️
**File: `metrics/temporal_windows.py`**

### What happens:
1. **Extracts critical time periods**:
   - **Pre-menu check** (2s before): What happens before they give up?
   - **Post-error** (3s after): How do they recover?
   - **Inter-station transitions**: How smooth are transitions?

2. **Analyzes each window**:
   ```python
   pre_menu_window = {
       'path_efficiency': 0.3,  # Gets inefficient
       'gaze_entropy': 2.8,     # Looking everywhere
       'decision_latency': 1.2   # Takes longer to decide
   }
   ```

3. **Detects cognitive load periods**

**You get**: Moment-by-moment behavior analysis

---

## Step 10: Error Recovery 🔄
**File: `metrics/error_recovery.py`**

### What happens:
1. **Tracks error response**:
   - Detection latency (how fast they notice)
   - Recovery strategy (retry? pause? give up?)

2. **Measures emotional regulation**:
   - Frustration indicators (rapid button presses)
   - Stress signs (hand tremor)

3. **Identifies learning**:
   ```python
   error_1: recovery_time = 5.2s
   error_5: recovery_time = 2.1s  # Getting better!
   ```

**You get**: `recovery_rate: 0.73, avg_frustration: 0.4`

---

## Step 11: Learning Curves 📈
**File: `metrics/learning_curves.py`**

### What happens:
1. **Fits mathematical curves**:
   - Exponential: fast early, slow later
   - Logistic: S-shaped learning
   - Power law: consistent improvement

2. **Detects plateaus and breakthroughs**:
   ```
   Sessions 1-3: Rapid improvement
   Sessions 4-6: Plateau (stuck!)
   Session 7: Breakthrough!
   ```

3. **Measures skill transfer**:
   "Better motor control → faster completion"

**You get**: `learning_rate: 0.05, plateau_at_session: 5`

---

## Step 12: Clinical Prediction 🏥
**File: `models/clinical_predictor.py`**

### What happens:
1. **Takes all previous metrics as input**

2. **Predicts outcome**:
   ```python
   features = [memory_span, success_rate, phenotype...]
   outcome = model.predict(features)
   # "Good Recovery (75% confidence)"
   ```

3. **Forecasts trajectory**:
   - Sessions needed: 30
   - Expected final performance: 85%

4. **Recommends interventions**:
   - "Use gamification (frustrated easily)"
   - "Increase difficulty adaptively"

**You get**: Complete clinical predictions

---

## Step 13: Results Compilation 📊
**File: `main_pipeline.py`**

### What happens:
1. **Combines all results**:
   ```python
   results = {
       'working_memory': {...},
       'uncertainty': {...},
       'phenotype': {...},
       'prediction': {...},
       # ... all 10 modules
   }
   ```

2. **Saves to disk**:
   - JSON for detailed analysis
   - CSV for spreadsheet viewing

3. **Generates summary**:
   "Adaptive Learner with good recovery potential"

---

## The Parallel Magic ⚡

When you run the parallel version:

1. **Main process** finds all sessions (I1, I2...I10)
2. **Spawns 10 workers** (one per CPU core)
3. **Each worker** runs the ENTIRE pipeline above
4. **All at once!** Session I1 on Core 1, I2 on Core 2, etc.
5. **Results merge** back to main process
6. **Longitudinal analysis** compares across sessions

---

## What You See in Terminal

```
🔄 I1 → CPU SpawnProcess-1    # Session assigned to CPU core
Loading data...                # Step 1
Processing events...           # Step 2
Analyzing working memory...    # Steps 3-11 running
✅ I1 done in 4.3s            # Complete!
```

---

## Final Output Files

1. **FAR6_ultra_parallel_results.csv**: Summary table
   ```csv
   session, memory_span, success_rate, phenotype
   I1, 3.2, 0.65, Cautious Checker
   I2, 3.5, 0.70, Cautious Checker
   I3, 3.8, 0.73, Adaptive Learner
   ```

2. **FAR6_complete_analysis.json**: Everything!
   ```json
   {
     "I1": {
       "working_memory": {...},
       "uncertainty": {...},
       // ... 500+ metrics
     }
   }
   ```

---

## The Magic ✨

All of this happens in ~4 seconds per session when running in parallel. Without this pipeline, a human would need WEEKS to extract these patterns from the raw data!

**Bottom line**:
- Feed it raw AR data
- It runs 10+ sophisticated analyses
- Tells you exactly how someone's brain works
- Predicts their recovery
- All automatically!

Pretty wild, right? 🤯