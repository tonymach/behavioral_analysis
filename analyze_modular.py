#!/usr/bin/env python3
"""
Modular analysis script for 6-digit sequence AR memory game.
Works without pandas dependency.
"""

import json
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

    Args:
        events: List of event dictionaries

    Returns:
        List of sequence information dictionaries
    """
    sequences = []

    # Find all Type 18 events with CurrentTasks (menu checks)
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
                        'raw_data': data
                    })

    return sequences


def analyze_completions(events: List[Dict], sequences: List[Dict]) -> Dict:
    """
    Analyze task completions between sequences.

    Args:
        events: All events
        sequences: Extracted sequences

    Returns:
        Analysis results
    """
    results = {
        'total_sequences': len(sequences),
        'completions_per_sequence': [],
        'scores_per_sequence': [],
        'multipliers_reached': []
    }

    for seq_idx in range(len(sequences)):
        # Get events between this sequence and the next
        start_time = sequences[seq_idx]['time']
        end_time = sequences[seq_idx + 1]['time'] if seq_idx + 1 < len(sequences) else float('inf')

        # Count completions in this window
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
                        # Field names: Score, ScoreChange, RecallMultiplier
                        new_score = data.get('Score', 0)
                        if score_before == 0 and new_score > 0:
                            score_before = new_score - data.get('ScoreChange', 0)
                        score_after = new_score

                        # Check multiplier
                        multiplier = data.get('RecallMultiplier', 1)
                        if multiplier > max_multiplier:
                            max_multiplier = multiplier

        results['completions_per_sequence'].append(completions)
        results['scores_per_sequence'].append(score_after - score_before)
        results['multipliers_reached'].append(max_multiplier)

    return results


def analyze_checking_behavior(sequences: List[Dict]) -> Dict:
    """
    Analyze when and how often users check sequences.

    Args:
        sequences: List of sequences

    Returns:
        Checking behavior analysis
    """
    if not sequences:
        return {}

    check_intervals = []
    for i in range(1, len(sequences)):
        interval = sequences[i]['time'] - sequences[i-1]['time']
        check_intervals.append(interval)

    avg_interval = sum(check_intervals) / len(check_intervals) if check_intervals else 0

    # Identify checking patterns
    patterns = {
        'never_check': 0,  # Very long intervals (> 60s)
        'strategic': 0,    # Moderate intervals (20-60s)
        'frequent': 0,     # Short intervals (< 20s)
    }

    for interval in check_intervals:
        if interval > 60:
            patterns['never_check'] += 1
        elif interval > 20:
            patterns['strategic'] += 1
        else:
            patterns['frequent'] += 1

    return {
        'total_checks': len(sequences),
        'avg_check_interval': avg_interval,
        'patterns': patterns,
        'check_times': [seq['time'] for seq in sequences]
    }


def analyze_session(participant: str, session: str):
    """
    Analyze a single session.

    Args:
        participant: Participant ID
        session: Session ID

    Returns:
        Analysis results
    """
    print(f"\n{'='*60}")
    print(f"Analyzing {participant} - {session}")
    print(f"{'='*60}")

    # Load data
    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        print(f"No data found for {participant}/{session}")
        return {}

    print(f"Loaded {len(events)} events")

    # Extract sequences
    sequences = extract_sequences(events)
    print(f"Found {len(sequences)} sequence checks (Type 18 with CurrentTasks)")

    if not sequences:
        print("No sequences found - this session may not have the expected data format")
        return {}

    # Show first few sequences
    print("\nFirst 3 sequences:")
    for seq in sequences[:3]:
        print(f"  Time {seq['time']:.1f}s: {seq['sequence']}")

    # Analyze completions
    completion_results = analyze_completions(events, sequences)

    print(f"\nCompletion Analysis:")
    print(f"  Completions per sequence: {completion_results['completions_per_sequence'][:5]}...")
    print(f"  Score gains per sequence: {completion_results['scores_per_sequence'][:5]}...")
    print(f"  Max multipliers reached: {completion_results['multipliers_reached'][:5]}...")

    # Analyze checking behavior
    checking_results = analyze_checking_behavior(sequences)

    print(f"\nChecking Behavior:")
    print(f"  Total checks: {checking_results['total_checks']}")
    print(f"  Avg interval: {checking_results['avg_check_interval']:.1f}s")
    print(f"  Patterns: {checking_results['patterns']}")

    # Calculate summary metrics
    total_score = sum(completion_results['scores_per_sequence'])
    max_possible = len(sequences) * 21
    efficiency = total_score / max_possible if max_possible > 0 else 0

    avg_multiplier = (sum(completion_results['multipliers_reached']) /
                     len(completion_results['multipliers_reached'])
                     if completion_results['multipliers_reached'] else 0)

    print(f"\nSummary:")
    print(f"  Total score: {total_score}")
    print(f"  Max possible: {max_possible}")
    print(f"  Scoring efficiency: {efficiency:.1%}")
    print(f"  Avg max multiplier: {avg_multiplier:.1f}")

    return {
        'participant': participant,
        'session': session,
        'sequences': sequences,
        'completions': completion_results,
        'checking': checking_results,
        'summary': {
            'total_score': total_score,
            'max_possible': max_possible,
            'efficiency': efficiency,
            'avg_multiplier': avg_multiplier
        }
    }


def analyze_progression(participant: str):
    """
    Analyze progression across all sessions.

    Args:
        participant: Participant ID
    """
    loader = UnifiedDataLoader()
    sessions = loader.get_sessions(participant)

    print(f"\n{'='*80}")
    print(f"PROGRESSION ANALYSIS FOR {participant}")
    print(f"{'='*80}")

    all_results = []

    for session in sessions:
        results = analyze_session(participant, session)
        if results:
            all_results.append(results)

    if not all_results:
        print("No valid sessions found")
        return

    # Extract progression metrics
    scores = [r['summary']['total_score'] for r in all_results]
    efficiencies = [r['summary']['efficiency'] for r in all_results]
    multipliers = [r['summary']['avg_multiplier'] for r in all_results]

    print(f"\nProgression across {len(all_results)} sessions:")
    print(f"\n{'Session':<8} | {'Score':<8} | {'Efficiency':<12} | {'Avg Mult':<8}")
    print("-" * 50)

    for i, r in enumerate(all_results):
        print(f"{r['session']:<8} | {scores[i]:<8} | {efficiencies[i]:<11.1%} | {multipliers[i]:<7.1f}")

    # Compare early vs late
    if len(all_results) >= 6:
        early_score = sum(scores[:3]) / 3
        late_score = sum(scores[-3:]) / 3

        early_eff = sum(efficiencies[:3]) / 3
        late_eff = sum(efficiencies[-3:]) / 3

        early_mult = sum(multipliers[:3]) / 3
        late_mult = sum(multipliers[-3:]) / 3

        print(f"\n{'='*50}")
        print("EARLY (Sessions 1-3) vs LATE (Last 3 Sessions):")
        print(f"  Score: {early_score:.1f} → {late_score:.1f} ({(late_score/early_score - 1)*100:+.1f}%)")
        print(f"  Efficiency: {early_eff:.1%} → {late_eff:.1%} ({(late_eff - early_eff)*100:+.1f}pp)")
        print(f"  Avg Multiplier: {early_mult:.1f} → {late_mult:.1f} ({late_mult - early_mult:+.1f})")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description='Analyze 6-digit sequence AR memory game (modular version)'
    )

    parser.add_argument(
        '-p', '--participant',
        default='FAR6',
        help='Participant ID (default: FAR6)'
    )

    parser.add_argument(
        '-s', '--session',
        help='Session ID (e.g., I1). If not specified, analyzes all sessions.'
    )

    parser.add_argument(
        '--progression',
        action='store_true',
        help='Analyze progression across sessions'
    )

    args = parser.parse_args()

    try:
        if args.progression or not args.session:
            analyze_progression(args.participant)
        else:
            analyze_session(args.participant, args.session)

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()