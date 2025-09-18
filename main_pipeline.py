#!/usr/bin/env python3
"""
Main analysis pipeline for Magic Leap behavioral data.
Phase 1: Working Memory, Uncertainty Detection, and Path Efficiency.
"""

import sys
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
import json
from datetime import datetime

# Add modules to path
sys.path.append(str(Path(__file__).parent))

from core.data_loader import DataLoader
from core.event_processor import EventProcessor
from metrics.working_memory import WorkingMemoryAnalyzer
from metrics.uncertainty import UncertaintyDetector
from metrics.path_efficiency import PathEfficiencyCalculator
from config.constants import OUTPUT_PATH


class BehavioralAnalysisPipeline:
    """Main pipeline for behavioral analysis."""

    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize analysis pipeline.

        Args:
            base_path: Base directory containing participant data
        """
        self.data_loader = DataLoader(base_path)
        self.results = {}

    def analyze_participant_session(self, participant: str, session: str) -> Dict:
        """
        Run complete analysis for a single session.

        Args:
            participant: Participant ID (e.g., 'FAR6')
            session: Session ID (e.g., 'I1')

        Returns:
            Dictionary with all analysis results
        """
        print(f"\n{'='*60}")
        print(f"Analyzing {participant} - Session {session}")
        print('='*60)

        # Load data
        print("Loading data...")
        events_df, continuous_df = self.data_loader.load_session_data(participant, session)

        if len(events_df) == 0:
            print("No event data found!")
            return {}

        print(f"  ✓ Loaded {len(events_df):,} events")
        print(f"  ✓ Loaded {len(continuous_df):,} continuous samples")

        results = {
            'participant': participant,
            'session': session,
            'timestamp': datetime.now().isoformat(),
            'data_summary': {
                'num_events': len(events_df),
                'num_continuous': len(continuous_df),
                'duration_seconds': events_df['RelativeTime'].max() if len(events_df) > 0 else 0
            }
        }

        # Process events
        print("\nProcessing events...")
        event_processor = EventProcessor(events_df)
        results['event_summary'] = self._analyze_events(event_processor)

        # Analyze working memory
        print("\nAnalyzing working memory...")
        wm_analyzer = WorkingMemoryAnalyzer(events_df, continuous_df)
        results['working_memory'] = self._analyze_working_memory(wm_analyzer)

        # Detect uncertainty
        print("\nDetecting uncertainty patterns...")
        uncertainty_detector = UncertaintyDetector(events_df, continuous_df)
        results['uncertainty'] = self._analyze_uncertainty(uncertainty_detector)

        # Calculate path efficiency
        print("\nCalculating path efficiency...")
        if len(continuous_df) > 0:
            path_calculator = PathEfficiencyCalculator(continuous_df)
            results['path_efficiency'] = self._analyze_path_efficiency(path_calculator)
        else:
            results['path_efficiency'] = {}

        # Calculate composite scores
        print("\nCalculating composite metrics...")
        results['composite'] = self._calculate_composite_metrics(results)

        return results

    def analyze_participant_longitudinal(self, participant: str) -> Dict:
        """
        Analyze all sessions for a participant.

        Args:
            participant: Participant ID

        Returns:
            Dictionary with longitudinal analysis
        """
        print(f"\n{'='*60}")
        print(f"Longitudinal Analysis for {participant}")
        print('='*60)

        sessions = self.data_loader.get_sessions(participant)
        print(f"Found {len(sessions)} sessions: {', '.join(sessions)}")

        session_results = []
        for session in sessions:
            try:
                result = self.analyze_participant_session(participant, session)
                if result:
                    session_results.append(result)
            except Exception as e:
                print(f"Error analyzing {session}: {e}")
                continue

        if not session_results:
            return {}

        # Analyze trends across sessions
        longitudinal = {
            'participant': participant,
            'num_sessions': len(session_results),
            'sessions': session_results,
            'trends': self._analyze_trends(session_results)
        }

        return longitudinal

    def _analyze_events(self, processor: EventProcessor) -> Dict:
        """Analyze event patterns."""
        menu_presses = processor.get_menu_button_presses()
        trials = processor.get_trials()
        manipulations = processor.get_object_manipulations()

        return {
            'num_menu_checks': len(menu_presses),
            'num_trials': len(trials),
            'num_manipulations': len(manipulations),
            'success_rate': sum(t['success'] for t in trials) / len(trials) if trials else 0,
            'avg_trial_duration': np.mean([t['duration'] for t in trials]) if trials else 0,
            'menu_check_rate': len(menu_presses) / (processor.events['RelativeTime'].max() / 60) if len(menu_presses) > 0 else 0
        }

    def _analyze_working_memory(self, analyzer: WorkingMemoryAnalyzer) -> Dict:
        """Analyze working memory metrics."""
        memory_spans = analyzer.calculate_memory_spans()
        sequence_analysis = analyzer.analyze_sequence_positions()
        forgetting_curve = analyzer.calculate_forgetting_curve()
        chunking = analyzer.identify_chunking_patterns()

        return {
            'memory_spans': {
                'num_spans': len(memory_spans),
                'average_span': np.mean([s.span_length for s in memory_spans]) if memory_spans else 0,
                'max_span': max([s.span_length for s in memory_spans]) if memory_spans else 0,
                'span_variance': np.var([s.span_length for s in memory_spans]) if memory_spans else 0
            },
            'sequence_effects': sequence_analysis,
            'forgetting_curve': forgetting_curve,
            'chunking_patterns': chunking
        }

    def _analyze_uncertainty(self, detector: UncertaintyDetector) -> Dict:
        """Analyze uncertainty patterns."""
        uncertainty_windows = detector.detect_uncertainty_windows()
        triggers = detector.identify_uncertainty_triggers()

        return {
            'num_uncertainty_episodes': len(uncertainty_windows),
            'average_confidence': np.mean([u.confidence_level for u in uncertainty_windows]) if uncertainty_windows else 1.0,
            'cascade_detected': sum(u.cascade_detected for u in uncertainty_windows),
            'triggers': triggers
        }

    def _analyze_path_efficiency(self, calculator: PathEfficiencyCalculator) -> Dict:
        """Analyze path efficiency metrics."""
        global_efficiency = calculator.calculate_global_efficiency()
        strategies = calculator.identify_movement_strategies()
        learning_curve = calculator.calculate_learning_curve()

        return {
            'global_efficiency': global_efficiency,
            'movement_strategies': strategies,
            'learning_curve': learning_curve
        }

    def _calculate_composite_metrics(self, results: Dict) -> Dict:
        """Calculate composite behavioral metrics."""
        composite = {}

        # Cognitive load index (0-1, higher = more load)
        if 'working_memory' in results and 'event_summary' in results:
            memory_span = results['working_memory']['memory_spans'].get('average_span', 6)
            menu_rate = results['event_summary'].get('menu_check_rate', 0)

            cognitive_load = 1 - (memory_span / 6) * 0.5 + min(menu_rate / 10, 1) * 0.5
            composite['cognitive_load_index'] = cognitive_load

        # Performance efficiency score (0-1, higher = better)
        if 'event_summary' in results and 'path_efficiency' in results:
            success_rate = results['event_summary'].get('success_rate', 0)
            path_eff = results['path_efficiency'].get('global_efficiency', {}).get('combined_efficiency', 0.5)

            performance_score = success_rate * 0.6 + path_eff * 0.4
            composite['performance_efficiency'] = performance_score

        # Learning potential (0-1, higher = better learner)
        if 'path_efficiency' in results and 'working_memory' in results:
            learning_rate = results['path_efficiency'].get('learning_curve', {}).get('learning_rate', 0)
            chunking = results['working_memory'].get('chunking_patterns', {}).get('uses_chunking', False)

            learning_potential = max(0, min(1, learning_rate * 10)) * 0.7 + (0.3 if chunking else 0)
            composite['learning_potential'] = learning_potential

        return composite

    def _analyze_trends(self, session_results: List[Dict]) -> Dict:
        """Analyze trends across sessions."""
        if not session_results:
            return {}

        # Extract metrics across sessions
        success_rates = [r['event_summary'].get('success_rate', 0) for r in session_results]
        memory_spans = [r['working_memory']['memory_spans'].get('average_span', 0) for r in session_results]
        confidence_levels = [r['uncertainty'].get('average_confidence', 0) for r in session_results]

        # Calculate trends
        trends = {}

        if len(success_rates) > 1:
            x = np.arange(len(success_rates))
            z = np.polyfit(x, success_rates, 1)
            trends['success_rate_trend'] = z[0]

        if len(memory_spans) > 1:
            x = np.arange(len(memory_spans))
            z = np.polyfit(x, memory_spans, 1)
            trends['memory_span_trend'] = z[0]

        if len(confidence_levels) > 1:
            x = np.arange(len(confidence_levels))
            z = np.polyfit(x, confidence_levels, 1)
            trends['confidence_trend'] = z[0]

        return trends

    def save_results(self, results: Dict, filename: Optional[str] = None) -> None:
        """
        Save analysis results to file.

        Args:
            results: Analysis results dictionary
            filename: Output filename (auto-generated if None)
        """
        if filename is None:
            participant = results.get('participant', 'unknown')
            session = results.get('session', 'all')
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{participant}_{session}_{timestamp}_analysis.json"

        output_file = OUTPUT_PATH / filename

        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)

        print(f"\nResults saved to: {output_file}")


def main():
    """Main entry point for analysis."""
    print("""
    ╔══════════════════════════════════════════════════╗
    ║  Magic Leap Behavioral Analysis Pipeline v1.0   ║
    ║  Phase 1: Core Metrics Implementation           ║
    ╚══════════════════════════════════════════════════╝
    """)

    # Initialize pipeline
    pipeline = BehavioralAnalysisPipeline()

    # Get available participants
    participants = pipeline.data_loader.get_participants()
    print(f"\nAvailable participants: {', '.join(participants)}")

    # Example: Analyze FAR6 Session I1
    if 'FAR6' in participants:
        results = pipeline.analyze_participant_session('FAR6', 'I1')

        # Print summary
        if results:
            print("\n" + "="*60)
            print("ANALYSIS SUMMARY")
            print("="*60)

            print(f"\n📊 Data Summary:")
            print(f"  • Events: {results['data_summary']['num_events']:,}")
            print(f"  • Duration: {results['data_summary']['duration_seconds']/60:.1f} minutes")

            print(f"\n🧠 Working Memory:")
            wm = results['working_memory']['memory_spans']
            print(f"  • Average span: {wm['average_span']:.1f} items")
            print(f"  • Max span: {wm['max_span']} items")

            print(f"\n❓ Uncertainty:")
            unc = results['uncertainty']
            print(f"  • Episodes: {unc['num_uncertainty_episodes']}")
            print(f"  • Avg confidence: {unc['average_confidence']:.1%}")

            print(f"\n📈 Performance:")
            perf = results['event_summary']
            print(f"  • Success rate: {perf['success_rate']:.1%}")
            print(f"  • Menu check rate: {perf['menu_check_rate']:.1f}/min")

            if 'composite' in results:
                print(f"\n🎯 Composite Scores:")
                comp = results['composite']
                if 'cognitive_load_index' in comp:
                    print(f"  • Cognitive load: {comp['cognitive_load_index']:.2f}")
                if 'performance_efficiency' in comp:
                    print(f"  • Performance efficiency: {comp['performance_efficiency']:.2f}")
                if 'learning_potential' in comp:
                    print(f"  • Learning potential: {comp['learning_potential']:.2f}")

            # Save results
            pipeline.save_results(results)


if __name__ == "__main__":
    main()