"""
Generate comprehensive longitudinal analysis report for all participants
"""
import pandas as pd
import numpy as np
from pathlib import Path
from core.unified_loader import UnifiedDataLoader
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing
from typing import Dict, List, Optional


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


def process_single_session(participant: str, session: str) -> Optional[Dict]:
    """Process a single session - designed to be run in parallel"""
    try:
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

        # Get movement data
        movement_events = [e for e in events if e.get('Type') == 9]
        placements = sorted([e for e in events if e.get('Type') in [11, 12]],
                           key=lambda x: x.get('RelativeTime', 0))

        # Calculate paths for each control type
        hmd_direct = []
        hmd_inverted = []
        controller_direct = []
        controller_inverted = []
        direct_count = 0
        inverted_count = 0

        # Pre-sort sequences by start time for faster lookup
        sequences.sort(key=lambda x: x[0])

        for i, placement in enumerate(placements):
            placement_time = placement.get('RelativeTime', 0)
            placement_data = placement.get('Data', {})

            task_id = placement_data.get('TaskID')
            if task_id is None:
                continue

            # Find closest preceding sequence
            closest_seq = None
            for seq_start_time, seq_tasks in reversed(sequences):
                if seq_start_time <= placement_time:
                    closest_seq = (seq_start_time, seq_tasks)
                    break

            if closest_seq is None:
                continue

            _, seq_tasks = closest_seq
            if task_id not in seq_tasks:
                continue

            task = seq_tasks[task_id]
            control_type = task['control_type']

            # Get movement events for this task
            prev_time = placements[i-1].get('RelativeTime', 0) if i > 0 else closest_seq[0]
            task_movements = [e for e in movement_events
                             if prev_time <= e.get('RelativeTime', 0) <= placement_time]

            # Extract positions
            hmd_positions = [e.get('Data', {}).get('HMDPos') for e in task_movements]
            controller_positions = [e.get('Data', {}).get('DevicePos') for e in task_movements]

            # Calculate path lengths
            hmd_path = calculate_path_length([p for p in hmd_positions if p])
            controller_path = calculate_path_length([p for p in controller_positions if p])

            if control_type == 'direct':
                hmd_direct.append(hmd_path)
                controller_direct.append(controller_path)
                direct_count += 1
            else:
                hmd_inverted.append(hmd_path)
                controller_inverted.append(controller_path)
                inverted_count += 1

        # Session duration using SessionStart (Type 2) and SessionEnd (Type 3)
        session_start_events = [e for e in events if e.get('Type') == 2]
        session_end_events = [e for e in events if e.get('Type') == 3]

        if session_start_events and session_end_events:
            start_time = session_start_events[0].get('RelativeTime', 0)
            end_time = session_end_events[-1].get('RelativeTime', 0)
            session_duration = (end_time - start_time) / 60  # minutes
        else:
            # Fallback to last event time if session events missing
            session_duration = events[-1].get('RelativeTime', 0) / 60 if events else 0

        return {
            'participant': participant,
            'session': session,
            'hmd_path_direct_avg': np.mean(hmd_direct) if hmd_direct else np.nan,
            'hmd_path_inverted_avg': np.mean(hmd_inverted) if hmd_inverted else np.nan,
            'controller_path_direct_avg': np.mean(controller_direct) if controller_direct else np.nan,
            'controller_path_inverted_avg': np.mean(controller_inverted) if controller_inverted else np.nan,
            'hmd_path_direct_total': np.sum(hmd_direct) if hmd_direct else np.nan,
            'hmd_path_inverted_total': np.sum(hmd_inverted) if hmd_inverted else np.nan,
            'controller_path_direct_total': np.sum(controller_direct) if controller_direct else np.nan,
            'controller_path_inverted_total': np.sum(controller_inverted) if controller_inverted else np.nan,
            'task_counts_direct': direct_count,
            'task_counts_inverted': inverted_count,
            'session_duration': session_duration,
            'total_placements': len(placements),
            'total_sequences': len(sequences),
            'total_events': len(events)
        }

    except Exception as e:
        print(f"Error processing {participant}/{session}: {e}")
        return None


def generate_report():
    """Generate comprehensive report for all participants"""
    loader = UnifiedDataLoader()

    # Get all participants
    participants = loader.get_participants()

    print(f"Found {len(participants)} participants: {', '.join(sorted(participants))}")
    print()

    all_results = []

    for participant in sorted(participants):
        print(f"\n{'='*80}")
        print(f"Processing {participant}")
        print(f"{'='*80}")

        sessions = loader.get_sessions(participant)
        print(f"Found {len(sessions)} sessions")

        if not sessions:
            continue

        # Process sessions in parallel
        max_workers = min(multiprocessing.cpu_count(), len(sessions))
        print(f"Using {max_workers} parallel workers...")

        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            future_to_session = {
                executor.submit(process_single_session, participant, session): session
                for session in sessions
            }

            for i, future in enumerate(as_completed(future_to_session)):
                session = future_to_session[future]
                try:
                    result = future.result()
                    if result:
                        all_results.append(result)
                        print(f"  ✓ Completed {session} ({i+1}/{len(sessions)})")
                except Exception as e:
                    print(f"  ✗ ERROR processing {session}: {e}")
                    import traceback
                    traceback.print_exc()
                    # Continue processing other sessions

    # Convert to DataFrame
    df = pd.DataFrame(all_results)

    # Save to CSV
    output_file = 'longitudinal_analysis_report.csv'
    df.to_csv(output_file, index=False)
    print(f"\n{'='*80}")
    print(f"Report saved to: {output_file}")
    print(f"{'='*80}")

    # Generate summary statistics
    print("\n" + "="*80)
    print("SUMMARY STATISTICS")
    print("="*80)

    print(f"\nTotal participants: {df['participant'].nunique()}")
    print(f"Total sessions: {len(df)}")
    print(f"Total placements: {df['total_placements'].sum():.0f}")
    print(f"Total direct tasks: {df['task_counts_direct'].sum():.0f}")
    print(f"Total inverted tasks: {df['task_counts_inverted'].sum():.0f}")

    print("\n" + "-"*80)
    print("Per-Participant Summary:")
    print("-"*80)

    for participant in sorted(df['participant'].unique()):
        participant_df = df[df['participant'] == participant]
        print(f"\n{participant}:")
        print(f"  Sessions: {len(participant_df)}")
        print(f"  Total placements: {participant_df['total_placements'].sum():.0f}")
        print(f"  Direct tasks: {participant_df['task_counts_direct'].sum():.0f}")
        print(f"  Inverted tasks: {participant_df['task_counts_inverted'].sum():.0f}")
        print(f"  Avg HMD path per task (direct): {participant_df['hmd_path_direct_avg'].mean():.2f}m")
        print(f"  Avg HMD path per task (inverted): {participant_df['hmd_path_inverted_avg'].mean():.2f}m")
        print(f"  Total HMD path (direct): {participant_df['hmd_path_direct_total'].sum():.2f}m")
        print(f"  Total HMD path (inverted): {participant_df['hmd_path_inverted_total'].sum():.2f}m")
        print(f"  Avg session duration: {participant_df['session_duration'].mean():.1f} min")

    print("\n" + "="*80)
    print("Detailed data available in:", output_file)
    print("="*80)

    return df


if __name__ == '__main__':
    print("Generating Longitudinal Analysis Report")
    print("="*80)
    df = generate_report()
