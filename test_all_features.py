#!/usr/bin/env python3
"""
Test ALL features of Magic Leap Analyzer
Shows which capabilities are being used and which aren't
"""

import sys
sys.path.append('/Users/anthonymachula/Documents/Flight/behavioral_analysis')

from magic_leap_analyzer import *
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import warnings
warnings.filterwarnings('ignore')

plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette('husl')

def test_feature(feature_name, test_func):
    """Test a feature and report result"""
    try:
        result = test_func()
        status = "✓ WORKING" if result else "○ NO DATA"
        print(f"  {status:12s} | {feature_name}")
        return result
    except Exception as e:
        print(f"  ✗ ERROR      | {feature_name}: {str(e)[:50]}")
        return False

def main():
    print("\n" + "="*70)
    print(" MAGIC LEAP ANALYZER - FEATURE CAPABILITY TEST")
    print("="*70 + "\n")

    # Initialize
    base_path = "/Users/anthonymachula/Documents/Flight"
    parser = MagicLeapDataParser(base_path)
    PARTICIPANT = 'FAR6'
    SESSION = 'I1'

    print(f"Testing with: {PARTICIPANT}/{SESSION}\n")

    # Load data once
    events_df = parser.load_session_events(PARTICIPANT, SESSION)
    continuous_df = parser.extract_continuous_metrics(events_df)

    print(f"Data loaded: {len(events_df):,} events, {len(continuous_df):,} continuous samples\n")

    # ============================================================
    print("CORE FEATURES:")
    print("-" * 50)

    # 1. Event Loading
    def test_event_loading():
        return len(events_df) > 0
    test_feature("Event Data Loading", test_event_loading)

    # 2. Continuous Metrics
    def test_continuous():
        return len(continuous_df) > 0
    test_feature("Continuous Metrics Extraction", test_continuous)

    # 3. Event-Aligned Analysis
    def test_event_aligned():
        if len(continuous_df) == 0:
            return False
        analyzer = EventAlignedAnalyzer(events_df, continuous_df)
        window = TimeWindow(pre=1.0, post=2.0)
        windows = analyzer.extract_event_windows(EventType.OBJECT_MOVE_START, window)
        return len(windows) > 0
    test_feature("Event-Aligned Windows", test_event_aligned)

    # 4. Event-Related Averages
    def test_era():
        if len(continuous_df) == 0 or 'HMD_Y' not in continuous_df.columns:
            return False
        analyzer = EventAlignedAnalyzer(events_df, continuous_df)
        window = TimeWindow(pre=1.0, post=2.0)
        time_grid, mean, sem = analyzer.compute_event_related_average(
            EventType.OBJECT_MOVE_START, window, 'HMD_Y')
        return len(mean) > 0
    test_feature("Event-Related Averages", test_era)

    # 5. State Detection
    def test_states():
        if len(continuous_df) == 0:
            return False
        detector = BehavioralStateDetector(continuous_df)
        states = detector.detect_states()
        return len(states) > 0 and states.nunique() > 1
    test_feature("Behavioral State Detection", test_states)

    # 6. State Transitions
    def test_transitions():
        if len(continuous_df) == 0:
            return False
        detector = BehavioralStateDetector(continuous_df)
        states = detector.detect_states()
        transitions = detector.compute_state_transitions()
        return transitions.sum().sum() > 0
    test_feature("State Transition Matrix", test_transitions)

    # 7. Multi-Scale Analysis
    def test_multiscale():
        if len(continuous_df) == 0 or 'HMD_Y' not in continuous_df.columns:
            return False
        analyzer = MultiScaleAnalyzer(continuous_df)
        result = analyzer.analyze_scale('meso', 'HMD_Y')
        return bool(result)
    test_feature("Multi-Scale Temporal Analysis", test_multiscale)

    # 8. Longitudinal Tracking
    def test_longitudinal():
        tracker = LongitudinalTracker(base_path)
        metrics = tracker.analyze_participant(PARTICIPANT)
        return len(metrics) > 0
    test_feature("Longitudinal Session Tracking", test_longitudinal)

    # 9. Cross-Participant
    def test_cross_participant():
        tracker = LongitudinalTracker(base_path)
        participants = [p for p in ['FAR6', 'FAR7'] if p in parser.participants]
        if len(participants) < 2:
            return False
        metrics = tracker.compare_participants(participants)
        return len(metrics) > 0
    test_feature("Cross-Participant Comparison", test_cross_participant)

    # ============================================================
    print("\nVISUALIZATION FEATURES:")
    print("-" * 50)

    # 10. Event Timeline Plot
    def test_timeline_plot():
        fig = TimeSeriesVisualizer.plot_event_timeline(events_df, figsize=(10, 6))
        plt.close(fig)
        return True
    test_feature("Event Timeline Visualization", test_timeline_plot)

    # 11. Event-Related Average Plot
    def test_era_plot():
        if len(continuous_df) == 0 or 'HMD_Y' not in continuous_df.columns:
            return False
        analyzer = EventAlignedAnalyzer(events_df, continuous_df)
        window = TimeWindow(pre=1.0, post=2.0)
        time_grid, mean, sem = analyzer.compute_event_related_average(
            EventType.OBJECT_MOVE_START, window, 'HMD_Y')
        if len(mean) == 0:
            return False
        fig = TimeSeriesVisualizer.plot_event_related_average(
            time_grid, mean, sem, 'Object Move', 'HMD_Y')
        plt.close(fig)
        return True
    test_feature("Event-Related Average Plot", test_era_plot)

    # 12. State Transition Heatmap
    def test_transition_plot():
        if len(continuous_df) == 0:
            return False
        detector = BehavioralStateDetector(continuous_df)
        states = detector.detect_states()
        transitions = detector.compute_state_transitions()
        fig = TimeSeriesVisualizer.plot_state_transitions(transitions)
        plt.close(fig)
        return True
    test_feature("State Transition Heatmap", test_transition_plot)

    # 13. Longitudinal Progression
    def test_longitudinal_plot():
        tracker = LongitudinalTracker(base_path)
        participants = [p for p in ['FAR6', 'FAR7'] if p in parser.participants]
        if len(participants) < 1:
            return False
        metrics = tracker.compare_participants(participants)
        if len(metrics) == 0:
            return False
        fig = TimeSeriesVisualizer.plot_longitudinal_progression(metrics)
        return True
    test_feature("Longitudinal Progression Plot", test_longitudinal_plot)

    # ============================================================
    print("\nADVANCED ANALYTICS:")
    print("-" * 50)

    # 14. Performance Metrics
    def test_performance():
        correct = len(events_df[events_df['Type'] == EventType.CORRECT_PLACEMENT])
        incorrect = len(events_df[events_df['Type'] == EventType.INCORRECT_PLACEMENT])
        return (correct + incorrect) > 0
    test_feature("Performance Metrics Extraction", test_performance)

    # 15. Reaction Time Analysis
    def test_reaction_times():
        task_updates = events_df[events_df['Type'] == EventType.TASK_UPDATE]['RelativeTime'].values
        object_starts = events_df[events_df['Type'] == EventType.OBJECT_MOVE_START]['RelativeTime'].values
        if len(task_updates) == 0 or len(object_starts) == 0:
            return False
        reaction_times = []
        for task_time in task_updates:
            next_grabs = object_starts[object_starts > task_time]
            if len(next_grabs) > 0:
                reaction_times.append(next_grabs[0] - task_time)
        return len(reaction_times) > 0
    test_feature("Reaction Time Calculation", test_reaction_times)

    # 16. Movement Efficiency
    def test_movement_efficiency():
        if not all(col in continuous_df.columns for col in ['Controller_X', 'Controller_Y', 'Controller_Z']):
            return False
        positions = continuous_df[['Controller_X', 'Controller_Y', 'Controller_Z']].values
        distances = np.sqrt(np.sum(np.diff(positions, axis=0)**2, axis=1))
        total_distance = np.nansum(distances)
        return total_distance > 0
    test_feature("Movement Efficiency Analysis", test_movement_efficiency)

    # 17. Spectral Analysis
    def test_spectral():
        if len(continuous_df) < 100 or 'HMD_Y' not in continuous_df.columns:
            return False
        analyzer = MultiScaleAnalyzer(continuous_df)
        results = []
        for scale in ['micro', 'meso', 'macro']:
            result = analyzer.analyze_scale(scale, 'HMD_Y')
            if result and result.get('dominant_frequencies'):
                results.append(result)
        return len(results) > 0
    test_feature("Spectral/Frequency Analysis", test_spectral)

    # 18. Statistical Tests
    def test_statistics():
        if 'HMD_Y' not in continuous_df.columns:
            return False
        data = continuous_df['HMD_Y'].dropna()
        if len(data) < 10:
            return False
        # Test normality
        _, p_value = stats.normaltest(data)
        # Test autocorrelation
        if len(data) > 1:
            autocorr = np.corrcoef(data[:-1], data[1:])[0, 1]
            return not np.isnan(autocorr)
        return True
    test_feature("Statistical Testing Suite", test_statistics)

    # 19. Learning Trend Analysis
    def test_learning():
        tracker = LongitudinalTracker(base_path)
        metrics = tracker.analyze_participant(PARTICIPANT)
        if len(metrics) < 3:
            return False
        corr, p_value = stats.spearmanr(metrics['Session'], metrics['SuccessRate'])
        return not np.isnan(corr)
    test_feature("Learning Trend Analysis", test_learning)

    # 20. Eye Tracking Integration
    def test_eye_tracking():
        eye_cols = ['Gaze_X', 'Gaze_Y', 'Gaze_Z', 'PupilLeft', 'PupilRight']
        available = [col for col in eye_cols if col in continuous_df.columns]
        return len(available) > 0
    test_feature("Eye Tracking Data", test_eye_tracking)

    # ============================================================
    print("\n" + "="*70)
    print(" FEATURE SUMMARY")
    print("="*70)

    # Count features
    total_features = 20
    # Note: We can't easily count working features without running all tests twice

    print(f"""
Key Capabilities Tested:
  • Core Analysis: Event loading, continuous metrics, alignment
  • State Analysis: Behavioral states, transitions
  • Temporal: Multi-scale analysis, spectral decomposition
  • Longitudinal: Session tracking, learning curves
  • Performance: Metrics, reaction times, efficiency
  • Visualization: Multiple plot types available
  • Statistics: Normality, autocorrelation, trends

Data Summary for {PARTICIPANT}/{SESSION}:
  • Events: {len(events_df):,}
  • Duration: {events_df['RelativeTime'].iloc[-1]/60:.1f} minutes
  • Sample Rate: {len(continuous_df)/events_df['RelativeTime'].iloc[-1]:.1f} Hz
  • Event Types: {events_df['Type'].nunique()}

Recommendations:
  ✓ Use event-aligned analysis for task responses
  ✓ Use state detection for behavioral segmentation
  ✓ Use longitudinal tracking for learning assessment
  ✓ Use multi-scale for tremor/fatigue detection
""")

if __name__ == "__main__":
    main()