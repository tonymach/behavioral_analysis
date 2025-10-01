# Complete AR Memory Game: Mechanics & Data Reference

**Last Updated:** 2025-10-01
**Purpose:** Comprehensive reference for game mechanics, event types, and available data streams

---

## 🎮 Game Flow Overview

### Phase 1: Sequence Presentation (8 seconds)
1. **Red Button Press** → Type 18 (BUTTON_PRESS/MENU_CHECK) event fires
2. **6-Digit Sequence Appears** → Floating numbers in AR space (e.g., "3, 1, 4, 5, 2, 6")
3. **Type 10 (TASK_UPDATE)** event fires with complete task configuration for all 6 stations
4. **Digits Disappear** after 8 seconds
5. **Player must remember sequence** to visit stations in correct order

### Phase 2: Station Execution (Repeat 6 times per sequence)

**For each station in the memorized sequence:**

#### Step 1: Navigation
- Player navigates to station number matching current sequence position
- **Tracked by:** Type 9 (DEVICE_STATS) @ ~50 Hz - HMD position data

#### Step 2: Bird Spawning & Task Configuration
Birds spawn at bird bath with specific configuration:

| Birds | Task Type | Description |
|-------|-----------|-------------|
| **1** | Simple Matching | Match bird color to one of 4 colored nests |
| **2** | Identification | Bath shows color → find which of 2 birds matches |
| **3** | Complex | Bath shows color → identify correct bird from 3 options |

**Control Scheme (based on bath shape):**
- **Circle Bath (Shape=1):** Direct/normal controls
- **Square Bath (Shape=0):** Inverted/mirrored controls

#### Step 3: Object Manipulation
- **Grab bird:** Type 4 (OBJECT_MOVE_START) - includes `IsMirrored` flag
- **Move bird:** Type 5 (OBJECT_MOVE) @ ~65 Hz - continuous position tracking
- **Release bird:** Type 6 (OBJECT_MOVE_END) - includes total distance & duration

#### Step 4: Placement Outcome
- **Correct placement:** Type 11 (CORRECT_PLACEMENT) → Score increases
- **Incorrect placement:** Type 12 (INCORRECT_PLACEMENT) → Can retry

#### Step 5: Scoring & Multiplier
- **Score calculation:** Points = 1 × Current Multiplier
- **Type 13 (SCORE_CHANGE)** fires with new score
- **Type 14 (MULTIPLIER_CHANGE)** fires - multiplier increments (max 6)
- **Multiplier reset conditions:**
  - Player presses menu button (checks sequence)
  - New sequence starts

### Phase 3: Decision Point (After each station)

Player chooses:
1. **Continue from memory** → Multiplier keeps growing (max 21 points per sequence)
2. **Press menu button** → Type 18 fires, sequence revealed, multiplier resets to 1

---

## 📊 Complete Event Type Reference

### High-Frequency Continuous Data

#### Type 9: DEVICE_STATS (~50 Hz, 72,406 events per 25-min session)

**Head Tracking:**
```json
{
  "HMDPos": {"x": 0.5, "y": 1.6, "z": 2.1},
  "HMDRot": {"x": 0, "y": 0.7, "z": 0, "w": 0.7},
  "HMDDevicePos": {...},
  "HMDCenterEyePos": {...},
  "HMDTrackingState": 3
}
```

**Controller Tracking:**
```json
{
  "DevicePos": {"x": 0.3, "y": 1.2, "z": 1.8},
  "DeviceRot": {...},
  "DeviceVel": {"x": 0.1, "y": 0.05, "z": 0.2},
  "DeviceAngVel": {...},
  "Trigger": 0.8,          // 0-1 analog
  "GripButton": 1.0,       // 0-1 analog
  "MenuButton": 0.0,       // 0-1 digital
  "Primary2DAxis": {"x": 0, "y": 0}
}
```

