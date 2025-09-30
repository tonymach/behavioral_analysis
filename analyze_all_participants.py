#!/usr/bin/env python3
"""
Universal analysis script that works with all participant data formats.
Uses unified loader to handle:
- FAR6, FAR7, FAR8: data_*.txt (JSONL)
- FAR4: lsl_game_event_*.json
- FAR1, FAR2, FAR3: .xdf (if pyxdf installed)
"""

import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
from collections import defaultdict

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.unified_loader import UnifiedDataLoader


def extract_sequences(events: List[Dict]) -> List[Dict]:
    """
    Extract sequences from Type 18 events with CurrentTasks.
    Works with both native Type 18 and converted ButtonPress events.
    """
    sequences = []

    for i, event in enumerate(events):
        if event.get('Type') == 18:
            data = event.get('Data', {})
            if isinstance(data, dict) and 'CurrentTasks' in data:
                current_tasks = data['CurrentTasks']

                # Extract sequence from TaskID fields
                sequence = []
                for task in current_tasks:
                    if isinstance(task, dict) and 'TaskID' in task:
                        sequence.append(task['TaskID'])

                if len(sequence) == 6:
                    sequences.append({
                        'index': len(sequences),
                        'sequence': sequence,
                        'time': event.get('RelativeTime', 0),
                        'timestamp': event.get('Timestamp'),
                        'score': data.get('CurrentScore', 0),
                        'raw_data': data
                    })

    return sequences


def analyze_session(participant: str, session: str, verbose: bool = True) -> Dict:
    """
    Analyze a single session using unified loader.
    """
    if verbose:
        print(f"\n{'='*60}")
        print(f"Analyzing {participant} - {session}")
        print(f"{'='*60}")

    # Load data using unified loader
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        if verbose:
            print(f"No data found for {participant}/{session}")
        return {}

    if verbose:
        print(f"Loaded {len(events)} events")

    # Extract sequences
    sequences = extract_sequences(events)
    if verbose:
        print(f"Found {len(sequences)} sequence checks")

    if not sequences:
        if verbose:
            print("No sequences found")
        return {}

    # Analyze completions
    completion_results = analyze_completions(events, sequences)

    # Analyze checking behavior
    checking_results = analyze_checking_behavior(sequences)

    # Calculate summary metrics
    total_score = sum(completion_results['scores_per_sequence'])
    max_possible = len(sequences) * 21
    efficiency = total_score / max_possible if max_possible > 0 else 0

    avg_multiplier = (sum(completion_results['multipliers_reached']) /
                     len(completion_results['multipliers_reached'])
                     if completion_results['multipliers_reached'] else 0)

    if verbose:
        print(f"\nFirst 3 sequences:")
        for seq in sequences[:3]:
            print(f"  Time {seq['time']:.1f}s: {seq['sequence']}")

        print(f"\nSummary:")
        print(f"  Total score: {total_score}")
        print(f"  Max possible: {max_possible}")
        print(f"  Scoring efficiency: {efficiency:.1%}")
        print(f"  Avg max multiplier: {avg_multiplier:.1f}")
        print(f"  Checks per sequence: {checking_results['total_checks']}")

    return {
        'participant': participant,
        'session': session,
        'num_events': len(events),
        'num_sequences': len(sequences),
        'sequences': sequences,
        'completions': completion_results,
        'checking': checking_results,
        'summary': {
            'total_score': total_score,
            'max_possible': max_possible,
            'efficiency': efficiency,
            'avg_multiplier': avg_multiplier,
            'total_checks': checking_results['total_checks']
        }
    }


def analyze_completions(events: List[Dict], sequences: List[Dict]) -> Dict:
    """Analyze task completions between sequences."""
    results = {
        'completions_per_sequence': [],
        'scores_per_sequence': [],
        'multipliers_reached': []
    }

    for seq_idx in range(len(sequences)):
        start_time = sequences[seq_idx]['time']
        end_time = sequences[seq_idx + 1]['time'] if seq_idx + 1 < len(sequences) else float('inf')

        completions = 0
        correct = 0
        score_before = 0
        score_after = 0
        max_multiplier = 1

        for event in events:
            event_time = event.get('RelativeTime', 0)
            if start_time <= event_time < end_time:
                event_type = event.get('Type')

                if event_type == 11:  # CORRECT_PLACEMENT
                    completions += 1
                    correct += 1
                elif event_type == 12:  # INCORRECT_PLACEMENT
                    completions += 1

                elif event_type == 13:  # SCORE_CHANGE
                    data = event.get('Data', {})
                    if isinstance(data, dict):
                        # Handle both field naming conventions
                        new_score = data.get('Score', data.get('NewScore', 0))
                        if score_before == 0 and new_score > 0:
                            score_change = data.get('ScoreChange', data.get('Increment', 0))
                            score_before = new_score - score_change
                        score_after = new_score

                        # Check multiplier
                        multiplier = data.get('RecallMultiplier', data.get('Multiplier', 1))
                        if multiplier > max_multiplier:
                            max_multiplier = multiplier

        results['completions_per_sequence'].append(completions)
        results['scores_per_sequence'].append(score_after - score_before)
        results['multipliers_reached'].append(max_multiplier)

    return results


