# Task Configuration & Scenario Guide

**Source:** Unity EventLogger.cs `LogTaskUpdate()` method
**Event Type:** Type 10 (TASK_UPDATE)

---

## Overview

Each Type 10 (TASK_UPDATE) event contains a `Tasks` array with configuration for all 6 stations in the current sequence. Each task has specific properties that determine difficulty and control scheme.

---

## Task Properties

### BirdBathShape (Control Type)
Determines the control scheme for object manipulation:

| Value | Shape  | Control Type | Description |
|-------|--------|--------------|-------------|
| **0** | Square | **Inverted** | Reverse/mirrored controls - harder |
| **1** | Circle | **Direct**   | Normal controls - easier |

### BirdBathColor
Determines task complexity:

| Value | Color   | Meaning |
|-------|---------|---------|
| **0** | Red     | Colored bath (2-3 birds) |
| **1** | Blue    | Colored bath (2-3 birds) |
| **2** | Yellow  | Colored bath (2-3 birds) |
| **3** | Neutral | Single bird task |

### NumberOfBirds
Calculated based on shape and color:

```csharp
if (color == Neutral) {
    return 1;  // Single bird, match to colored nest
} else {
    return shape == Circle ? 2 : 3;  // Multiple birds, identify correct one
}
```

| Birds | Complexity | Task Description |
|-------|------------|------------------|
| **1** | Easy       | One bird → match to one of 4 colored nests |
| **2** | Medium     | Two birds → identify which matches bath color |
| **3** | Hard       | Three birds → identify which matches bath color |

---

## Scenario Encoding

The `Scenario` field (1-6) encodes the combination of shape and color:

```csharp
if (color == Neutral) {
    return shape == Circle ? 1 : 2;
} else {
    if (shape == Circle) {
        return color == Neutral ? 3 : 5;
    } else {
        return color == Neutral ? 4 : 6;
    }
}
```

**Decoded Scenarios:**

| Scenario | Shape  | Color   | Birds | Control Type | Difficulty |
|----------|--------|---------|-------|--------------|------------|
| **1**    | Circle | Neutral | 1     | Direct       | Easy       |
| **2**    | Square | Neutral | 1     | Inverted     | Medium     |
| **3**    | Circle | Neutral | 1     | Direct       | Easy       |
| **4**    | Square | Neutral | 1     | Inverted     | Medium     |
| **5**    | Circle | Colored | 2     | Direct       | Hard       |
| **6**    | Square | Colored | 3     | Inverted     | Very Hard  |

---

## Example Type 10 Event Data

```json
{
  "Type": 10,
  "Data": {
    "CurrentStep": 1,
    "CurrentScore": 0,
    "CurrentMultiplier": 1.0,
    "Tasks": [
      {
        "Scenario": 6,
        "CorrectNestIndex": 1,
        "BirdBathColor": 0,
        "CorrectNestColor": 1,
        "CorrectBirdColor": 0,
        "BirdBathShape": 0,
        "NumberOfBirds": 3,
        "TaskControllerName": "TaskSession 1"
      },
      {
        "Scenario": 1,
        "CorrectNestIndex": 0,
        "BirdBathColor": 3,
        "CorrectNestColor": 3,
        "CorrectBirdColor": 1,
        "BirdBathShape": 1,
        "NumberOfBirds": 1,
        "TaskControllerName": "TaskSession 2"
      }
      // ... 4 more tasks
    ]
  }
}
```

**Interpretation:**
- **Task 1:** Scenario 6 = Square bath (inverted), 3 birds, colored bath → Very Hard
- **Task 2:** Scenario 1 = Circle bath (direct), 1 bird, neutral → Easy

---

## Key Metrics to Calculate

### 1. Performance by Bird Count
- **1-bird tasks:** Simple color matching
- **2-bird tasks:** Identification + matching
- **3-bird tasks:** Identification + matching + inverted controls

**Metrics:**
- Average completion time per bird count
- Success rate per bird count
- Score per bird count

### 2. Control Type Adaptation
Compare performance on:
- **Direct (Circle, Shape=1):** Natural controls
- **Inverted (Square, Shape=0):** Mirror controls

**Metrics:**
- Time difference: Inverted vs Direct
- Error rate: Inverted vs Direct
- Adaptation curve: Session 1 → Session N

### 3. Scenario Difficulty Analysis
Scenarios ranked by difficulty:
1. Scenario 1 (Circle + Neutral + 1 bird) - **Easiest**
2. Scenario 2 (Square + Neutral + 1 bird)
3. Scenario 5 (Circle + Colored + 2 birds)
4. Scenario 6 (Square + Colored + 3 birds) - **Hardest**

**Metrics:**
- Completion time per scenario
- Success rate per scenario
- Learning effect (early vs late sessions)

### 4. Complexity Score
Calculate task difficulty as:
```
Complexity = NumberOfBirds + (1 if Inverted else 0)
Range: 1-4
```

- **1 point:** 1 bird + direct
- **2 points:** 1 bird + inverted OR 2 birds + direct
- **3 points:** 2 birds + inverted OR 3 birds + direct
- **4 points:** 3 birds + inverted (hardest)

---

## Analysis Recommendations

### Station-Level Performance
Track time from sequence presentation to task completion for each TaskSession:

```python
# Time from Type 10 (TASK_UPDATE) to Type 11 (CORRECT_PLACEMENT)
station_time = correct_placement_time - task_update_time

# Group by:
- NumberOfBirds (1, 2, 3)
- BirdBathShape (0=Inverted, 1=Direct)
- Scenario (1-6)
```

### Learning Curves
Plot across sessions:
- Time reduction on inverted controls
- Improvement on 3-bird tasks
- Adaptation speed (sessions to reach plateau)

### Strategic Patterns
- Do participants check sequence more often before hard tasks?
- Do they skip checking on easy tasks (Scenario 1)?
- Risk-taking behavior: Multiplier usage by scenario difficulty

---

## Data Extraction Code

```python
from core.unified_loader import UnifiedDataLoader

loader = UnifiedDataLoader()
events = loader.load_events('FAR1', 'I1')

# Get Type 10 events
task_updates = [e for e in events if e.get('Type') == 10]

for update_event in task_updates:
    tasks = update_event.get('Data', {}).get('Tasks', [])

    for task in tasks:
        bird_count = task['NumberOfBirds']
        shape = task['BirdBathShape']
        scenario = task['Scenario']

        control_type = 'Direct' if shape == 1 else 'Inverted'
        difficulty = f"{bird_count} birds, {control_type}"

        print(f"{task['TaskControllerName']}: {difficulty} (Scenario {scenario})")
```

---

**Generated:** 2025-09-30
**Source:** Unity EventLogger.cs analysis
