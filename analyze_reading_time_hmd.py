#!/usr/bin/env python3
"""
Analyze reading/memorization time using HMD (headset) position
Track when user actually starts moving after seeing the sequence
"""

import json
import math
import sys
from pathlib import Path
from datetime import datetime
from collections import defaultdict

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.unified_loader import UnifiedDataLoader

def calculate_distance(pos1, pos2):
    """Calculate 3D Euclidean distance between two positions"""
    if not pos1 or not pos2:
        return 0

    # Handle different position formats
    if isinstance(pos1, dict):
        x1, y1, z1 = pos1.get('x', 0), pos1.get('y', 0), pos1.get('z', 0)
    else:
        x1, y1, z1 = pos1[0], pos1[1], pos1[2]

    if isinstance(pos2, dict):
        x2, y2, z2 = pos2.get('x', 0), pos2.get('y', 0), pos2.get('z', 0)
    else:
        x2, y2, z2 = pos2[0], pos2[1], pos2[2]

    return math.sqrt((x2-x1)**2 + (y2-y1)**2 + (z2-z1)**2)


def analyze_reading_time_with_hmd(participant, session, movement_threshold=0.2):
    """
    Analyze reading time using HMD movement
    Reading time = time from menu check (Type 18) until HMD moves > threshold
    """

    # Use unified loader to support all formats
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        return None

    # Track reading times
    reading_times = []
    menu_check_times = []

    # Find menu checks and track HMD movement after
    for i, event in enumerate(events):
        event_type = event.get('Type')

        if event_type == 18:  # MENU CHECK - sequence shown
            check_time = event.get('RelativeTime', 0)
            data = event.get('Data', {})

            # Only count if it has CurrentTasks (actual sequence check)
            if 'CurrentTasks' in data:
                menu_check_times.append({
                    'time': check_time,
                    'index': i,
                    'score': data.get('CurrentScore', 0)
                })

    # For each menu check, find when HMD starts moving
    for check in menu_check_times:
        check_time = check['time']
        check_idx = check['index']

        # Get HMD position at check time
        initial_hmd_pos = None

        # Look for nearest DEVICE_STATS (Type 9) to get initial position
        for j in range(check_idx, min(check_idx + 100, len(events))):
            if events[j].get('Type') == 9:  # DEVICE_STATS
                data = events[j].get('Data', {})
                initial_hmd_pos = data.get('HMDPos', data.get('HMDCenterEyePos'))
                break

        if not initial_hmd_pos:
            continue

        # Now track when HMD moves significantly
        movement_detected = False
        for j in range(check_idx + 1, min(check_idx + 5000, len(events))):  # Look ahead up to 5000 events
            event = events[j]

            if event.get('Type') == 9:  # DEVICE_STATS
                data = event.get('Data', {})
                current_hmd_pos = data.get('HMDPos', data.get('HMDCenterEyePos'))

                if current_hmd_pos:
                    distance = calculate_distance(initial_hmd_pos, current_hmd_pos)

                    if distance > movement_threshold:
                        # Movement detected!
                        move_time = event.get('RelativeTime', 0)
                        reading_time = move_time - check_time

                        if reading_time < 120:  # Reasonable reading time (< 2 minutes)
                            reading_times.append({
                                'reading_time': reading_time,
                                'movement_distance': distance,
                                'score_at_check': check['score']
                            })
                        movement_detected = True
                        break

            # Also check for other activity indicators
            elif event.get('Type') in [4, 11, 12]:  # OBJECT_MOVE_START, CORRECT/INCORRECT_PLACEMENT
                # User started interacting
                move_time = event.get('RelativeTime', 0)
                reading_time = move_time - check_time

                if reading_time < 120:
                    reading_times.append({
                        'reading_time': reading_time,
                        'movement_distance': -1,  # Flag for non-HMD detection
                        'score_at_check': check['score']
                    })
                movement_detected = True
                break

        if not movement_detected:
            # Couldn't detect movement start
            pass

    return reading_times


