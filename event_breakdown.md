# Event Type Breakdown - FAR6 Session I1

## Your Top 5 Event Types Decoded:

### 1. **Type_5: OBJECT_MOVE** - 101,400 events (56.7%)
- **What it is**: Continuous tracking of object position while being manipulated
- **Frequency**: ~65 events/second during active manipulation
- **Contains**: Object position (x,y,z), rotation, movement delta
- **Insight**: This is the "streaming" data while users drag/move virtual objects

### 2. **Type_9: DEVICE_STATS** - 75,191 events (42.0%)
- **What it is**: Device telemetry snapshots (head, controller, eye tracking)
- **Frequency**: ~49 events/second (continuous background tracking)
- **Contains**:
  - Head position & rotation
  - Controller position, velocity, button states
  - Eye tracking data (gaze, pupil, fixations)
  - Trigger pressure values
- **Insight**: Your primary source for movement analysis and physiological metrics

### 3. **Type_4: OBJECT_MOVE_START** - 1,122 events (0.6%)
- **What it is**: User initiates object manipulation (grabs/selects object)
- **Frequency**: ~43 times per minute
- **Contains**: Initial object position, object name, timestamp
- **Insight**: Marks beginning of each interaction attempt

### 4. **Type_6: OBJECT_MOVE_END** - 1,122 events (0.6%)
- **What it is**: User releases/completes object manipulation
- **Frequency**: Matches OBJECT_MOVE_START (1:1 pairing)
- **Contains**: Final position, total distance moved, duration
- **Insight**: Marks end of interaction, can calculate movement efficiency

### 5. **Type_10: TASK_UPDATE** - 26 events (0.01%)
- **What it is**: New task/instruction presented to user
- **Frequency**: ~1 per minute
- **Contains**: Task parameters, scenario, target configuration
- **Insight**: Critical for segmenting session into discrete trials

## Key Behavioral Insights:

### Object Manipulation Pattern
```
OBJECT_MOVE_START → [~90 OBJECT_MOVE events] → OBJECT_MOVE_END
        ↓                      ↓                        ↓
    (grab object)     (tracking @ 65Hz)          (release object)
```

Each manipulation sequence:
- **Duration**: ~1.3 seconds average
- **Data points**: ~90 position updates per manipulation
- **Frequency**: 43 manipulations per minute

### Task Structure
```
TASK_UPDATE → [Multiple manipulation sequences] → CORRECT/INCORRECT_PLACEMENT
     ↓                                                      ↓
(new instruction)                                  (success or error)
```

- **26 tasks** in 25 minutes = 1 task per minute
- **43 manipulations** per task on average
- Some manipulations are exploratory (not all lead to placements)

### Background Monitoring
- **DEVICE_STATS** runs continuously at ~49 Hz
- Captures everything even between active tasks
- Allows detection of:
  - Idle periods
  - Visual scanning (head movement without object manipulation)
  - Cognitive load (via pupil dilation)
  - Fatigue patterns (degrading movement precision)

## The Complete Event Hierarchy:

### High-Frequency Events (>1000)
- `OBJECT_MOVE` (101,400) - Continuous during manipulation
- `DEVICE_STATS` (75,191) - Continuous telemetry

### Medium-Frequency Events (100-1000)
- `OBJECT_MOVE_START` (1,122) - Interaction initiation
- `OBJECT_MOVE_END` (1,122) - Interaction completion

### Low-Frequency Events (<100)
- `TASK_UPDATE` (26) - New task instructions
- `CORRECT_PLACEMENT` (26) - Successful completions
- `INCORRECT_PLACEMENT` (15) - Errors
- `SCORE_CHANGE` (likely ~41) - After each placement
- `BUTTON_PRESS` (varies) - Controller inputs

### Session Events (1-2)
- `SESSION_START` (1) - Beginning of session
- `SESSION_END` (1) - End of session

## Why This Matters:

1. **Rich Interaction Data**: 1,122 complete manipulation sequences provide massive dataset for movement analysis

2. **High Temporal Resolution**: 65 Hz during manipulation captures micro-movements, tremor, hesitation

3. **Multi-Modal**: Simultaneous tracking of head, hand, eyes allows correlation analysis

4. **Clear Task Segmentation**: TASK_UPDATE events provide natural trial boundaries

5. **Performance Metrics**: 63% success rate with clear correct/incorrect markers

This is exactly the kind of rich behavioral data needed for:
- Motor learning analysis
- Error prediction models
- Fatigue detection
- Strategy classification
- Intervention efficacy measurement