**Eye Tracking (Magic Leap 2):**
```json
{
  "EyeTracking": {
    "IsTracked": true,
    "GazePosition": {"x": 0.39, "y": 1.15, "z": -0.31},
    "GazeRotation": {...},
    "GazeDirection": {"x": -0.17, "y": -0.12, "z": 0.98},
    "GeometricData": [
      {
        "Eye": "Left",
        "EyeOpenness": 0.926,
        "EyeInSkullPosition": {"x": 176, "y": 166, "z": 0}
      },
      {
        "Eye": "Right",
        "EyeOpenness": 0.730,
        "EyeInSkullPosition": {"x": 209, "y": 198, "z": 0}
      }
    ],
    "PupilData": [
      {
        "Eye": "Left",
        "PupilDiameter": 3.27  // millimeters
      },
      {
        "Eye": "Right",
        "PupilDiameter": 3.64
      }
    ],
    "GazeBehavior": {
      "Type": "Pursuit",      // Fixation, Saccade, Pursuit
      "Duration": 33325195,   // microseconds
      "Amplitude": 0.155,     // degrees
      "Direction": 174.9,     // degrees
      "Velocity": 0.587       // deg/sec
    },
    "StaticData": {
      "EyeWidthMax": 400.0,
      "EyeHeightMax": 400.0
    },
    "CurrentGazedObject": "BlueJay",
    "GazeTimer": 0.35
  },
  "EyeGazePos": {"x": 0, "y": 0, "z": 0},
  "EyeGazeRot": {...}
}
```

#### Type 5: OBJECT_MOVE (~65 Hz during manipulation)
```json
{
  "ObjectName": "BlueJay",
  "Hierarchy": "Game/TaskSession 3/Bird Controller/BlueJay",
  "IsMirrored": false,
  "Movement": [0.01, 0.02, -0.01],
  "CurrentPosition": [...],
  "CurrentRotation": [...]
}
```

### Medium-Frequency Events

#### Type 4: OBJECT_MOVE_START (~43 per minute)
```json
{
  "ObjectName": "BlueJay",
  "Hierarchy": "Game/TaskSession 3/Bird Controller/BlueJay",
  "IsMirrored": false,      // CRITICAL: Inverted controls if true
  "StartPosition": [-1.48, 0.92, 1.79],
  "StartRotation": [...]
}
```

#### Type 6: OBJECT_MOVE_END (Matches Type 4 1:1)
```json
{
  "ObjectName": "BlueJay",
  "IsMirrored": false,
  "FinalPosition": [...],
  "FinalRotation": [...],
  "TotalDistance": 2.5,
  "Duration": 3.2
}
```

### Low-Frequency Task Events

#### Type 10: TASK_UPDATE (~1 per minute, 59 total)
**Most important event for task analysis!**

```json
{
  "CurrentStep": 1,
  "CurrentScore": 0,
  "CurrentMultiplier": 1.0,
  "IsTandemWalking": false,
  "Tasks": [
    {
      "Scenario": 6,
      "CorrectNestIndex": 1,
      "BirdBathColor": 0,        // 0=Red, 1=Blue, 2=Yellow, 3=Neutral
      "CorrectNestColor": 1,
      "CorrectBirdColor": 0,
      "BirdBathShape": 0,        // 0=Square/Inverted, 1=Circle/Direct
      "NumberOfBirds": 3,        // 1, 2, or 3
      "TaskControllerName": "TaskSession 1"
    }
    // ... 5 more tasks
  ]
}
```

#### Type 11: CORRECT_PLACEMENT (~59 per session)
```json
{
  "TaskSessionTag": "TaskSession3",
  "TaskID": 3,
  "NestID": 4,
  "Score": 1,
  "RemainingTime": 1186.74,
  "IsTandemWalking": false
}
```

#### Type 12: INCORRECT_PLACEMENT (~15 per session)
```json
{
  "AttemptedTaskSessionTag": "TaskSession5",
  "CurrentTaskSessionTag": "5",
  "CurrentScore": 10,
  "RemainingTime": 1141.28
}
```

#### Type 13: SCORE_CHANGE (~59 per session)
```json
{
  "Score": 15,
  "ScoreChange": 3,
  "RecallMultiplier": 3,
  "TaskID": 2,
  "NestID": 1,
  "RemainingTime": 1050.5,
  "IsTandemWalking": false
}
```

#### Type 14: MULTIPLIER_CHANGE (~59 per session)
```json
{
  "NewMultiplier": 4,        // XDF format
  "RecallMultiplier": 4,     // JSONL format (alternative field name)
  "TaskID": 2,
  "NestID": 3,
  "RemainingTime": 1050.5,
  "IsTandemWalking": false
}
```

#### Type 18: BUTTON_PRESS / MENU_CHECK
```json
{
  "GameStarted": true,
  "CurrentScore": 25,
  "RemainingTime": 980.5,
  "IsTandemWalking": false,
  "CurrentTasks": [
    {"TaskID": 3, "NestID": 4},
    {"TaskID": 6, "NestID": 2},
    // ... 4 more
  ]
}
```

---

## 🎯 Task Configuration Details

### Scenario Encoding (1-6)

