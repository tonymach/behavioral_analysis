# Demographics Loader Usage Guide

## Overview

The `ParticipantDataLoader` provides centralized access to participant demographics and clinical metadata stored in `/Users/anthonymachula/Documents/Flight/FAR_demographics.csv`.

## Quick Start

```python
from core.participant_data_loader import ParticipantDataLoader

# Initialize loader
loader = ParticipantDataLoader()

# Get demographics for one participant
demo = loader.get_participant_demographics('FAR1')
print(f"Age: {demo['age']}, Sex: {demo['sex']}")
# Output: Age: 58, Sex: Male

# Get all participants
participants = loader.get_all_participants()
# Output: ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR5', 'FAR6', 'FAR7', 'FAR8']
```

## Available Fields

All fields are standardized to snake_case:

### Basic Demographics
- `participant_id`: Participant ID (FAR1-FAR8)
- `age`: Age in years
- `sex`: Biological sex (Male/Female)
- `gender_identity`: Gender identity
- `dominant_hand`: Dominant hand (Right/Left)
- `dob`: Date of birth
- `assessment_date`: Assessment date

### Background
- `education`: Education level
- `ethnicity`: Self-reported ethnicity
- `work_status`: Employment status
- `occupation`: Current/former occupation
- `sports_activities`: Sports and physical activities

### Medical History (Boolean)
- `adhd`: ADHD diagnosis
- `learning_disorder`: Learning disorder diagnosis
- `migraine`: History of migraines/headaches
- `family_migraine`: Family history of migraines
- `mental_health_treatment`: History of mental health treatment
- `current_injury`: Currently injured
- `current_medications`: Currently taking medications

### Medications
- `medication_list`: List of current medications

### Substance Use
- `alcohol_use`: Frequency of alcohol use
- `drinks_per_day`: Typical drinks per day
- `heavy_drinking`: Frequency of 6+ drinks occasions
- `marijuana_use`: Frequency of marijuana use

### Female-Specific
- `menstrual_status`: Menstrual status
- `birth_control`: Using birth control
- `regular_period`: Has regular periods
- `cycle_length`: Menstrual cycle length
- `last_period`: Date of last period
- `period_duration`: Duration of periods

## Common Use Cases

### 1. Get Summary Statistics

```python
loader = ParticipantDataLoader()
summary = loader.get_demographics_summary()

print(f"N = {summary['n_participants']}")
print(f"Age: {summary['age_mean']:.1f} ± {summary['age_std']:.1f} years")
print(f"Sex: {summary['sex_distribution']}")
# Output:
# N = 8
# Age: 48.0 ± 15.6 years
# Sex: {'Female': 6, 'Male': 2}
```

### 2. Filter Participants by Criteria

```python
# Female participants only
females = loader.filter_participants(sex='Female')
# ['FAR2', 'FAR4', 'FAR5', 'FAR6', 'FAR7', 'FAR8']

# Participants with ADHD
adhd = loader.filter_participants(adhd=True)
# ['FAR6', 'FAR7', 'FAR8']

# Multiple criteria
female_adhd = loader.filter_participants(sex='Female', adhd=True)
# ['FAR6', 'FAR7', 'FAR8']
```

### 3. Merge with Analysis Data

```python
import pandas as pd

# Your analysis results
results_df = pd.DataFrame({
    'participant': ['FAR1', 'FAR2', 'FAR3'],
    'score': [10, 15, 12]
})

# Merge with demographics
merged = loader.merge_with_dataframe(results_df, participant_col='participant')

# Now you have both analysis results and demographics
print(merged[['participant', 'score', 'age', 'sex', 'adhd']])
```

### 4. Stratified Analysis Example

```python
# Analyze by sex
loader = ParticipantDataLoader()

for sex in ['Male', 'Female']:
    participants = loader.filter_participants(sex=sex)

    print(f"\n{sex} participants (n={len(participants)}):")

    for pid in participants:
        demo = loader.get_participant_demographics(pid)
        print(f"  {pid}: Age={demo['age']}, ADHD={demo['adhd']}")
```

### 5. Integration with Brain-Behavior Analysis

```python
from core.participant_data_loader import ParticipantDataLoader
from scipy import stats

# Load demographics
demo_loader = ParticipantDataLoader()

# Your brain-behavior correlation data
brain_changes = {'FAR1': 0.5, 'FAR2': -0.3, 'FAR3': 0.8}
behavioral_changes = {'FAR1': -10, 'FAR2': -5, 'FAR3': -15}

# Add age as covariate
ages = []
brain_vals = []
behavior_vals = []

for pid in brain_changes.keys():
    demo = demo_loader.get_participant_demographics(pid)
    ages.append(demo['age'])
    brain_vals.append(brain_changes[pid])
    behavior_vals.append(behavioral_changes[pid])

# Partial correlation controlling for age
from scipy.stats import pearsonr
r, p = pearsonr(brain_vals, behavior_vals)
print(f"Brain-behavior correlation: r={r:.3f}, p={p:.3f}")

# Could do partial correlation here controlling for age
```

## Field Descriptions

Get human-readable descriptions:

```python
desc = loader.get_field_description('adhd')
# Output: "ADHD diagnosis (True/False)"

desc = loader.get_field_description('age')
# Output: "Age in years"
```

## Validation

Check if a participant exists:

```python
if loader.validate_participant('FAR1'):
    demo = loader.get_participant_demographics('FAR1')
else:
    print("Participant not found")
```

## Data Quality Notes

- **Missing values**: Represented as `None` (not 'N/A' or 'Not specified')
- **Boolean fields**: Converted to True/False/None
- **Age range**: 23-64 years
- **Sex distribution**: 6 Female, 2 Male
- **Dominant hand**: 7 Right, 1 Left (FAR6)

## Integration Points

The demographics loader integrates with:

1. **unified_loader.py**: VR event data
2. **baseline_normalizer.py**: fNIRS analysis
3. **analysis_runner.py**: Unified analysis pipeline

Example combined usage:

```python
from core.participant_data_loader import ParticipantDataLoader
from core.unified_loader import UnifiedDataLoader

demo_loader = ParticipantDataLoader()
vr_loader = UnifiedDataLoader()

# Get combined info
participant_id = 'FAR1'
demographics = demo_loader.get_participant_demographics(participant_id)
vr_info = vr_loader.get_participant_info(participant_id)

combined = {
    **demographics,
    'sessions': vr_info['sessions'],
    'data_format': vr_info['format']
}
```

## File Location

Demographics source file:
```
/Users/anthonymachula/Documents/Flight/FAR_demographics.csv
```

Module location:
```
behavioral_analysis/core/participant_data_loader.py
```

## Testing

Run the test script to verify everything works:

```bash
python scripts/test_demographics_loader.py
```

This validates:
- CSV loading and column mapping
- Individual participant lookups
- Filtering functionality
- Summary statistics
- All 8 participants (FAR1-FAR8) present
