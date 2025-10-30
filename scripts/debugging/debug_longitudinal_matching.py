"""
Debug script to test the longitudinal analysis matching logic
Tests on a single session to quickly iterate on the fix
"""

import sys
from pathlib import Path
import numpy as np
from core.unified_loader import UnifiedDataLoader


def calculate_path_length(position_events):
    """Calculate total distance traveled from position events"""
    if len(position_events) < 2:
        return 0.0

    total_distance = 0.0
    for i in range(1, len(position_events)):
        prev_pos = position_events[i-1]
        curr_pos = position_events[i]

        if prev_pos and curr_pos:
            dx = curr_pos.get('x', 0) - prev_pos.get('x', 0)
            dy = curr_pos.get('y', 0) - prev_pos.get('y', 0)
            dz = curr_pos.get('z', 0) - prev_pos.get('z', 0)

            distance = np.sqrt(dx**2 + dy**2 + dz**2)
            total_distance += distance

    return total_distance


def debug_session(participant: str, session: str):
    """Debug a single session to see what's happening"""

    print("="*80)
    print(f"DEBUGGING: {participant} - {session}")
    print("="*80)

    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        print("❌ No events loaded!")
        return

    print(f"✓ Loaded {len(events)} events")

    # Step 1: Check Type 10 events
    type_10_events = [e for e in events if e.get('Type') == 10]
    print(f"\n1. Found {len(type_10_events)} Type 10 (TaskUpdate) events")

    if type_10_events:
        first_type10 = type_10_events[0]
        tasks = first_type10.get('Data', {}).get('Tasks', [])
        print(f"   First Type 10 has {len(tasks)} tasks")
        if tasks:
            shapes = [t.get('BirdBathShape') for t in tasks]
            print(f"   BirdBathShape values: {shapes}")
            print(f"   Direct (1) count: {shapes.count(1)}, Inverted (0) count: {shapes.count(0)}")

    # Step 2: Check placement events
    placements = [e for e in events if e.get('Type') in [11, 12]]
    print(f"\n2. Found {len(placements)} placement events (Type 11/12)")

    if placements:
        # Check first few placements
        print("\n   First 5 placements:")
        for i, p in enumerate(placements[:5]):
            data = p.get('Data', {})
            task_id = data.get('TaskID')
            print(f"   Placement {i+1}: TaskID={task_id}, Keys={list(data.keys())}")

        # Count how many have TaskID
        with_task_id = sum(1 for p in placements if p.get('Data', {}).get('TaskID') is not None)
        print(f"\n   Placements with TaskID: {with_task_id}/{len(placements)}")

        if with_task_id == 0:
            print("   ❌ NO PLACEMENTS HAVE TaskID - This is the problem!")
            print("   Need to use fallback matching logic")
        else:
            print("   ✓ TaskID is available")

    # Step 3: Build sequences list (not dict - time not unique!)
    print("\n3. Building sequences list...")
    sequences = []

    for event in type_10_events:
        start_time = event.get('RelativeTime', 0)
        data = event.get('Data', {})

        if 'Tasks' in data:
            tasks = data['Tasks']
            task_dict = {}

            for task_idx, task in enumerate(tasks):
                if isinstance(task, dict):
                    bath_shape = task.get('BirdBathShape')
                    task_dict[task_idx + 1] = {
                        'control_type': 'inverted' if bath_shape == 0 else 'direct',
                        'start_time': start_time
                    }

            sequences.append((start_time, task_dict))

    print(f"   Sequences list has {len(sequences)} sequences")

    # Step 4: Try to match placements
    print("\n4. Attempting to match placements to tasks...")

    direct_count = 0
    inverted_count = 0
    unmatched_count = 0

    for i, placement in enumerate(placements[:10]):  # Just first 10 for debugging
        placement_time = placement.get('RelativeTime', 0)
        placement_data = placement.get('Data', {})

        # Get TaskID from placement event
        task_id = placement_data.get('TaskID')

        # Find closest preceding sequence
        closest_seq = None
        min_time_diff = float('inf')

        for seq_start_time, seq_tasks in sequences:
            if seq_start_time <= placement_time:
                time_diff = placement_time - seq_start_time
                if time_diff < min_time_diff:
                    min_time_diff = time_diff
                    closest_seq = (seq_start_time, seq_tasks)

        if closest_seq is None:
            print(f"   Placement {i+1}: No preceding sequence found")
            unmatched_count += 1
            continue

        if task_id is None:
            print(f"   Placement {i+1}: No TaskID in data")
            unmatched_count += 1
            continue

        # Look up task
        _, seq_tasks = closest_seq
        if task_id not in seq_tasks:
            print(f"   Placement {i+1}: TaskID {task_id} not in sequence tasks {list(seq_tasks.keys())}")
            unmatched_count += 1
            continue

        task = seq_tasks[task_id]
        control_type = task['control_type']

        if control_type == 'direct':
            direct_count += 1
        else:
            inverted_count += 1

        if i < 3:  # Show first 3
            print(f"   Placement {i+1}: TaskID={task_id} → {control_type}")

    print(f"\n   Results (first 10 placements):")
    print(f"   Direct: {direct_count}")
    print(f"   Inverted: {inverted_count}")
    print(f"   Unmatched: {unmatched_count}")

    # Step 5: Show expected vs actual
    print("\n5. Summary:")
    if type_10_events:
        tasks = type_10_events[0].get('Data', {}).get('Tasks', [])
        shapes = [t.get('BirdBathShape') for t in tasks]
        expected_direct = shapes.count(1)
        expected_inverted = shapes.count(0)
        print(f"   Expected per sequence: {expected_direct} direct, {expected_inverted} inverted")

    print(f"   Actual matches: {direct_count} direct, {inverted_count} inverted")

    if direct_count == 0 or inverted_count == 0:
        print(f"   ❌ PROBLEM: Missing one control type!")
    else:
        print(f"   ✓ Both control types present")

    print("\n" + "="*80)


if __name__ == '__main__':
    # Test on problematic participants
    print("Testing participants that showed zeros...\n")

    # FAR1 - showed zeros for inverted in I3
    debug_session('FAR1', 'I3')

    print("\n\n")

    # Test on working participant for comparison
    print("Testing participant that worked (FAR7)...\n")
    debug_session('FAR7', 'I2')
