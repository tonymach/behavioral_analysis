# AR Memory & Motor Control Game - Technical Flow Documentation

## Game Overview
A 20-minute augmented reality cognitive assessment that tests working memory, motor control adaptation, and executive function through a digit-sequence memory task with spatial navigation and object manipulation.

## Core Game Loop

### Phase 1: Sequence Presentation
1. **Initiation**
   - User sees large red button in AR space
   - User clicks button (`BUTTON_PRESS` event with button_type="start" or "red_button")
   - System generates 6-digit sequence (pseudo-randomized for even distribution)

2. **Memory Phase**
   - 6 digits appear floating in space (`TASK_UPDATE` event)
   - Digits remain visible for 8 seconds
   - Each digit (1-6) corresponds to a specific station
   - Digits disappear after timeout

### Phase 2: Task Execution

For each digit in the sequence:

1. **Station Navigation**
   - User navigates to station indicated by current digit position
   - System tracks approach path and efficiency

2. **Bird Spawning**
   - Station's bird bath spawns 1, 2, or 3 birds
   - Bath shape determines control scheme:
     - Circle bath → Direct controls
     - Square bath → Inverted controls

3. **Color Matching Task**

   **Single Bird Scenario:**
   - One bird with specific color
   - Four target nests with different colors
   - User must move bird to matching colored nest

   **Multiple Bird Scenario:**
   - 2-3 birds spawn with different colors
   - Bath takes on the color of ONE bird
   - Only ONE target nest matches bath color
   - User must identify and place correct bird

4. **Object Manipulation**
   - `OBJECT_MOVE_START`: User grabs bird
   - `OBJECT_MOVE`: Continuous tracking during movement
   - `OBJECT_MOVE_END`: User releases bird at target
   - `CORRECT_PLACEMENT` or `INCORRECT_PLACEMENT` based on color match

### Phase 3: Scoring & Feedback

**Scoring System:**
- Multiplier starts at 1
- Each successful placement without checking sequence:
  - 1st station: 1 point
  - 2nd station: 2 points
  - 3rd station: 3 points
  - 4th station: 4 points
  - 5th station: 5 points
  - 6th station: 6 points
  - **Maximum: 21 points per complete sequence**

**Multiplier Reset Conditions:**
- User presses menu button to check sequence (`BUTTON_PRESS` with `MenuButton`)
- New sequence begins
- Error made (configurable)

## Event Flow Mapping

### Critical Event Sequences

```
GAME_START
│
└─> [Loop until 20 minutes]
    │
    ├─> BUTTON_PRESS (red_button)
    ├─> TASK_UPDATE (6-digit sequence)
    ├─> [8 second display]
    │
    └─> [For each digit 1-6]
        ├─> Station approach
        ├─> Bird spawn event
        ├─> OBJECT_MOVE_START
        ├─> OBJECT_MOVE (continuous)
        ├─> OBJECT_MOVE_END
        ├─> CORRECT_PLACEMENT / INCORRECT_PLACEMENT
        ├─> SCORE_CHANGE
        └─> MULTIPLIER_CHANGE (if applicable)
```

## Data Structure Requirements

### Task Update Event Data
```json
{
  "Type": 10,
  "Timestamp": "...",
  "Data": {
    "sequence": [3, 1, 4, 5, 2, 6],
    "sequence_id": "unique_id",
    "display_duration": 8000
  }
}
```

### Station Event Data
```json
{
  "Type": 4,  // OBJECT_MOVE_START
  "Data": {
    "ObjectName": "bird_1",
    "ObjectColor": "red",
    "StationID": 3,
    "BathShape": "circle",  // or "square"
    "ControlType": "direct",  // or "inverted"
    "NumBirds": 1,
    "BathColor": null  // or color if multiple birds
  }
}
```

### Placement Event Data
```json
{
  "Type": 11,  // CORRECT_PLACEMENT
  "Data": {
    "ObjectName": "bird_1",
    "TargetNest": "red_nest",
    "StationID": 3,
    "SequencePosition": 1,  // 1-6
    "TimeToComplete": 4.52,
    "CheckedSequence": false
  }
}
```

### Score Event Data
```json
{
  "Type": 13,  // SCORE_CHANGE
  "Data": {
    "PreviousScore": 10,
    "NewScore": 12,
    "PointsAdded": 2,
    "Multiplier": 2,
    "SequencePosition": 2
  }
}
```

## Key Metrics to Track

### Working Memory
- Sequence recall accuracy without checking
- Position-dependent performance (early vs late in sequence)
- Check frequency (menu button presses between stations)

### Motor Control
- Adaptation speed to inverted controls
- Movement efficiency under different control schemes
- Error recovery time after incorrect placement

### Executive Function
- Task switching efficiency (between stations)
- Planning behavior (systematic vs random station approach)
- Risk/reward decision making (checking vs attempting from memory)

### Temporal Dynamics
- Reaction time: TASK_UPDATE → first OBJECT_MOVE_START
- Station completion time per position in sequence
- Inter-trial intervals (time between sequences)
- Performance degradation over 20-minute session

## Behavioral Phenotypes

### High Performer
- Completes full sequences without checking (21 points)
- Fast reaction times
- Efficient movement paths
- Quick adaptation to inverted controls

### Cautious/Checker
- Frequent menu checks (low multiplier)
- High accuracy but lower scores
- Longer completion times
- Systematic station approach

### Impulsive/Rusher
- Attempts without checking but high error rate
- Fast movement but poor accuracy
- Struggles with inverted controls
- Variable performance

### Adaptive Learner
- Improves checking strategy over time
- Learns optimal risk/reward balance
- Shows control adaptation improvement
- Performance increases across session