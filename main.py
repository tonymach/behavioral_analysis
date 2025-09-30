#!/usr/bin/env python3
"""
Main entry point for 6-digit sequence AR memory game analysis.
Provides CLI interface for all analysis modules.
"""

import argparse
import sys
from pathlib import Path
from typing import Optional, List
import json

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.data_loader import DataLoader
from core.event_processor import EventProcessor
from core.sequence_tracker import SequenceTracker
from metrics.scoring_analysis import ScoringAnalyzer
from metrics.learning_curves import LearningCurveAnalyzer
from metrics.control_adaptation import ControlAdaptationAnalyzer
from metrics.working_memory import WorkingMemoryAnalyzer
from metrics.error_recovery import ErrorRecoveryAnalyzer
from metrics.station_analysis import StationAnalyzer


def analyze_participant(participant: str, session: str, analyses: List[str] = None):
    """
    Run analyses for a specific participant and session.

    Args:
        participant: Participant ID (e.g., 'FAR6')
        session: Session ID (e.g., 'I1')
        analyses: List of analyses to run (default: all)

    Returns:
        Dictionary of analysis results
    """
    print(f"\n{'='*60}")
    print(f"Analyzing {participant} - {session}")
    print(f"{'='*60}")

    # Load data
    loader = DataLoader()
    events_df = loader.load_events(participant, session)

    if events_df.empty:
        print(f"No data found for {participant}/{session}")
        return {}

    print(f"Loaded {len(events_df)} events")

    # Process events
    processor = EventProcessor(events_df)
    sequences = processor.get_sequences()

    if not sequences:
        print("No sequences found in data")
        return {}

    print(f"Found {len(sequences)} sequences")

    results = {}

    # Available analyses
    available_analyses = {
        'scoring': run_scoring_analysis,
        'learning': run_learning_analysis,
        'control': run_control_analysis,
        'memory': run_memory_analysis,
        'errors': run_error_analysis,
        'stations': run_station_analysis,
        'summary': run_summary_analysis
    }

    # Run requested analyses
    if analyses is None:
        analyses = ['summary']  # Default to summary only

    for analysis in analyses:
        if analysis == 'all':
            # Run all analyses
            for name, func in available_analyses.items():
                print(f"\n--- Running {name} analysis ---")
                results[name] = func(sequences, events_df)
        elif analysis in available_analyses:
            print(f"\n--- Running {analysis} analysis ---")
            results[analysis] = available_analyses[analysis](sequences, events_df)
        else:
            print(f"Unknown analysis: {analysis}")

    return results


def run_summary_analysis(sequences, events_df):
    """Quick summary of session performance."""
    if not sequences:
        return {}

    total_sequences = len(sequences)
    total_completions = sum(len(seq.completions) for seq in sequences)
    total_correct = sum(sum(1 for c in seq.completions if c.success) for seq in sequences)
    total_checks = sum(len(seq.check_times) for seq in sequences)

    # Score analysis
    total_score = sum(seq.total_score for seq in sequences)
    max_possible = total_sequences * 21
    efficiency = total_score / max_possible if max_possible > 0 else 0

    # Multiplier analysis
    max_multipliers = []
    for seq in sequences:
        if seq.multiplier_changes:
            max_mult = max(m.get('value', 1) for m in seq.multiplier_changes)
        else:
            max_mult = 1
        max_multipliers.append(max_mult)

    avg_max_multiplier = sum(max_multipliers) / len(max_multipliers) if max_multipliers else 0

    summary = {
        'total_sequences': total_sequences,
        'total_completions': total_completions,
        'total_correct': total_correct,
        'accuracy': total_correct / total_completions if total_completions > 0 else 0,
        'total_checks': total_checks,
        'checks_per_sequence': total_checks / total_sequences if total_sequences > 0 else 0,
        'total_score': total_score,
        'max_possible_score': max_possible,
        'scoring_efficiency': efficiency,
        'avg_max_multiplier': avg_max_multiplier,
        'session_duration_minutes': events_df['RelativeTime'].max() / 60 if not events_df.empty else 0
    }

    # Print summary
    print(f"Sequences: {summary['total_sequences']}")
    print(f"Completions: {summary['total_completions']} ({summary['total_correct']} correct)")
    print(f"Accuracy: {summary['accuracy']:.1%}")
    print(f"Score: {summary['total_score']}/{summary['max_possible_score']} ({summary['scoring_efficiency']:.1%})")
    print(f"Avg Max Multiplier: {summary['avg_max_multiplier']:.1f}")
    print(f"Checks per Sequence: {summary['checks_per_sequence']:.1f}")
    print(f"Duration: {summary['session_duration_minutes']:.1f} minutes")

    return summary


def run_scoring_analysis(sequences, events_df):
    """Detailed scoring analysis."""
    analyzer = ScoringAnalyzer(sequences)

    results = {
        'theoretical_max': analyzer.calculate_theoretical_max_score(),
        'actual_total': analyzer.calculate_actual_total_score(),
        'efficiency': analyzer.calculate_scoring_efficiency(),
        'multiplier_stats': analyzer.get_multiplier_statistics(),
        'scoring_strategy': analyzer.determine_scoring_strategy()
    }

    print(f"Scoring Efficiency: {results['efficiency']:.1%}")
    print(f"Strategy: {results['scoring_strategy'].strategy_type}")

    return results


