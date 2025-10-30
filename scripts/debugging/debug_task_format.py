"""Debug script to compare Task Update events between FAR1 and FAR7"""
import sys
from pathlib import Path
from core.unified_loader import UnifiedDataLoader

loader = UnifiedDataLoader()

# Load FAR1 session
print("=" * 80)
print("FAR1 - I1 Session")
print("=" * 80)
far1_events = loader.load_events('FAR1', 'I1')
far1_type10 = [e for e in far1_events if e.get('Type') == 10]
print(f"Found {len(far1_type10)} Type 10 events")
if far1_type10:
    print("\nFirst Type 10 event Data structure:")
    import json
    print(json.dumps(far1_type10[0].get('Data', {}), indent=2))

    if 'Tasks' in far1_type10[0].get('Data', {}):
        tasks = far1_type10[0]['Data']['Tasks']
        print(f"\nTasks array has {len(tasks)} items")
        if tasks:
            print("\nFirst task:")
            print(json.dumps(tasks[0], indent=2))

# Load FAR7 session
print("\n" + "=" * 80)
print("FAR7 - I1 Session")
print("=" * 80)
far7_events = loader.load_events('FAR7', 'I1')
far7_type10 = [e for e in far7_events if e.get('Type') == 10]
print(f"Found {len(far7_type10)} Type 10 events")
if far7_type10:
    print("\nFirst Type 10 event Data structure:")
    print(json.dumps(far7_type10[0].get('Data', {}), indent=2))

    if 'Tasks' in far7_type10[0].get('Data', {}):
        tasks = far7_type10[0]['Data']['Tasks']
        print(f"\nTasks array has {len(tasks)} items")
        if tasks:
            print("\nFirst task:")
            print(json.dumps(tasks[0], indent=2))

# Compare BirdBathShape presence
print("\n" + "=" * 80)
print("BirdBathShape Comparison")
print("=" * 80)
if far1_type10 and 'Tasks' in far1_type10[0].get('Data', {}):
    far1_task = far1_type10[0]['Data']['Tasks'][0]
    print(f"FAR1 first task keys: {list(far1_task.keys())}")
    print(f"FAR1 has BirdBathShape: {'BirdBathShape' in far1_task}")
    if 'BirdBathShape' in far1_task:
        print(f"FAR1 BirdBathShape value: {far1_task['BirdBathShape']}")

if far7_type10 and 'Tasks' in far7_type10[0].get('Data', {}):
    far7_task = far7_type10[0]['Data']['Tasks'][0]
    print(f"\nFAR7 first task keys: {list(far7_task.keys())}")
    print(f"FAR7 has BirdBathShape: {'BirdBathShape' in far7_task}")
    if 'BirdBathShape' in far7_task:
        print(f"FAR7 BirdBathShape value: {far7_task['BirdBathShape']}")
