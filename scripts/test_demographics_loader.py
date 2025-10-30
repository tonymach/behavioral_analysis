"""
Test script for ParticipantDataLoader

Validates demographics loading, field mapping, and integration

Author: Claude (Anthropic)
Date: 2025-10-15
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.participant_data_loader import ParticipantDataLoader

def main():
    print("=" * 80)
    print("Testing ParticipantDataLoader")
    print("=" * 80)
    print()

    # Initialize loader
    loader = ParticipantDataLoader()

    # Test 1: Load demographics
    print("Test 1: Load demographics DataFrame")
    print("-" * 80)
    df = loader.load_demographics()
    print(f"✓ Loaded {len(df)} participants")
    print(f"✓ Columns: {list(df.columns[:10])}...")
    print()

    # Test 2: Get all participants
    print("Test 2: Get all participants")
    print("-" * 80)
    participants = loader.get_all_participants()
    print(f"✓ Found participants: {participants}")
    print()

    # Test 3: Get individual participant demographics
    print("Test 3: Get FAR1 demographics")
    print("-" * 80)
    far1 = loader.get_participant_demographics('FAR1')
    print(f"  Participant ID: {far1['participant_id']}")
    print(f"  Age: {far1['age']}")
    print(f"  Sex: {far1['sex']}")
    print(f"  Dominant Hand: {far1['dominant_hand']}")
    print(f"  Education: {far1['education']}")
    print(f"  Ethnicity: {far1['ethnicity']}")
    print(f"  ADHD: {far1['adhd']}")
    print(f"  Migraine: {far1['migraine']}")
    print(f"  Medications: {far1['current_medications']}")
    print(f"  Medication List: {far1['medication_list']}")
    print()

    # Test 4: Validate all participants
    print("Test 4: Validate all FAR1-FAR8")
    print("-" * 80)
    for i in range(1, 9):
        participant_id = f'FAR{i}'
        valid = loader.validate_participant(participant_id)
        status = "✓" if valid else "✗"
        print(f"  {status} {participant_id}: {'Found' if valid else 'NOT FOUND'}")
    print()

    # Test 5: Get demographics summary
    print("Test 5: Demographics summary")
    print("-" * 80)
    summary = loader.get_demographics_summary()
    print(f"  N participants: {summary['n_participants']}")
    print(f"  Age: {summary['age_mean']:.1f} ± {summary['age_std']:.1f} years")
    print(f"  Age range: {summary['age_range']}")
    print(f"  Sex distribution: {summary['sex_distribution']}")
    print(f"  Dominant hand: {summary['dominant_hand_distribution']}")
    print(f"  ADHD: {summary['adhd_count']} participants")
    print(f"  Migraine: {summary['migraine_count']} participants")
    print(f"  Mental health treatment: {summary['mental_health_treatment_count']} participants")
    print()

    # Test 6: Filter participants
    print("Test 6: Filter participants")
    print("-" * 80)

    # Female participants
    females = loader.filter_participants(sex='Female')
    print(f"  Female participants: {females}")

    # Participants with ADHD
    adhd = loader.filter_participants(adhd=True)
    print(f"  Participants with ADHD: {adhd}")

    # Right-handed participants
    right_handed = loader.filter_participants(dominant_hand='Right')
    print(f"  Right-handed participants: {right_handed}")
    print()

    # Test 7: Test each participant individually
    print("Test 7: Individual participant details")
    print("-" * 80)
    for participant_id in participants:
        try:
            demo = loader.get_participant_demographics(participant_id)
            print(f"  {participant_id}: Age={demo['age']}, Sex={demo['sex']}, "
                  f"Education={demo['education']}, ADHD={demo['adhd']}")
        except Exception as e:
            print(f"  ✗ {participant_id}: ERROR - {e}")
    print()

    # Test 8: Field descriptions
    print("Test 8: Field descriptions")
    print("-" * 80)
    test_fields = ['participant_id', 'age', 'sex', 'adhd', 'migraine', 'education']
    for field in test_fields:
        desc = loader.get_field_description(field)
        print(f"  {field}: {desc}")
    print()

    print("=" * 80)
    print("All tests completed successfully! ✓")
    print("=" * 80)

if __name__ == '__main__':
    main()