def analyze_checking_behavior(sequences: List[Dict]) -> Dict:
    """Analyze when and how often users check sequences."""
    if not sequences:
        return {'total_checks': 0}

    check_intervals = []
    for i in range(1, len(sequences)):
        interval = sequences[i]['time'] - sequences[i-1]['time']
        check_intervals.append(interval)

    avg_interval = sum(check_intervals) / len(check_intervals) if check_intervals else 0

    patterns = {
        'never_check': sum(1 for i in check_intervals if i > 60),
        'strategic': sum(1 for i in check_intervals if 20 <= i <= 60),
        'frequent': sum(1 for i in check_intervals if i < 20),
    }

    return {
        'total_checks': len(sequences),
        'avg_check_interval': avg_interval,
        'patterns': patterns,
        'check_times': [seq['time'] for seq in sequences]
    }


def analyze_all_participants(verbose: bool = True):
    """Analyze all available participants."""
    loader = UnifiedDataLoader()
    participants = loader.get_participants()

    print("\n" + "="*80)
    print("ALL PARTICIPANTS ANALYSIS")
    print("="*80)

    all_results = []

    for participant in participants:
        info = loader.get_participant_info(participant)

        if not info['available']:
            print(f"\n{participant}: Data format not supported ({info['format'] or 'Unknown'})")
            continue

        print(f"\n{participant}: {info['format']} format, {len(info['sessions'])} sessions")

        # Analyze first and last sessions
        if info['sessions']:
            # First session
            first_session = info['sessions'][0]
            first_results = analyze_session(participant, first_session, verbose=False)

            # Last session
            last_session = info['sessions'][-1]
            last_results = analyze_session(participant, last_session, verbose=False)

            if first_results and last_results:
                print(f"  First session ({first_session}):")
                print(f"    Score: {first_results['summary']['total_score']}")
                print(f"    Efficiency: {first_results['summary']['efficiency']:.1%}")
                print(f"    Avg Multiplier: {first_results['summary']['avg_multiplier']:.1f}")

                print(f"  Last session ({last_session}):")
                print(f"    Score: {last_results['summary']['total_score']}")
                print(f"    Efficiency: {last_results['summary']['efficiency']:.1%}")
                print(f"    Avg Multiplier: {last_results['summary']['avg_multiplier']:.1f}")

                # Calculate change
                score_change = last_results['summary']['total_score'] - first_results['summary']['total_score']
                eff_change = last_results['summary']['efficiency'] - first_results['summary']['efficiency']
                mult_change = last_results['summary']['avg_multiplier'] - first_results['summary']['avg_multiplier']

                print(f"  Changes:")
                print(f"    Score: {score_change:+.0f} ({score_change/max(first_results['summary']['total_score'], 1)*100:+.1f}%)")
                print(f"    Efficiency: {eff_change*100:+.1f}pp")
                print(f"    Multiplier: {mult_change:+.1f}")

                all_results.append({
                    'participant': participant,
                    'first': first_results,
                    'last': last_results,
                    'changes': {
                        'score': score_change,
                        'efficiency': eff_change,
                        'multiplier': mult_change
                    }
                })

    # Summary comparison
    if all_results:
        print("\n" + "="*80)
        print("PARTICIPANT COMPARISON")
        print("="*80)
        print(f"{'Participant':<12} | {'Initial Eff':<12} | {'Final Eff':<12} | {'Change':<12} | {'Pattern':<12}")
        print("-"*80)

        for r in all_results:
            initial = r['first']['summary']['efficiency']
            final = r['last']['summary']['efficiency']
            change = r['changes']['efficiency']

            # Classify pattern
            if change > 0.1:
                pattern = "Learner"
            elif change < -0.1:
                pattern = "Decliner"
            elif initial > 0.7:
                pattern = "Expert"
            else:
                pattern = "Stable"

            print(f"{r['participant']:<12} | {initial:<11.1%} | {final:<11.1%} | {change*100:<+10.1f}pp | {pattern:<12}")

    return all_results


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description='Analyze 6-digit sequence AR memory game - All participants'
    )

    parser.add_argument(
        '-p', '--participant',
        help='Specific participant (default: all)'
    )

    parser.add_argument(
        '-s', '--session',
        help='Specific session (default: first and last)'
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Show detailed output'
    )

    parser.add_argument(
        '--all',
        action='store_true',
        help='Analyze all participants'
    )

    args = parser.parse_args()

    try:
        if args.all or not args.participant:
            analyze_all_participants(verbose=args.verbose)
        elif args.participant and args.session:
            analyze_session(args.participant, args.session, verbose=True)
        else:
            # Analyze all sessions for participant
            loader = UnifiedDataLoader()
            sessions = loader.get_sessions(args.participant)
            for session in sessions:
                analyze_session(args.participant, session, verbose=True)

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()