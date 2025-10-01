# Participant Questionnaire Data Dictionary

**Source:** Pre/Post assessment data for FAR1-8 participants
**File:** `participant_questionnaire_data.csv`

---

## Overview

This dataset contains pre (PRE) and post (POST) session 12 questionnaire data measuring concussion symptoms, quality of life, and executive function for 8 participants.

**Note:** FAR5 data not available (no questionnaire data provided)

---

## Measures & Scoring

### SCAT6 Score (Sport Concussion Assessment Tool - 6th Edition)
**Range:** 0-100+ (higher = more symptoms)
**Description:** Comprehensive concussion assessment including symptoms, cognitive, and balance testing
**Interpretation:**
- < 10: Minimal symptoms
- 10-30: Mild symptoms
- 30-50: Moderate symptoms
- 50+: Severe symptoms

### DHI (Dizziness Handicap Inventory)
**Range:** 0-100 (higher = worse dizziness)
**Description:** Self-perceived handicapping effects of dizziness
**Interpretation:**
- 0-30: Mild dizziness
- 31-60: Moderate dizziness
- 61-100: Severe dizziness

### PSQI (Pittsburgh Sleep Quality Index)
**Range:** 0-21 (higher = worse sleep)
**Description:** Sleep quality over the past month
**Interpretation:**
- 0-5: Good sleep quality
- 6-10: Poor sleep quality
- 11-21: Severe sleep problems

### PSS (Perceived Stress Scale)
**Range:** 0-40 (higher = more stress)
**Description:** Perceived stress levels
**Interpretation:**
- 0-13: Low stress
- 14-26: Moderate stress
- 27-40: High stress

### STAI (State-Trait Anxiety Inventory)
**Range:** 20-80 (higher = more anxiety)
**Description:** Current anxiety levels
**Interpretation:**
- 20-37: Low anxiety
- 38-44: Moderate anxiety
- 45-80: High anxiety

### RPQ3 (Rivermead Post-Concussion Symptoms Questionnaire - 3 items)
**Range:** 0-12 (higher = more symptoms)
**Description:** Three core concussion symptoms (headache, dizziness, nausea)
**Interpretation:**
- 0-3: Minimal symptoms
- 4-6: Mild symptoms
- 7-12: Moderate-severe symptoms

### RPQ13 (Rivermead Post-Concussion Symptoms Questionnaire - 13 items)
**Range:** 0-52 (higher = more symptoms)
**Description:** Comprehensive post-concussion symptom checklist
**Interpretation:**
- 0-10: Minimal symptoms
- 11-20: Mild symptoms
- 21-35: Moderate symptoms
- 36-52: Severe symptoms

### SF-36 (36-Item Short Form Health Survey)
**Note:** Missing values in dataset (empty column)
**Range:** 0-100 per subscale (higher = better health)
**Description:** Overall health-related quality of life

#### SF-36 Subscales:

**Physical Functioning**
- Range: 0-100 (higher = better)
- Ability to perform physical activities

**Role Limitations - Physical**
- Range: 0-100 (higher = better)
- Work/activity limitations due to physical health
- Values: 0, 25, 50, 100 (categorical)

**Role Limitations - Emotional**
- Range: 0-100 (higher = better)
- Work/activity limitations due to emotional problems
- Common values: 0, 33.33, 66.67, 100

**Energy/Fatigue (Vitality)**
- Range: 0-100 (higher = more energy)
- Energy levels and fatigue

**Emotional Well-being (Mental Health)**
- Range: 0-100 (higher = better)
- Mood and emotional state

**Social Functioning**
- Range: 0-100 (higher = better)
- Social activities and relationships

**Pain (Bodily Pain)**
- Range: 0-100 (higher = less pain)
- Pain severity and interference

**General Health**
- Range: 0-100 (higher = better)
- Overall health perception

### BRIEF-A (Behavior Rating Inventory of Executive Function - Adult)
**Range:** 0-200+ (higher = more executive dysfunction)
**Description:** Self-report executive function difficulties
**Interpretation:**
- < 90: Normal range
- 90-110: Borderline
- 110-130: Mild impairment
- 130+: Significant impairment

---

## Data Notes

### Missing Data
- **FAR8 POST SCAT6:** Missing value (blank in dataset)
- **SF-36 main score:** Column present but no values provided
- **FAR5:** No questionnaire data available

