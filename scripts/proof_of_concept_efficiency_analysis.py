#!/usr/bin/env python3
"""
Proof of Concept: Control Adaptation Analysis Based on EFFICIENCY
Measures task duration and path length instead of completion rates.

Key insight: Players MUST complete stations to advance, so completion rates
are artificially high. The real cost of inverted controls shows in:
1. Time to complete tasks
2. Path length (movement efficiency)
"""

from core.unified_loader import UnifiedDataLoader
import numpy as np
from collections import defaultdict


def calculate_path_length(movement_events):
    """Calculate total distance traveled from HMD position events"""
    if len(movement_events) < 2:
        return 0.0

    total_distance = 0.0
    for i in range(1, len(movement_events)):
        prev_pos = movement_events[i-1].get('Data', {}).get('HMDPos', {})
        curr_pos = movement_events[i].get('Data', {}).get('HMDPos', {})

        if prev_pos and curr_pos:
            dx = curr_pos.get('x', 0) - prev_pos.get('x', 0)
            dy = curr_pos.get('y', 0) - prev_pos.get('y', 0)
            dz = curr_pos.get('z', 0) - prev_pos.get('z', 0)

            distance = np.sqrt(dx**2 + dy**2 + dz**2)
            total_distance += distance

    return total_distance


def analyze_control_efficiency(participant: str, session: str):
    """
    Analyze control adaptation based on efficiency metrics:
    - Task duration (time to complete)
    - Path length (movement distance)
    """

    print(f"\n{'='*70}")
    print(f"Control Efficiency Analysis: {participant} - {session}")
    print(f"{'='*70}\n")

    # Load events
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        print("❌ No events found")
        return

    print(f"✅ Loaded {len(events)} events")

    # Step 1: Extract Type 10 events (task configuration)
    type_10_events = [e for e in events if e.get('Type') == 10]
    print(f"✅ Found {len(type_10_events)} Type 10 (TASK_UPDATE) events")

    # Step 2: Build task map
    task_map = {}

    for event in type_10_events:
        start_time = event.get('RelativeTime', 0)
        data = event.get('Data', {})

        if 'Tasks' in data:
            tasks = data['Tasks']
            task_map[start_time] = []

            for task in tasks:
                if isinstance(task, dict):
                    bath_shape = task.get('BirdBathShape')
                    task_map[start_time].append({
                        'station_id': task.get('TaskID'),
                        'bird_count': task.get('NumberOfBirds'),
                        'bath_shape': bath_shape,
                        'control_type': 'inverted' if bath_shape == 0 else 'direct',
                        'start_time': start_time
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

    # Step 3: Extract placements and movement events
    placements = sorted([e for e in events if e.get('Type') in [11, 12]],
                       key=lambda x: x.get('RelativeTime', 0))
    movement_events = [e for e in events if e.get('Type') == 9]

    print(f"\n📊 Data Available:")
    print(f"   Placements: {len(placements)}")
    print(f"   Movement events: {len(movement_events)}")

    # Step 4: Calculate efficiency metrics for each task
    direct_durations = []
    inverted_durations = []
    direct_path_lengths = []
    inverted_path_lengths = []

    unmatched = 0

    for i, placement in enumerate(placements):
        placement_time = placement.get('RelativeTime', 0)

        # Find closest preceding sequence start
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

        # Get tasks for this sequence
        seq_tasks = task_map[closest_seq_time]

        # Determine which task this placement corresponds to
        placements_in_seq = [p for p in placements
                            if closest_seq_time <= p.get('RelativeTime', 0) < placement_time]
        task_index = len(placements_in_seq) % 6

        if task_index < len(seq_tasks):
            task = seq_tasks[task_index]
            control_type = task['control_type']

            # Calculate task duration
            if i > 0:
                # Time from previous placement to this one
                prev_placement_time = placements[i-1].get('RelativeTime', 0)
                task_duration = placement_time - prev_placement_time
            else:
                # First task: from sequence start to placement
                task_duration = placement_time - closest_seq_time

            # Calculate path length for this task
            task_movement = [e for e in movement_events
                           if (prev_placement_time if i > 0 else closest_seq_time) <=
                              e.get('RelativeTime', 0) <= placement_time]

            path_length = calculate_path_length(task_movement)

            # Store by control type
            if control_type == 'direct':
                direct_durations.append(task_duration)
                direct_path_lengths.append(path_length)
            else:
                inverted_durations.append(task_duration)
                inverted_path_lengths.append(path_length)

    # Step 5: Calculate and compare metrics
    print(f"\n📊 EFFICIENCY METRICS:\n")

    # Task Duration
    print(f"   TASK DURATION (seconds):")
    if direct_durations:
        direct_mean_dur = np.mean(direct_durations)
        direct_std_dur = np.std(direct_durations)
        print(f"      Direct: {direct_mean_dur:.2f}s ± {direct_std_dur:.2f}s (n={len(direct_durations)})")

    if inverted_durations:
        inverted_mean_dur = np.mean(inverted_durations)
        inverted_std_dur = np.std(inverted_durations)
        print(f"      Inverted: {inverted_mean_dur:.2f}s ± {inverted_std_dur:.2f}s (n={len(inverted_durations)})")

    if direct_durations and inverted_durations:
        duration_ratio = inverted_mean_dur / direct_mean_dur
        print(f"      Ratio (Inverted/Direct): {duration_ratio:.2f}x")
        print(f"      → Inverted tasks take {(duration_ratio-1)*100:.1f}% {'longer' if duration_ratio > 1 else 'shorter'}")

    # Path Length
    print(f"\n   PATH LENGTH (meters):")
    if direct_path_lengths:
        direct_mean_path = np.mean(direct_path_lengths)
        direct_std_path = np.std(direct_path_lengths)
        print(f"      Direct: {direct_mean_path:.2f}m ± {direct_std_path:.2f}m (n={len(direct_path_lengths)})")

    if inverted_path_lengths:
        inverted_mean_path = np.mean(inverted_path_lengths)
        inverted_std_path = np.std(inverted_path_lengths)
        print(f"      Inverted: {inverted_mean_path:.2f}m ± {inverted_std_path:.2f}m (n={len(inverted_path_lengths)})")

    if direct_path_lengths and inverted_path_lengths:
        path_ratio = inverted_mean_path / direct_mean_path
        print(f"      Ratio (Inverted/Direct): {path_ratio:.2f}x")
        print(f"      → Inverted tasks require {(path_ratio-1)*100:.1f}% {'more' if path_ratio > 1 else 'less'} movement")

    # Efficiency Score (lower is better)
    print(f"\n🎯 ADAPTATION EFFICIENCY:")
    if direct_durations and inverted_durations and direct_path_lengths and inverted_path_lengths:
        # Combined efficiency: normalized time + normalized path
        time_efficiency = inverted_mean_dur / direct_mean_dur
        path_efficiency = inverted_mean_path / direct_mean_path
        combined_efficiency = (time_efficiency + path_efficiency) / 2

        print(f"   Time Efficiency: {time_efficiency:.2f}")
        print(f"   Path Efficiency: {path_efficiency:.2f}")
        print(f"   Combined Efficiency: {combined_efficiency:.2f}")
        print(f"\n   Interpretation:")
        if combined_efficiency < 1.1:
            print(f"   ✅ Excellent adaptation! Minimal efficiency cost.")
        elif combined_efficiency < 1.3:
            print(f"   🔄 Good adaptation. Some efficiency cost.")
        else:
            print(f"   ⚠️  Struggling with inverted controls. Significant efficiency cost.")

    if unmatched > 0:
        print(f"\n⚠️  Unmatched placements: {unmatched}")

    return {
        'direct_durations': direct_durations,
        'inverted_durations': inverted_durations,
        'direct_path_lengths': direct_path_lengths,
        'inverted_path_lengths': inverted_path_lengths,
        'direct_mean_duration': np.mean(direct_durations) if direct_durations else 0,
        'inverted_mean_duration': np.mean(inverted_durations) if inverted_durations else 0,
        'direct_mean_path': np.mean(direct_path_lengths) if direct_path_lengths else 0,
        'inverted_mean_path': np.mean(inverted_path_lengths) if inverted_path_lengths else 0,
        'time_efficiency': inverted_mean_dur / direct_mean_dur if direct_durations and inverted_durations else 0,
        'path_efficiency': inverted_mean_path / direct_mean_path if direct_path_lengths and inverted_path_lengths else 0,
    }


if __name__ == "__main__":
    # Test with multiple participants/sessions
    test_cases = [
        ('FAR7', 'I2'),  # Experienced
        ('FAR6', 'I1'),  # Early
        ('FAR6', 'I10'),  # Late
    ]

    results = {}
    for participant, session in test_cases:
        try:
            result = analyze_control_efficiency(participant, session)
            results[f"{participant}_{session}"] = result
        except Exception as e:
            print(f"\n❌ Error with {participant}/{session}: {e}")
            import traceback
            traceback.print_exc()

    # Summary comparison
    print(f"\n{'='*70}")
    print("SUMMARY COMPARISON")
    print(f"{'='*70}\n")

    for key, result in results.items():
        if result:
            print(f"{key}:")
            print(f"  Duration - Direct: {result['direct_mean_duration']:.2f}s, Inverted: {result['inverted_mean_duration']:.2f}s")
            print(f"  Path - Direct: {result['direct_mean_path']:.2f}m, Inverted: {result['inverted_mean_path']:.2f}m")
            print(f"  Efficiency - Time: {result['time_efficiency']:.2f}x, Path: {result['path_efficiency']:.2f}x")
            print()
