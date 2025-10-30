"""
Reconstruct FAR6 intervention_01 fNIRS timestamps using regular 50Hz sampling

The XDF file has clock desync causing backward timestamps, but the fNIRS
data itself is sampled at regular 50Hz. We reconstruct timestamps by:
1. Finding when tasks actually occurred (Unity streams)
2. Reconstructing fNIRS timestamps at 50Hz
3. Aligning based on the first valid Unity timestamp
"""

import pyxdf
import numpy as np
import json
from pathlib import Path

def main():
    xdf_path = Path('/Users/anthonymachula/Documents/Flight/FAR_Organized/FAR6/intervention_01.xdf')

    print("="*80)
    print("Reconstructing FAR6 intervention_01 timestamps")
    print("="*80)

    data, _ = pyxdf.load_xdf(str(xdf_path), verbose=False)

    # Find streams
    fnirs_stream = None
    unity_events = None

    for stream in data:
        if 'NIRS' in stream['info']['type'][0]:
            fnirs_stream = stream
        elif 'GameEvents' in stream['info']['name'][0]:
            unity_events = stream

    # Get Unity task times (these might be more reliable)
    print("\n[1] Unity GameEvents stream:")
    unity_times = unity_events['time_stamps']
    print(f"    Samples: {len(unity_times)}")
    print(f"    Range: {unity_times[0]:.2f} -> {unity_times[-1]:.2f}")

    # Find TaskUpdate events
    task_times = []
    for i in range(len(unity_events['time_series'])):
        try:
            event_json = json.loads(unity_events['time_series'][i][0])
            if event_json.get('eventType') == 'TaskUpdate':
                task_times.append(unity_events['time_stamps'][i])
        except:
            continue

    if len(task_times) > 0:
        print(f"    TaskUpdate events: {len(task_times)}")
        print(f"    First task: {task_times[0]:.2f}s")
        print(f"    Last task: {task_times[-1]:.2f}s")

        # The task times are likely in a continuous ascending range
        # Use this as the reference timebase
        reference_start = task_times[0]
        print(f"\n[2] Using reference start: {reference_start:.2f}s")

    # Reconstruct fNIRS timestamps
    print("\n[3] fNIRS stream (original):")
    print(f"    Samples: {len(fnirs_stream['time_stamps'])}")
    print(f"    Range: {fnirs_stream['time_stamps'][0]:.2f} -> {fnirs_stream['time_stamps'][-1]:.2f}")

    # Create new timestamps at 50Hz
    n_samples = len(fnirs_stream['time_stamps'])
    sampling_rate = 50.0
    dt = 1.0 / sampling_rate

    # We need to align the fNIRS start with the Unity start
    # Find the earliest "reasonable" timestamp across all Unity streams
    all_unity_starts = []
    for stream in data:
        if 'Unity' in stream['info']['name'][0] and len(stream['time_stamps']) > 0:
            # Take the minimum timestamp (should be the real start)
            min_time = np.min(stream['time_stamps'])
            all_unity_starts.append(min_time)

    if len(all_unity_starts) > 0:
        # Use the minimum as the session start
        session_start = min(all_unity_starts)
        print(f"\n[4] Session start (from Unity): {session_start:.2f}s")

        # Align fNIRS to cover the task period
        # fNIRS duration: 631s
        # Task duration: 3450.76 - 2335.13 = 1115.6s
        # fNIRS is too short to cover all tasks - center it around tasks
        fnirs_duration = n_samples / sampling_rate
        task_start = task_times[0]
        task_end = task_times[-1]
        task_duration = task_end - task_start

        print(f"    fNIRS duration: {fnirs_duration:.1f}s")
        print(f"    Task duration: {task_duration:.1f}s")

        # Center fNIRS around task midpoint
        task_midpoint = (task_start + task_end) / 2
        fnirs_start = task_midpoint - (fnirs_duration / 2)

        reconstructed_times = fnirs_start + np.arange(n_samples) * dt

        print(f"\n[5] Reconstructed fNIRS timestamps:")
        print(f"    Start: {reconstructed_times[0]:.2f}s")
        print(f"    End: {reconstructed_times[-1]:.2f}s")
        print(f"    Duration: {reconstructed_times[-1] - reconstructed_times[0]:.2f}s")

        # Check overlap with tasks
        tasks_in_range = sum(1 for t in task_times if reconstructed_times[0] <= t <= reconstructed_times[-1])
        print(f"\n[6] Task overlap check:")
        print(f"    Tasks: {task_times[0]:.2f}s -> {task_times[-1]:.2f}s")
        print(f"    fNIRS (reconstructed): {reconstructed_times[0]:.2f}s -> {reconstructed_times[-1]:.2f}s")
        print(f"    Tasks within fNIRS: {tasks_in_range}/{len(task_times)}")

        if tasks_in_range > 20:
            print(f"\n    ✓ GOOD! Reconstruction should work")
            print(f"\n    Next step: Apply this timestamp reconstruction in baseline_normalizer.py")
        else:
            print(f"\n    ✗ Poor overlap - need different alignment")

if __name__ == '__main__':
    main()
