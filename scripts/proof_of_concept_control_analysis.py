#!/usr/bin/env python3
"""
Proof of Concept: Direct Event Query for Control Type Analysis
Shows how to correctly extract control types without using SequenceTracker
"""

from core.unified_loader import UnifiedDataLoader
import pandas as pd
from collections import defaultdict


def analyze_control_types(participant: str, session: str):
    """
    Direct analysis of control types from raw events.

    This is the CORRECT way to do it:
    1. Get Type 10 events for task configuration (has BirdBathShape)
    2. Get Type 11/12 events for placements (has success/failure)
    3. Match them by time proximity
    """

    print(f"\n{'='*70}")
    print(f"Control Type Analysis: {participant} - {session}")
    print(f"{'='*70}\n")

    # Load events
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        print("❌ No events found")
        return

    print(f"✅ Loaded {len(events)} events")

    # Step 1: Extract Type 10 events (TASK_UPDATE) - contains BirdBathShape
    type_10_events = [e for e in events if e.get('Type') == 10]
    print(f"✅ Found {len(type_10_events)} Type 10 (TASK_UPDATE) events")

    # Step 2: Build task configuration map: time -> task details
    task_map = {}  # Maps sequence_start_time -> list of 6 tasks

    for event in type_10_events:
        start_time = event.get('RelativeTime', 0)
        data = event.get('Data', {})

        if 'Tasks' in data:
            tasks = data['Tasks']
            task_map[start_time] = []

            for task in tasks:
                if isinstance(task, dict):
                    task_map[start_time].append({
                        'station_id': task.get('TaskID'),
                        'bird_count': task.get('NumberOfBirds'),
                        'bath_shape': task.get('BirdBathShape'),  # 0=Inverted, 1=Direct
                        'control_type': 'inverted' if task.get('BirdBathShape') == 0 else 'direct'
                    })

    print(f"✅ Built task map for {len(task_map)} sequences")

    # Count control types
    all_tasks = [task for seq_tasks in task_map.values() for task in seq_tasks]
    inverted_count = sum(1 for t in all_tasks if t['control_type'] == 'inverted')
    direct_count = sum(1 for t in all_tasks if t['control_type'] == 'direct')

    print(f"\n📊 Task Distribution:")
    print(f"   Total tasks: {len(all_tasks)}")
    print(f"   Inverted (Square): {inverted_count} ({inverted_count/len(all_tasks)*100:.1f}%)")
    print(f"   Direct (Circle): {direct_count} ({direct_count/len(all_tasks)*100:.1f}%)")

    # Step 3: Extract placements (Type 11/12)
    placements = [e for e in events if e.get('Type') in [11, 12]]
    correct_placements = [e for e in events if e.get('Type') == 11]
    incorrect_placements = [e for e in events if e.get('Type') == 12]

    print(f"\n📊 Placements:")
    print(f"   Total: {len(placements)}")
    print(f"   Correct (Type 11): {len(correct_placements)}")
    print(f"   Incorrect (Type 12): {len(incorrect_placements)}")
    print(f"   Overall accuracy: {len(correct_placements)/len(placements)*100:.1f}%")

    # Step 4: Match placements to control types
    # For each placement, find the closest preceding task configuration

    direct_success = 0
    direct_total = 0
    inverted_success = 0
    inverted_total = 0

    unmatched = 0

    for placement in placements:
        placement_time = placement.get('RelativeTime', 0)
        is_success = placement.get('Type') == 11

        # Find the closest preceding sequence start
        closest_seq_time = None
        min_time_diff = float('inf')

        for seq_time in task_map.keys():
            if seq_time <= placement_time:
                time_diff = placement_time - seq_time
                if time_diff < min_time_diff:
                    min_time_diff = time_diff
                    closest_seq_time = seq_time

        if closest_seq_time is None:
            unmatched += 1
            continue

        # Get the tasks for this sequence
        seq_tasks = task_map[closest_seq_time]

        # We need to figure out which task this placement corresponds to
        # Simple heuristic: Use placement index within sequence
        # Count how many placements occurred after this sequence start
        placements_in_seq = [p for p in placements
                            if closest_seq_time <= p.get('RelativeTime', 0) < placement_time]
        task_index = len(placements_in_seq) % 6  # Which task in the sequence (0-5)

        if task_index < len(seq_tasks):
            task = seq_tasks[task_index]
            control_type = task['control_type']

            if control_type == 'direct':
                direct_total += 1
                if is_success:
                    direct_success += 1
            else:
                inverted_total += 1
                if is_success:
                    inverted_success += 1

    print(f"\n📊 Performance by Control Type:")
    print(f"\n   DIRECT (Circle):")
    print(f"      Total attempts: {direct_total}")
    print(f"      Successful: {direct_success}")
    print(f"      Success rate: {direct_success/direct_total*100:.1f}%" if direct_total > 0 else "      Success rate: N/A")

    print(f"\n   INVERTED (Square):")
    print(f"      Total attempts: {inverted_total}")
    print(f"      Successful: {inverted_success}")
    print(f"      Success rate: {inverted_success/inverted_total*100:.1f}%" if inverted_total > 0 else "      Success rate: N/A")

    # Calculate adaptation rate
    if direct_total > 0 and inverted_total > 0:
        direct_rate = direct_success / direct_total
        inverted_rate = inverted_success / inverted_total

        if direct_rate > 0:
            adaptation_rate = inverted_rate / direct_rate
        else:
            adaptation_rate = 0

        print(f"\n🎯 ADAPTATION RATE: {adaptation_rate:.2f}")
        print(f"   (Inverted success / Direct success)")
        print(f"   1.0 = Perfect adaptation")
        print(f"   <1.0 = Inverted is harder")
        print(f"   >1.0 = Inverted is easier")

    if unmatched > 0:
        print(f"\n⚠️  Unmatched placements: {unmatched}")

    return {
        'direct_total': direct_total,
        'direct_success': direct_success,
        'direct_rate': direct_success/direct_total if direct_total > 0 else 0,
        'inverted_total': inverted_total,
        'inverted_success': inverted_success,
        'inverted_rate': inverted_success/inverted_total if inverted_total > 0 else 0,
        'adaptation_rate': (inverted_success/inverted_total) / (direct_success/direct_total)
                          if direct_total > 0 and inverted_total > 0 and direct_success > 0
                          else 0
    }


if __name__ == "__main__":
    # Test with multiple participants/sessions
    test_cases = [
        ('FAR7', 'I2'),
        ('FAR6', 'I1'),
        ('FAR6', 'I10'),  # Later session - should show improvement?
    ]

    results = {}
    for participant, session in test_cases:
        try:
            result = analyze_control_types(participant, session)
            results[f"{participant}_{session}"] = result
        except Exception as e:
            print(f"\n❌ Error with {participant}/{session}: {e}")

    # Summary comparison
    print(f"\n{'='*70}")
    print("SUMMARY COMPARISON")
    print(f"{'='*70}\n")

    for key, result in results.items():
        if result:
            print(f"{key}:")
            print(f"  Direct: {result['direct_rate']:.1%} ({result['direct_success']}/{result['direct_total']})")
            print(f"  Inverted: {result['inverted_rate']:.1%} ({result['inverted_success']}/{result['inverted_total']})")
            print(f"  Adaptation: {result['adaptation_rate']:.2f}")
            print()
