"""
Test all FAR1 sessions to verify matching logic works correctly
"""

import sys
from pathlib import Path
import numpy as np
from core.unified_loader import UnifiedDataLoader


def test_session_matching(participant: str, session: str):
    """Test matching logic for one session"""

    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        return None

    # Get Type 10 events and build sequences
    type_10_events = [e for e in events if e.get('Type') == 10]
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

    # Get placements
    placements = [e for e in events if e.get('Type') in [11, 12]]

    # Try to match
    direct_count = 0
    inverted_count = 0
    unmatched_count = 0

    for placement in placements:
        placement_time = placement.get('RelativeTime', 0)
        placement_data = placement.get('Data', {})

        task_id = placement_data.get('TaskID')
        if task_id is None:
            unmatched_count += 1
            continue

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
            unmatched_count += 1
            continue

        _, seq_tasks = closest_seq
        if task_id not in seq_tasks:
            unmatched_count += 1
            continue

        task = seq_tasks[task_id]
        control_type = task['control_type']

        if control_type == 'direct':
            direct_count += 1
        else:
            inverted_count += 1

    # Get expected counts from first sequence
    expected_direct = 0
    expected_inverted = 0
    if type_10_events:
        tasks = type_10_events[0].get('Data', {}).get('Tasks', [])
        shapes = [t.get('BirdBathShape') for t in tasks]
        expected_direct = shapes.count(1)
        expected_inverted = shapes.count(0)

    return {
        'session': session,
        'total_events': len(events),
        'type_10_count': len(type_10_events),
        'sequences_count': len(sequences),
        'placement_count': len(placements),
        'expected_direct_per_seq': expected_direct,
        'expected_inverted_per_seq': expected_inverted,
        'actual_direct': direct_count,
        'actual_inverted': inverted_count,
        'unmatched': unmatched_count,
        'has_both_types': direct_count > 0 and inverted_count > 0
    }


if __name__ == '__main__':
    print("="*100)
    print("TESTING ALL FAR1 SESSIONS")
    print("="*100)

    loader = UnifiedDataLoader()
    sessions = loader.get_sessions('FAR1')

    print(f"\nFound {len(sessions)} sessions for FAR1\n")

    results = []

    for session in sorted(sessions):
        print(f"Testing {session}...", end=" ")
        result = test_session_matching('FAR1', session)

        if result:
            results.append(result)
            status = "✓" if result['has_both_types'] else "✗"
            print(f"{status} Direct: {result['actual_direct']}, Inverted: {result['actual_inverted']}, Unmatched: {result['unmatched']}")
        else:
            print("✗ No events")

    # Summary table
    print("\n" + "="*100)
    print("DETAILED RESULTS")
    print("="*100)
    print(f"{'Session':<10} {'Events':<10} {'Type10':<10} {'Seqs':<10} {'Places':<10} {'Direct':<10} {'Inverted':<10} {'Unmatched':<10} {'Status':<10}")
    print("-"*100)

    for r in results:
        status = "✓ GOOD" if r['has_both_types'] else "✗ MISSING"
        print(f"{r['session']:<10} {r['total_events']:<10} {r['type_10_count']:<10} {r['sequences_count']:<10} "
              f"{r['placement_count']:<10} {r['actual_direct']:<10} {r['actual_inverted']:<10} "
              f"{r['unmatched']:<10} {status:<10}")

    # Statistics
    print("\n" + "="*100)
    print("STATISTICS")
    print("="*100)

    total_sessions = len(results)
    good_sessions = sum(1 for r in results if r['has_both_types'])

    print(f"Total sessions: {total_sessions}")
    print(f"Sessions with both control types: {good_sessions}/{total_sessions} ({100*good_sessions/total_sessions:.1f}%)")

    if good_sessions < total_sessions:
        print(f"\n⚠️  {total_sessions - good_sessions} session(s) missing one control type!")
        print("These sessions may need investigation:")
        for r in results:
            if not r['has_both_types']:
                print(f"  - {r['session']}: Direct={r['actual_direct']}, Inverted={r['actual_inverted']}")
    else:
        print("\n✓ All sessions have both control types!")

    # Total counts
    total_direct = sum(r['actual_direct'] for r in results)
    total_inverted = sum(r['actual_inverted'] for r in results)
    total_unmatched = sum(r['unmatched'] for r in results)

    print(f"\nTotal placements across all sessions:")
    print(f"  Direct: {total_direct}")
    print(f"  Inverted: {total_inverted}")
    print(f"  Unmatched: {total_unmatched}")
    print(f"  Ratio (Direct/Inverted): {total_direct/total_inverted:.2f}")
