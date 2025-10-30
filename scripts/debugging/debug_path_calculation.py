"""Debug path calculation to see why direct/inverted are identical"""
from core.unified_loader import UnifiedDataLoader
import numpy as np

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
    """Debug path calculation for a session"""
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        print("No events!")
        return

    print(f"\n{'='*80}")
    print(f"Debugging {participant} - {session}")
    print(f"{'='*80}\n")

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

    sequences.sort(key=lambda x: x[0])

    # Get movement data
    movement_events = [e for e in events if e.get('Type') == 9]
    placements = sorted([e for e in events if e.get('Type') in [11, 12]],
                       key=lambda x: x.get('RelativeTime', 0))

    # Track paths per control type
    hmd_direct = []
    hmd_inverted = []

    print(f"Total placements: {len(placements)}")
    print(f"Total sequences: {len(sequences)}")
    print(f"Total movement events: {len(movement_events)}\n")

    # Process first 10 placements with detailed output
    for i, placement in enumerate(placements[:10]):
        placement_time = placement.get('RelativeTime', 0)
        placement_data = placement.get('Data', {})

        task_id = placement_data.get('TaskID')
        if task_id is None:
            print(f"Placement {i+1}: No TaskID")
            continue

        # Find closest preceding sequence
        closest_seq = None
        for seq_start_time, seq_tasks in reversed(sequences):
            if seq_start_time <= placement_time:
                closest_seq = (seq_start_time, seq_tasks)
                break

        if closest_seq is None:
            print(f"Placement {i+1}: No sequence found")
            continue

        _, seq_tasks = closest_seq
        if task_id not in seq_tasks:
            print(f"Placement {i+1}: TaskID {task_id} not in sequence")
            continue

        task = seq_tasks[task_id]
        control_type = task['control_type']

        # Get movement events for this task
        prev_time = placements[i-1].get('RelativeTime', 0) if i > 0 else closest_seq[0]
        task_movements = [e for e in movement_events
                         if prev_time <= e.get('RelativeTime', 0) <= placement_time]

        # Extract positions
        hmd_positions = [e.get('Data', {}).get('HMDPos') for e in task_movements]
        hmd_positions = [p for p in hmd_positions if p]

        # Calculate path length
        hmd_path = calculate_path_length(hmd_positions)

        if control_type == 'direct':
            hmd_direct.append(hmd_path)
        else:
            hmd_inverted.append(hmd_path)

        print(f"Placement {i+1:2d}: TaskID={task_id}, Type={control_type:8s}, "
              f"Movement samples={len(task_movements):4d}, Path={hmd_path:7.2f}")

    # Show summary
    print(f"\n{'='*80}")
    print("SUMMARY (first 10 placements)")
    print(f"{'='*80}")
    print(f"Direct tasks: {len(hmd_direct)}")
    print(f"  Paths: {[f'{p:.2f}' for p in hmd_direct]}")
    print(f"  Mean: {np.mean(hmd_direct) if hmd_direct else 0:.2f}")
    print(f"\nInverted tasks: {len(hmd_inverted)}")
    print(f"  Paths: {[f'{p:.2f}' for p in hmd_inverted]}")
    print(f"  Mean: {np.mean(hmd_inverted) if hmd_inverted else 0:.2f}")


if __name__ == '__main__':
    # Test on I2 (which shows identical values)
    debug_session('FAR1', 'I2')

    # Also test I1 (which shows different values)
    debug_session('FAR1', 'I1')