### Session Information
- **PRE:** Baseline/initial assessment
- **POST:** Assessment after session 12

### Participants
- FAR1, FAR2, FAR3, FAR4: Earlier cohort
- FAR6, FAR7, FAR8: Later cohort
- FAR5: Excluded (no data)

---

## Analysis Opportunities

### Pre-Post Changes
Compare PRE → POST changes for each participant:
```python
import pandas as pd

df = pd.read_csv('participant_questionnaire_data.csv')

# Calculate change scores
for measure in ['SCAT6_score', 'DHI', 'PSQI', 'PSS', 'STAI', 'RPQ3', 'RPQ13', 'BRIEF_A']:
    pre = df[df['Session'] == 'PRE'].set_index('Participant')[measure]
    post = df[df['Session'] == 'POST'].set_index('Participant')[measure]
    change = post - pre
    print(f"{measure} change:\n{change}\n")
```

### Correlation with Game Performance
Link questionnaire data with behavioral metrics:
- Does baseline anxiety (STAI) correlate with checking frequency?
- Does executive function (BRIEF-A) predict learning rate?
- Does sleep quality (PSQI) affect reaction time?

### Symptom Improvement Analysis
Identify who improved:
- SCAT6 reduction (symptom improvement)
- DHI reduction (dizziness improvement)
- STAI reduction (anxiety improvement)
- BRIEF-A reduction (executive function improvement)

### Quality of Life Changes
SF-36 subscale improvements:
- Physical functioning gains
- Role limitations reduction
- Energy/fatigue improvement
- Pain reduction

---

## Expected Patterns

### Improvement Indicators (POST < PRE is better):
- ↓ SCAT6: Fewer concussion symptoms
- ↓ DHI: Less dizziness
- ↓ PSQI: Better sleep
- ↓ PSS: Less stress
- ↓ STAI: Lower anxiety
- ↓ RPQ3/RPQ13: Fewer post-concussion symptoms
- ↓ BRIEF-A: Better executive function

### Improvement Indicators (POST > PRE is better):
- ↑ SF-36 subscales: Better quality of life
- ↑ Physical functioning
- ↑ Energy/fatigue (higher = more energy)
- ↑ Social functioning
- ↑ Pain (higher score = less pain)

---

## Quick Analysis Examples

### Who improved most?
```python
# Calculate total symptom change (negative = improvement)
symptom_measures = ['SCAT6_score', 'DHI', 'PSQI', 'PSS', 'STAI', 'RPQ13', 'BRIEF_A']

df_wide = df.pivot(index='Participant', columns='Session', values=symptom_measures)
df_wide['Total_Change'] = df_wide['POST'].sum(axis=1) - df_wide['PRE'].sum(axis=1)
print(df_wide.sort_values('Total_Change'))
```

### Anxiety reduction
```python
anxiety_change = df.pivot(index='Participant', columns='Session', values='STAI')
anxiety_change['Change'] = anxiety_change['POST'] - anxiety_change['PRE']
print(anxiety_change.sort_values('Change'))
```

### Executive function improvement
```python
brief_change = df.pivot(index='Participant', columns='Session', values='BRIEF_A')
brief_change['Change'] = brief_change['POST'] - brief_change['PRE']
print(brief_change[brief_change['Change'] < 0])  # Negative = improvement
```

---

## Integration with Behavioral Data

### Link to Game Performance
```python
from core.unified_loader import UnifiedDataLoader
import pandas as pd

# Load questionnaire data
quest_df = pd.read_csv('participant_questionnaire_data.csv')

# Load behavioral data
loader = UnifiedDataLoader()

for participant in ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR6', 'FAR7', 'FAR8']:
    # Get baseline anxiety
    baseline_anxiety = quest_df[
        (quest_df['Participant'] == participant) &
        (quest_df['Session'] == 'PRE')
    ]['STAI'].values[0]

    # Get behavioral metrics (e.g., check frequency)
    sessions = loader.get_sessions(participant)
    # ... calculate checking behavior

    print(f"{participant}: Baseline anxiety={baseline_anxiety}, Checks=...")
```

---

**Created:** 2025-10-01
**Purpose:** Reference for questionnaire data analysis and integration with behavioral metrics