| Scenario | Shape  | Color   | Birds | Control | Difficulty |
|----------|--------|---------|-------|---------|------------|
| **1**    | Circle | Neutral | 1     | Direct  | Easy       |
| **2**    | Square | Neutral | 1     | Inverted| Medium     |
| **5**    | Circle | Colored | 2     | Direct  | Hard       |
| **6**    | Square | Colored | 3     | Inverted| Very Hard  |

### BirdBathShape Field
- **0 = Square Bath → Inverted/Mirrored Controls** (harder)
- **1 = Circle Bath → Direct/Normal Controls** (easier)

### NumberOfBirds Calculation
```csharp
if (BirdBathColor == Neutral) {
    NumberOfBirds = 1
} else {
    NumberOfBirds = (BirdBathShape == Circle) ? 2 : 3
}
```

### Complexity Score Formula
```
Complexity = NumberOfBirds + (1 if Inverted else 0)
Range: 1-4

Examples:
- 1 bird + direct = 1 (easiest)
- 1 bird + inverted = 2
- 2 birds + direct = 2
- 2 birds + inverted = 3
- 3 birds + direct = 3
- 3 birds + inverted = 4 (hardest)
```

---

## 📈 Analysis Opportunities

### 1. Working Memory & Strategy
**Research Questions:**
- How many stations can participants complete without checking?
- Do they check sequence more before hard tasks (3 birds + inverted)?
- Risk-reward optimization: When do they sacrifice multiplier for certainty?

**Data Sources:**
- Type 18 (menu checks) frequency by task complexity
- Type 10 (task config) to identify upcoming difficulty
- Multiplier progression (Type 14)

**Metrics:**
- Check frequency by scenario difficulty
- Average multiplier reached
- Sequence completion rate without checking

### 2. Motor Control & Adaptation
**Research Questions:**
- How quickly do participants adapt to inverted controls?
- Does adaptation transfer across sessions?
- Speed-accuracy tradeoff patterns?

**Data Sources:**
- Type 4/5/6 (object manipulation) with `IsMirrored` flag
- Movement smoothness, path length, jerk
- Error rates (Type 12) by control type

**Metrics:**
- Time on inverted vs direct controls
- Error rate by control type
- Learning curves across sessions
- Movement efficiency (distance / optimal distance)

### 3. Eye Tracking & Attention
**Research Questions:**
- Where do they look first when birds spawn?
- Gaze-to-action latency?
- Pupil dilation as cognitive load indicator?

**Data Sources:**
- Type 9 EyeTracking: GazePosition, GazeDirection
- PupilData: Left/Right pupil diameter
- GazeBehavior: Fixation, Saccade, Pursuit
- CurrentGazedObject tracking

**Metrics:**
- Fixation count before action
- Gaze dwell time on correct vs incorrect objects
- Pupil diameter by task complexity
- Saccade velocity (fatigue indicator)
- Visual search efficiency

### 4. Spatial Navigation
**Research Questions:**
- Do they take efficient paths between stations?
- Do they look ahead to next station?
- Navigation strategy evolution?

**Data Sources:**
- Type 9 HMDPos (head position tracking)
- Type 9 GazeDirection (where looking)
- Station sequence from Type 10

**Metrics:**
- Path efficiency (actual / optimal distance)
- Navigation time between stations
- Head rotation patterns
- Anticipatory gaze (looking at next station early)

### 5. Cognitive Load
**Research Questions:**
- Which task features induce highest cognitive load?
- Cognitive load vs performance relationship?
- Load prediction from multimodal signals?

**Data Sources:**
- Pupil diameter (Type 9 EyeTracking)
- Fixation patterns
- Movement smoothness degradation
- Response times

**Metrics:**
- Pupil dilation by scenario
- Fixation duration/count
- Motor variability
- Time per complexity level

### 6. Learning & Skill Acquisition
**Research Questions:**
- What improves fastest: memory, motor, or strategy?
- Individual learning trajectories?
- Plateau detection?

**Data Sources:**
- All events across sessions (longitudinal)
- Initial vs final session comparisons
- Within-session improvement

**Metrics:**
- Score progression
- Time reduction by task type
- Error rate decrease
- Check frequency reduction
- Control adaptation rate

---

## 💻 Data Extraction Templates