def run_learning_analysis(sequences, events_df):
    """Learning curve analysis."""
    analyzer = LearningCurveAnalyzer([sequences])  # Wrap in list for single session

    metrics = analyzer.calculate_performance_metrics()
    curves = analyzer.generate_learning_curves()

    print(f"Performance improved by {curves.get('improvement_rate', 0):.1%}")

    return {
        'metrics': metrics,
        'curves': curves
    }


def run_control_analysis(sequences, events_df):
    """Control adaptation analysis."""
    analyzer = ControlAdaptationAnalyzer(sequences)

    adaptation = analyzer.measure_adaptation_rate()
    strategies = analyzer.identify_control_strategies()

    print(f"Control Adaptation Rate: {adaptation.get('adaptation_rate', 0):.1%}")

    return {
        'adaptation': adaptation,
        'strategies': strategies
    }


def run_memory_analysis(sequences, events_df):
    """Working memory analysis."""
    analyzer = WorkingMemoryAnalyzer(sequences)

    decay = analyzer.analyze_memory_decay()
    patterns = analyzer.analyze_checking_patterns()

    print(f"Memory Strategy: {patterns.get('primary_strategy', 'unknown')}")

    return {
        'decay': decay,
        'patterns': patterns
    }


def run_error_analysis(sequences, events_df):
    """Error recovery analysis."""
    analyzer = ErrorRecoveryAnalyzer(sequences)

    patterns = analyzer.identify_error_patterns()
    recovery = analyzer.analyze_recovery_strategies()

    print(f"Error Rate: {patterns.get('error_rate', 0):.1%}")

    return {
        'patterns': patterns,
        'recovery': recovery
    }


def run_station_analysis(sequences, events_df):
    """Per-station difficulty analysis."""
    analyzer = StationAnalyzer(sequences)

    difficulty = analyzer.calculate_station_difficulty()
    patterns = analyzer.identify_station_patterns()

    print(f"Hardest Station: {difficulty.get('hardest_station', 'unknown')}")

    return {
        'difficulty': difficulty,
        'patterns': patterns
    }


def analyze_progression(participant: str, sessions: List[str] = None):
    """
    Analyze progression across multiple sessions.

    Args:
        participant: Participant ID
        sessions: List of sessions (default: all available)
    """
    loader = DataLoader()

    if sessions is None:
        sessions = loader.get_sessions(participant)

    print(f"\n{'='*60}")
    print(f"Analyzing {participant} progression across {len(sessions)} sessions")
    print(f"{'='*60}")

    all_results = []

    for session in sessions:
        print(f"\n--- Session {session} ---")
        results = analyze_participant(participant, session, ['summary'])
        if results:
            results['session'] = session
            all_results.append(results)

    if not all_results:
        print("No valid sessions found")
        return

    # Analyze progression
    print(f"\n{'='*60}")
    print("PROGRESSION ANALYSIS")
    print(f"{'='*60}")

    # Extract metrics
    scores = [r['summary']['total_score'] for r in all_results if 'summary' in r]
    accuracies = [r['summary']['accuracy'] for r in all_results if 'summary' in r]
    multipliers = [r['summary']['avg_max_multiplier'] for r in all_results if 'summary' in r]

    if len(scores) >= 3:
        early_score = sum(scores[:3]) / 3
        late_score = sum(scores[-3:]) / 3
        print(f"\nScore: {early_score:.1f} → {late_score:.1f} ({(late_score/early_score - 1)*100:+.1f}%)")

        early_acc = sum(accuracies[:3]) / 3
        late_acc = sum(accuracies[-3:]) / 3
        print(f"Accuracy: {early_acc:.1%} → {late_acc:.1%} ({(late_acc - early_acc)*100:+.1f}pp)")

        early_mult = sum(multipliers[:3]) / 3
        late_mult = sum(multipliers[-3:]) / 3
        print(f"Max Multiplier: {early_mult:.1f} → {late_mult:.1f} ({(late_mult - early_mult):+.1f})")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Analyze 6-digit sequence AR memory game data'
    )

    parser.add_argument(
        '-p', '--participant',
        required=True,
        help='Participant ID (e.g., FAR6)'
    )

    parser.add_argument(
        '-s', '--session',
        help='Session ID (e.g., I1). If not specified, analyzes all sessions.'
    )

    parser.add_argument(
        '-a', '--analyses',
        nargs='+',
        choices=['all', 'summary', 'scoring', 'learning', 'control', 'memory', 'errors', 'stations'],
        default=['summary'],
        help='Analyses to run (default: summary)'
    )

    parser.add_argument(
        '--progression',
        action='store_true',
        help='Analyze progression across sessions'
    )

    parser.add_argument(
        '--save',
        help='Save results to JSON file'
    )

    args = parser.parse_args()

    try:
        if args.progression:
            # Analyze progression across sessions
            sessions = [args.session] if args.session else None
            analyze_progression(args.participant, sessions)
        elif args.session:
            # Analyze single session
            results = analyze_participant(args.participant, args.session, args.analyses)

            if args.save and results:
                with open(args.save, 'w') as f:
                    json.dump(results, f, indent=2, default=str)
                print(f"\nResults saved to {args.save}")
        else:
            # Analyze all sessions
            loader = DataLoader()
            sessions = loader.get_sessions(args.participant)

            for session in sessions:
                analyze_participant(args.participant, session, args.analyses)

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()