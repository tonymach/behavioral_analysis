"""Check what information is in placement events"""
from core.unified_loader import UnifiedDataLoader
import json

loader = UnifiedDataLoader()

# Load FAR1 session
print("="*80)
print("FAR1 - I2: Checking Placement Events")
print("="*80)
events = loader.load_events('FAR1', 'I2')

type_11_events = [e for e in events if e.get('Type') == 11][:3]
type_12_events = [e for e in events if e.get('Type') == 12][:3]

print(f"\nFirst 3 CorrectBirdPlacement (Type 11) events:")
for i, event in enumerate(type_11_events):
    print(f"\nEvent {i+1}:")
    print(json.dumps(event.get('Data', {}), indent=2))

print(f"\n\nFirst 3 IncorrectBirdPlacement (Type 12) events:")
for i, event in enumerate(type_12_events):
    print(f"\nEvent {i+1}:")
    print(json.dumps(event.get('Data', {}), indent=2))

print("\n" + "="*80)
print("Checking if placement events have task identifiers")
print("="*80)

# Check if any placement has info about which task it belongs to
all_placements = [e for e in events if e.get('Type') in [11, 12]]
if all_placements:
    sample = all_placements[0].get('Data', {})
    print(f"\nKeys in placement event Data: {list(sample.keys())}")

    # Check for common task identifiers
    potential_keys = ['TaskID', 'TaskIndex', 'StationID', 'CorrectNestIndex',
                      'BirdBathShape', 'TaskControllerName', 'CurrentTask']

    print("\nChecking for task identification fields:")
    for key in potential_keys:
        if key in sample:
            print(f"  ✓ Has '{key}': {sample[key]}")
        else:
            print(f"  ✗ Missing '{key}'")
