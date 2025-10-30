"""Check event timing around placements"""
from core.unified_loader import UnifiedDataLoader

loader = UnifiedDataLoader()
events = loader.load_events('FAR1', 'I2')

# Get relevant event types
type_4 = [e for e in events if e.get('Type') == 4]  # ObjectMoveStart
type_11_12 = [e for e in events if e.get('Type') in [11, 12]]  # Placements

print(f"ObjectMoveStart events: {len(type_4)}")
print(f"Placement events: {len(type_11_12)}")
print(f"\nFirst 10 placements with nearby ObjectMoveStart:\n")

for i, placement in enumerate(type_11_12[:10]):
    p_time = placement.get('RelativeTime', 0)
    p_type = "CORRECT" if placement.get('Type') == 11 else "INCORRECT"

    # Find closest preceding Type 4
    closest_type4 = None
    min_diff = float('inf')
    for t4 in type_4:
        t4_time = t4.get('RelativeTime', 0)
        if t4_time <= p_time:
            diff = p_time - t4_time
            if diff < min_diff:
                min_diff = diff
                closest_type4 = t4

    if closest_type4:
        t4_time = closest_type4.get('RelativeTime', 0)
        print(f"Placement {i+1} ({p_type}) at {p_time:.2f}s")
        print(f"  Closest Type 4 at {t4_time:.2f}s (diff: {p_time - t4_time:.2f}s)")
        print()
