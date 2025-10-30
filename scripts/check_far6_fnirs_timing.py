"""
Check fNIRS stream timing in FAR6 intervention_01

Investigate why fNIRS data doesn't overlap with task periods.
"""

from pathlib import Path
import pyxdf
import json

def main():
    xdf_path = Path('/Users/anthonymachula/Documents/Flight/FAR_Organized/FAR6/intervention_01.xdf')

    print("="*80)
    print(f"Checking: {xdf_path.name}")
    print("="*80)

    data, _ = pyxdf.load_xdf(str(xdf_path), verbose=False)

    # Find streams
    fnirs_stream = None
    unity_game_stream = None
    unity_continuous_stream = None

    for stream in data:
        stream_name = stream['info']['name'][0]
        stream_type = stream['info']['type'][0]

        if 'NIRS' in stream_type:
            fnirs_stream = stream
        elif 'GameEvents' in stream_name:
            unity_game_stream = stream
        elif 'Continuous' in stream_name and 'Unity' in stream_name:
            unity_continuous_stream = stream

    # Check fNIRS stream timing
    if fnirs_stream:
        fnirs_times = fnirs_stream['time_stamps']
        print(f"\nfNIRS Stream:")
        print(f"  Start: {fnirs_times[0]:.2f}s")
        print(f"  End: {fnirs_times[-1]:.2f}s")
        print(f"  Duration: {fnirs_times[-1] - fnirs_times[0]:.2f}s")
        print(f"  Samples: {len(fnirs_times)}")
    else:
        print("\n✗ No fNIRS stream found")
        return

    # Check Unity continuous stream timing
    if unity_continuous_stream:
        unity_times = unity_continuous_stream['time_stamps']
        print(f"\nUnity Continuous Stream:")
        print(f"  Start: {unity_times[0]:.2f}s")
        print(f"  End: {unity_times[-1]:.2f}s")
        print(f"  Duration: {unity_times[-1] - unity_times[0]:.2f}s")
        print(f"  Samples: {len(unity_times)}")
    else:
        print("\n✗ No Unity Continuous stream found")

    # Check task timing
    if unity_game_stream:
        task_updates = []

        for i in range(len(unity_game_stream['time_series'])):
            try:
                event_json = json.loads(unity_game_stream['time_series'][i][0])
                if event_json.get('eventType') == 'TaskUpdate':
                    timestamp = unity_game_stream['time_stamps'][i]
                    task_updates.append(timestamp)
            except:
                continue

        if len(task_updates) > 0:
            print(f"\nTask Updates (TaskUpdate events):")
            print(f"  Count: {len(task_updates)}")
            print(f"  First task: {task_updates[0]:.2f}s")
            print(f"  Last task: {task_updates[-1]:.2f}s")
            print(f"  Duration: {task_updates[-1] - task_updates[0]:.2f}s")

            # Check overlap
            print(f"\nOverlap Analysis:")
            print(f"  fNIRS: {fnirs_times[0]:.2f}s - {fnirs_times[-1]:.2f}s")
            print(f"  Tasks: {task_updates[0]:.2f}s - {task_updates[-1]:.2f}s")

            # Check if tasks are within fNIRS range
            if task_updates[0] >= fnirs_times[0] and task_updates[-1] <= fnirs_times[-1]:
                print("  ✓ Tasks are within fNIRS recording period")
            else:
                print("  ✗ Tasks are OUTSIDE fNIRS recording period!")

                if task_updates[0] < fnirs_times[0]:
                    print(f"    - Tasks start {fnirs_times[0] - task_updates[0]:.2f}s BEFORE fNIRS")
                if task_updates[-1] > fnirs_times[-1]:
                    print(f"    - Tasks end {task_updates[-1] - fnirs_times[-1]:.2f}s AFTER fNIRS")

            # Count tasks within fNIRS range
            tasks_in_range = sum(1 for t in task_updates if fnirs_times[0] <= t <= fnirs_times[-1])
            print(f"  Tasks within fNIRS range: {tasks_in_range}/{len(task_updates)}")

if __name__ == '__main__':
    main()