def analyze_all_sessions_reading_time(participant='FAR6'):
    """Analyze reading time progression across all sessions"""

    print(f"READING TIME ANALYSIS USING HMD MOVEMENT")
    print(f"Movement threshold: 0.2 meters")
    print("="*80)

    sessions = [f'I{i}' for i in range(1, 11)]
    all_results = []

    print(f"\n{'Session':<8} | {'Checks':<6} | {'Avg Read':<10} | {'Min Read':<10} | {'Max Read':<10} | {'Std Dev':<10}")
    print("-"*80)

    for session in sessions:
        reading_times = analyze_reading_time_with_hmd(participant, session)

        if reading_times:
            times = [rt['reading_time'] for rt in reading_times]

            avg_time = sum(times) / len(times)
            min_time = min(times)
            max_time = max(times)

            # Calculate standard deviation
            variance = sum((t - avg_time)**2 for t in times) / len(times)
            std_dev = math.sqrt(variance)

            print(f"{session:<8} | {len(times):<6} | {avg_time:<9.1f}s | {min_time:<9.1f}s | {max_time:<9.1f}s | {std_dev:<9.1f}s")

            all_results.append({
                'session': session,
                'reading_times': times,
                'avg': avg_time,
                'min': min_time,
                'max': max_time,
                'std': std_dev,
                'count': len(times)
            })

    # Progression analysis
    if len(all_results) >= 6:
        print("\n" + "="*80)
        print("READING TIME PROGRESSION")
        print("="*80)

        early = all_results[:3]
        late = all_results[-3:]

        early_avg = sum(r['avg'] for r in early) / len(early)
        late_avg = sum(r['avg'] for r in late) / len(late)

        print(f"\nEarly Sessions (1-3): {early_avg:.1f}s average reading time")
        print(f"Late Sessions (8-10): {late_avg:.1f}s average reading time")
        print(f"Change: {late_avg - early_avg:+.1f}s ({(late_avg/early_avg - 1)*100:+.1f}%)")

        # Consistency analysis
        early_std = sum(r['std'] for r in early) / len(early)
        late_std = sum(r['std'] for r in late) / len(late)

        print(f"\nReading Time Consistency (Std Dev):")
        print(f"Early: {early_std:.1f}s")
        print(f"Late: {late_std:.1f}s")

        if late_std < early_std:
            print("→ More consistent reading strategy in later sessions")
        else:
            print("→ More variable reading strategy in later sessions")

        # Visual representation
        print("\n" + "="*80)
        print("READING TIME VISUALIZATION")
        print("="*80)

        max_avg = max(r['avg'] for r in all_results)

        print("\nAverage Reading Time per Session:")
        for r in all_results:
            bar_len = int(r['avg'] / max_avg * 30)
            bar = '█' * bar_len + '░' * (30 - bar_len)
            print(f"  {r['session']}: {bar} {r['avg']:.1f}s")

        print("\nReading Events per Session:")
        max_count = max(r['count'] for r in all_results)
        for r in all_results:
            bar_len = int(r['count'] / max_count * 30)
            bar = '█' * bar_len + '░' * (30 - bar_len)
            print(f"  {r['session']}: {bar} {r['count']} checks tracked")

    return all_results


def compare_movement_thresholds(participant='FAR6', session='I1'):
    """Test different movement thresholds to find optimal value"""

    print(f"\nTESTING DIFFERENT MOVEMENT THRESHOLDS FOR {participant}/{session}")
    print("="*80)

    thresholds = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.5]

    print(f"{'Threshold':<12} | {'Detections':<12} | {'Avg Reading':<12} | {'Min':<8} | {'Max':<8}")
    print("-"*80)

    for threshold in thresholds:
        reading_times = analyze_reading_time_with_hmd(participant, session, threshold)

        if reading_times:
            times = [rt['reading_time'] for rt in reading_times]
            avg_time = sum(times) / len(times)

            print(f"{threshold:<11.2f}m | {len(times):<12} | {avg_time:<11.1f}s | {min(times):<7.1f}s | {max(times):<7.1f}s")
        else:
            print(f"{threshold:<11.2f}m | No data")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Analyze reading time using HMD movement')
    parser.add_argument('-p', '--participant', default='FAR6', help='Participant ID (default: FAR6)')
    parser.add_argument('-s', '--session', default='I1', help='Session for threshold testing (default: I1)')
    parser.add_argument('--no-threshold-test', action='store_true', help='Skip threshold testing')

    args = parser.parse_args()

    # Main analysis
    print(f"Analyzing {args.participant}'s reading time using HMD movement detection\n")

    # Test different thresholds on first session
    if not args.no_threshold_test:
        compare_movement_thresholds(args.participant, args.session)

    # Full analysis with 0.2m threshold
    print("\n" + "="*80)
    all_results = analyze_all_sessions_reading_time(args.participant)

    # Additional insights
    if all_results:
        print("\n" + "="*80)
        print("KEY INSIGHTS")
        print("="*80)

        total_checks = sum(r['count'] for r in all_results)
        total_time = sum(sum(r['reading_times']) for r in all_results)

        print(f"\nTotal reading events tracked: {total_checks}")
        print(f"Total time spent reading: {total_time:.1f}s ({total_time/60:.1f} minutes)")
        print(f"Average reading time across all sessions: {total_time/total_checks:.1f}s")

        # Find fastest and slowest reading
        all_times = []
        for r in all_results:
            for t in r['reading_times']:
                all_times.append((t, r['session']))

        fastest = min(all_times, key=lambda x: x[0])
        slowest = max(all_times, key=lambda x: x[0])

        print(f"\nFastest reading: {fastest[0]:.1f}s (Session {fastest[1]})")
        print(f"Slowest reading: {slowest[0]:.1f}s (Session {slowest[1]})")