### Extract Task Complexity for Each Station
```python
from core.unified_loader import UnifiedDataLoader

loader = UnifiedDataLoader()
events = loader.load_events('FAR1', 'I1')

# Get Type 10 events
task_updates = [e for e in events if e.get('Type') == 10]

for update in task_updates:
    tasks = update.get('Data', {}).get('Tasks', [])
    time = update.get('RelativeTime', 0)

    for task in tasks:
        bird_count = task['NumberOfBirds']
        shape = task['BirdBathShape']
        scenario = task['Scenario']

        control = 'Direct' if shape == 1 else 'Inverted'
        complexity = bird_count + (0 if shape == 1 else 1)

        print(f"Time {time:.1f}s: {task['TaskControllerName']} - "
              f"{bird_count} birds, {control} controls, "
              f"Complexity: {complexity}, Scenario: {scenario}")
```

### Extract Eye Tracking Data
```python
# Get eye tracking from Type 9 events
device_stats = [e for e in events if e.get('Type') == 9]

for stat in device_stats[::100]:  # Sample every 100th
    eye_data = stat.get('Data', {}).get('EyeTracking', {})

    if eye_data.get('IsTracked'):
        gaze_dir = eye_data['GazeDirection']
        pupil_left = eye_data['PupilData'][0]['PupilDiameter']
        pupil_right = eye_data['PupilData'][1]['PupilDiameter']
        gaze_behavior = eye_data['GazeBehavior']['Type']

        print(f"Time {stat['RelativeTime']:.1f}s: "
              f"Gaze=({gaze_dir['x']:.2f}, {gaze_dir['y']:.2f}, {gaze_dir['z']:.2f}), "
              f"Pupils=(L:{pupil_left:.2f}, R:{pupil_right:.2f}), "
              f"Behavior={gaze_behavior}")
```

### Calculate Performance by Control Type
```python
# Match OBJECT_MOVE_START with CORRECT/INCORRECT placements
manipulations = {}

for event in events:
    if event.get('Type') == 4:  # OBJECT_MOVE_START
        data = event.get('Data', {})
        obj_name = data['ObjectName']
        is_mirrored = data.get('IsMirrored', False)
        time = event.get('RelativeTime', 0)
        manipulations[time] = {'name': obj_name, 'mirrored': is_mirrored, 'outcome': None}

    elif event.get('Type') in [11, 12]:  # CORRECT or INCORRECT
        time = event.get('RelativeTime', 0)
        # Find closest OBJECT_MOVE_START before this placement
        closest_time = max([t for t in manipulations.keys() if t < time], default=None)
        if closest_time:
            manipulations[closest_time]['outcome'] = 'correct' if event['Type'] == 11 else 'incorrect'

# Analyze by control type
direct_correct = sum(1 for m in manipulations.values() if not m['mirrored'] and m['outcome'] == 'correct')
direct_total = sum(1 for m in manipulations.values() if not m['mirrored'] and m['outcome'] is not None)

inverted_correct = sum(1 for m in manipulations.values() if m['mirrored'] and m['outcome'] == 'correct')
inverted_total = sum(1 for m in manipulations.values() if m['mirrored'] and m['outcome'] is not None)

print(f"Direct Controls: {direct_correct}/{direct_total} = {direct_correct/direct_total*100:.1f}%")
print(f"Inverted Controls: {inverted_correct}/{inverted_total} = {inverted_correct/inverted_total*100:.1f}%")
```

---

## 🔧 Key Implementation Notes

### Field Name Variations Across Formats
- **Multiplier field:** `NewMultiplier` (XDF) vs `RecallMultiplier` (JSONL)
- **Event timing:** `RelativeTime` (always present) vs `Timestamp` (can be None)
- **Position data:** Varies between array `[x,y,z]` and dict `{"x":..., "y":..., "z":...}`

### Data Quality Checks
1. **Eye tracking validity:** Check `IsTracked` before using gaze data
2. **Event pairing:** Type 4/6 should match 1:1, Type 11/12 follow Type 4
3. **Multiplier consistency:** Should reset to 1 on Type 18, increment on Type 11

### Performance Considerations
- Type 9 events: ~72K per session → Subsample for visualization
- Type 5 events: ~101K per session → Use only for detailed analysis
- Cache calculations using `@st.cache_data` in Streamlit

---

## 📚 Related Documents
- `TASK_CONFIGURATION_GUIDE.md` - Detailed scenario breakdown
- `GAME_FLOW.md` - Original game mechanics doc
- `docs/event_breakdown.md` - Event type frequency analysis
- `CV_DATA_SCIENCE_SKILLS.md` - Skills demonstrated in this project

---

**Document Status:** Complete reference for context window recovery
**Next Steps:** Implement dashboard pages using this data
