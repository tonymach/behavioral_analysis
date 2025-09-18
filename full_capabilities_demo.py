#!/usr/bin/env python3
"""
Full Capabilities Demo for Magic Leap Analyzer
Demonstrates ALL features of the analysis framework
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

# Set style for better plots
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette('husl')

def print_section(title):
    """Print formatted section header"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)

def main():
    print_section("MAGIC LEAP ANALYZER - FULL CAPABILITIES DEMO")

    # Initialize
    base_path = "/Users/anthonymachula/Documents/Flight"
    parser = MagicLeapDataParser(base_path)

    # Use FAR6 as primary example
    PARTICIPANT = 'FAR6'
    SESSION = 'I1'

    print(f"\nAnalyzing {PARTICIPANT} - Session {SESSION}")
    print("This will demonstrate all 10 major capabilities:\n")

    # ============================================================
    # CAPABILITY 1: Event Data Loading and Parsing
    # ============================================================
    print_section("1. EVENT DATA LOADING & PARSING")

    events_df = parser.load_session_events(PARTICIPANT, SESSION)
    print(f"✓ Loaded {len(events_df):,} events")
    print(f"✓ Duration: {events_df['RelativeTime'].iloc[-1]:.1f} seconds")
    print(f"✓ Event types: {events_df['Type'].nunique()} unique types")

    # Show event distribution with proper names
    event_dist = events_df['Type'].value_counts().head(10)
    print("\nEvent Distribution (Top 10):")
    for event_type, count in event_dist.items():
        percentage = (count / len(events_df)) * 100
        # Handle both EventType enum and raw integers
        if hasattr(event_type, 'name'):
            name = event_type.name
        elif isinstance(event_type, int) and event_type in EventType._value2member_map_:
            name = EventType(event_type).name
        else:
            name = f"Type_{event_type}"
        print(f"  {name:25s}: {count:7,} ({percentage:5.1f}%)")

    # ============================================================
    # CAPABILITY 2: Continuous Metrics Extraction
    # ============================================================
    print_section("2. CONTINUOUS METRICS EXTRACTION")

    continuous_df = parser.extract_continuous_metrics(events_df)
    print(f"✓ Extracted {len(continuous_df):,} continuous samples")
    print(f"✓ Sampling rate: {len(continuous_df) / events_df['RelativeTime'].iloc[-1]:.1f} Hz")

    # List available metrics
    print("\nAvailable continuous metrics:")
    metric_groups = {
        'Head Tracking': ['HMD_X', 'HMD_Y', 'HMD_Z'],
        'Controller': ['Controller_X', 'Controller_Y', 'Controller_Z', 'Trigger'],
        'Eye Tracking': ['Gaze_X', 'Gaze_Y', 'Gaze_Z', 'PupilLeft', 'PupilRight']
    }

    for group, metrics in metric_groups.items():
        available = [m for m in metrics if m in continuous_df.columns]
        if available:
            print(f"  {group}: {', '.join(available)}")

    # Basic statistics
    print("\nMovement Statistics:")
    if 'HMD_Y' in continuous_df.columns:
        print(f"  Head height - Mean: {continuous_df['HMD_Y'].mean():.3f}m, "
              f"Std: {continuous_df['HMD_Y'].std():.3f}m")

    if all(col in continuous_df.columns for col in ['Controller_X', 'Controller_Y', 'Controller_Z']):
        # Calculate total distance
        positions = continuous_df[['Controller_X', 'Controller_Y', 'Controller_Z']].values
        distances = np.sqrt(np.sum(np.diff(positions, axis=0)**2, axis=1))
        total_distance = np.nansum(distances)
        print(f"  Controller total distance: {total_distance:.1f}m")

    # ============================================================
    # CAPABILITY 3: Event-Aligned Analysis
    # ============================================================
    print_section("3. EVENT-ALIGNED ANALYSIS")

    if len(continuous_df) > 0:
        analyzer = EventAlignedAnalyzer(events_df, continuous_df)

        # Analyze response to task updates
        window = TimeWindow(pre=2.0, post=5.0)

        # Extract windows around different event types
        event_types_to_analyze = [
            (EventType.TASK_UPDATE, "Task Update"),
            (EventType.CORRECT_PLACEMENT, "Correct Placement"),
            (EventType.OBJECT_MOVE_START, "Object Grab")
        ]

        for event_type, event_name in event_types_to_analyze:
            event_count = len(events_df[events_df['Type'] == event_type])
            if event_count > 0:
                windows = analyzer.extract_event_windows(event_type, window)
                print(f"\n{event_name}:")
                print(f"  Events found: {event_count}")
                print(f"  Windows extracted: {len(windows)}")

                # Compute event-related average for head movement
                if 'HMD_Y' in continuous_df.columns and len(windows) > 0:
                    time_grid, mean, sem = analyzer.compute_event_related_average(
                        event_type, window, 'HMD_Y'
                    )
                    if len(mean) > 0:
                        # Find peak response
                        baseline = mean[:int(len(mean) * window.pre / window.total)].mean()
                        peak_idx = np.argmax(np.abs(mean - baseline))
                        peak_time = time_grid[peak_idx]
                        peak_value = mean[peak_idx] - baseline
                        print(f"  Peak response: {peak_value*1000:.1f}mm at {peak_time:.2f}s")

    # ============================================================
    # CAPABILITY 4: Behavioral State Detection
    # ============================================================
    print_section("4. BEHAVIORAL STATE DETECTION")

    if len(continuous_df) > 0:
        state_detector = BehavioralStateDetector(continuous_df)
        states = state_detector.detect_states()

        # State distribution
        state_counts = states.value_counts()
        print("\nBehavioral State Distribution:")
        for state_val, count in state_counts.items():
            state_name = [k for k, v in BehavioralStateDetector.STATES.items() if v == state_val][0]
            percentage = (count / len(states)) * 100
            duration = (count / analyzer.sample_rate) if 'analyzer' in locals() else count * 0.017
            print(f"  {state_name:15s}: {percentage:5.1f}% ({duration:.1f}s)")

        # State transitions
        transitions = state_detector.compute_state_transitions()
        print("\nTop State Transitions (probability):")

        # Find top transitions
        transition_list = []
        for from_state in transitions.index:
            for to_state in transitions.columns:
                prob = transitions.loc[from_state, to_state]
                if prob > 0 and from_state != to_state:
                    transition_list.append((from_state, to_state, prob))

        transition_list.sort(key=lambda x: x[2], reverse=True)
        for from_state, to_state, prob in transition_list[:5]:
            print(f"  {from_state:12s} → {to_state:12s}: {prob:.1%}")

    # ============================================================
    # CAPABILITY 5: Multi-Scale Temporal Analysis
    # ============================================================
    print_section("5. MULTI-SCALE TEMPORAL ANALYSIS")

    if len(continuous_df) > 0 and 'HMD_Y' in continuous_df.columns:
        multi_scale = MultiScaleAnalyzer(continuous_df)

        print("\nAnalyzing head movement at different temporal scales:")
        for scale_name in ['micro', 'meso', 'macro']:
            result = multi_scale.analyze_scale(scale_name, 'HMD_Y')
            if result:
                print(f"\n{scale_name.upper()} Scale ({multi_scale.scales[scale_name][0]}-{multi_scale.scales[scale_name][1]}s):")
                if result['dominant_periods']:
                    print(f"  Dominant periods: {[f'{p:.2f}s' for p in result['dominant_periods'][:3]]}")
                print(f"  Mean power: {result['mean_power']:.2e}")
                print(f"  Peak power: {result['peak_power']:.2e}")

    # ============================================================
    # CAPABILITY 6: Performance Metrics Extraction
    # ============================================================
    print_section("6. PERFORMANCE METRICS")

    # Task performance
    correct = events_df[events_df['Type'] == EventType.CORRECT_PLACEMENT]
    incorrect = events_df[events_df['Type'] == EventType.INCORRECT_PLACEMENT]

    print(f"\nTask Performance:")
    print(f"  Correct placements: {len(correct)}")
    print(f"  Incorrect placements: {len(incorrect)}")
    print(f"  Success rate: {len(correct)/(len(correct)+len(incorrect)):.1%}")

    # Reaction times (time from task update to first object grab)
    task_updates = events_df[events_df['Type'] == EventType.TASK_UPDATE]['RelativeTime'].values
    object_starts = events_df[events_df['Type'] == EventType.OBJECT_MOVE_START]['RelativeTime'].values

    reaction_times = []
    for task_time in task_updates:
        next_grabs = object_starts[object_starts > task_time]
        if len(next_grabs) > 0:
            reaction_times.append(next_grabs[0] - task_time)

    if reaction_times:
        print(f"\nReaction Times:")
        print(f"  Mean: {np.mean(reaction_times):.2f}s")
        print(f"  Median: {np.median(reaction_times):.2f}s")
        print(f"  Std: {np.std(reaction_times):.2f}s")

    # Movement efficiency (distance per correct placement)
    if 'total_distance' in locals() and len(correct) > 0:
        efficiency = total_distance / len(correct)
        print(f"\nMovement Efficiency:")
        print(f"  Distance per success: {efficiency:.2f}m")

    # ============================================================
    # CAPABILITY 7: Longitudinal Analysis
    # ============================================================
    print_section("7. LONGITUDINAL TRACKING")

    tracker = LongitudinalTracker(base_path)

    # Analyze this participant across sessions
    participant_metrics = tracker.analyze_participant(PARTICIPANT)

    if len(participant_metrics) > 0:
        print(f"\n{PARTICIPANT} Session Progression:")
        print(f"  Sessions analyzed: {len(participant_metrics)}")
        print(f"  Success rate range: {participant_metrics['SuccessRate'].min():.1%} - "
              f"{participant_metrics['SuccessRate'].max():.1%}")

        # Check for learning (correlation between session number and success rate)
        if len(participant_metrics) > 2:
            corr, p_value = stats.spearmanr(participant_metrics['Session'],
                                           participant_metrics['SuccessRate'])
            print(f"  Learning trend (correlation): {corr:.3f} (p={p_value:.3f})")

            if corr > 0.3 and p_value < 0.05:
                print(f"  ✓ Significant improvement detected!")
            elif corr < -0.3 and p_value < 0.05:
                print(f"  ⚠ Performance degradation detected")
            else:
                print(f"  ○ No significant trend")

    # ============================================================
    # CAPABILITY 8: Cross-Participant Comparison
    # ============================================================
    print_section("8. CROSS-PARTICIPANT ANALYSIS")

    # Compare multiple participants
    participants_to_compare = [p for p in ['FAR6', 'FAR7', 'FAR8']
                              if p in parser.participants][:3]

    if len(participants_to_compare) > 1:
        all_metrics = tracker.compare_participants(participants_to_compare)

        if len(all_metrics) > 0:
            summary = all_metrics.groupby('Participant').agg({
                'SuccessRate': ['mean', 'std'],
                'NumTasks': 'sum',
                'Duration': 'sum'
            }).round(3)

            print("\nParticipant Comparison:")
            print(summary)

            # Find best performer
            best_performer = all_metrics.groupby('Participant')['SuccessRate'].mean().idxmax()
            print(f"\nBest average performer: {best_performer}")

    # ============================================================
    # CAPABILITY 9: Advanced Visualizations
    # ============================================================
    print_section("9. VISUALIZATION SUITE")

    print("\nGenerating comprehensive visualization suite...")

    # Create multi-panel figure
    fig = plt.figure(figsize=(16, 12))

    # 1. Event Timeline
    ax1 = plt.subplot(3, 3, 1)
    event_types = events_df['Type'].value_counts().head(5).index
    for i, event_type in enumerate(event_types):
        event_times = events_df[events_df['Type'] == event_type]['RelativeTime'].values
        y_pos = [i] * len(event_times)
        ax1.scatter(event_times[::10], y_pos[::10], alpha=0.5, s=1, label=event_type.name[:15])
    ax1.set_xlabel('Time (s)')
    ax1.set_ylabel('Event Type')
    ax1.set_title('Event Timeline')
    ax1.legend(fontsize=6)

    # 2. Continuous Metrics
    if len(continuous_df) > 0 and 'HMD_Y' in continuous_df.columns:
        ax2 = plt.subplot(3, 3, 2)
        ax2.plot(continuous_df['RelativeTime'][::100],
                continuous_df['HMD_Y'][::100], linewidth=0.5)
        ax2.set_xlabel('Time (s)')
        ax2.set_ylabel('Head Height (m)')
        ax2.set_title('Head Movement')

    # 3. State Distribution
    if 'states' in locals():
        ax3 = plt.subplot(3, 3, 3)
        state_counts.plot(kind='bar', ax=ax3)
        ax3.set_xlabel('State')
        ax3.set_ylabel('Count')
        ax3.set_title('Behavioral States')

    # 4. Event-Related Average
    if 'time_grid' in locals() and 'mean' in locals() and len(mean) > 0:
        ax4 = plt.subplot(3, 3, 4)
        ax4.plot(time_grid, mean, 'b-', linewidth=2)
        ax4.fill_between(time_grid, mean - sem, mean + sem, alpha=0.3)
        ax4.axvline(x=0, color='red', linestyle='--', alpha=0.5)
        ax4.set_xlabel('Time from Event (s)')
        ax4.set_ylabel('Head Height (m)')
        ax4.set_title('Event-Related Average')

    # 5. State Transitions
    if 'transitions' in locals():
        ax5 = plt.subplot(3, 3, 5)
        sns.heatmap(transitions, annot=True, fmt='.2f', cmap='YlOrRd',
                   cbar=False, ax=ax5, square=True, vmin=0, vmax=1)
        ax5.set_title('State Transitions')

    # 6. Longitudinal Progress
    if len(participant_metrics) > 0:
        ax6 = plt.subplot(3, 3, 6)
        ax6.plot(participant_metrics['Session'],
                participant_metrics['SuccessRate'], 'o-')
        ax6.set_xlabel('Session')
        ax6.set_ylabel('Success Rate')
        ax6.set_title('Learning Curve')
        ax6.grid(True, alpha=0.3)

    # 7. Performance Distribution
    ax7 = plt.subplot(3, 3, 7)
    performance_data = [len(correct), len(incorrect)]
    ax7.pie(performance_data, labels=['Correct', 'Incorrect'],
           autopct='%1.1f%%', startangle=90)
    ax7.set_title('Task Outcomes')

    # 8. Reaction Time Distribution
    if reaction_times:
        ax8 = plt.subplot(3, 3, 8)
        ax8.hist(reaction_times, bins=20, alpha=0.7, edgecolor='black')
        ax8.axvline(np.median(reaction_times), color='red',
                   linestyle='--', label=f'Median: {np.median(reaction_times):.2f}s')
        ax8.set_xlabel('Reaction Time (s)')
        ax8.set_ylabel('Count')
        ax8.set_title('Reaction Times')
        ax8.legend()

    # 9. Movement Patterns
    if all(col in continuous_df.columns for col in ['Controller_X', 'Controller_Z']):
        ax9 = plt.subplot(3, 3, 9)
        # Sample data to avoid overplotting
        sample = continuous_df[::100]
        ax9.scatter(sample['Controller_X'], sample['Controller_Z'],
                   c=sample['RelativeTime'], cmap='viridis', s=1, alpha=0.5)
        ax9.set_xlabel('X Position (m)')
        ax9.set_ylabel('Z Position (m)')
        ax9.set_title('Controller Movement Pattern')
        ax9.axis('equal')

    plt.suptitle(f'Magic Leap Analysis - {PARTICIPANT} Session {SESSION}', fontsize=14)
    plt.tight_layout()

    output_file = 'behavioral_analysis/full_capabilities_demo.png'
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"✓ Saved comprehensive visualization to {output_file}")
    plt.close()

    # ============================================================
    # CAPABILITY 10: Statistical Analysis Pipeline
    # ============================================================
    print_section("10. STATISTICAL ANALYSIS")

    # Normality tests
    if 'HMD_Y' in continuous_df.columns:
        print("\nDistribution Analysis (Head Height):")
        _, p_normal = stats.normaltest(continuous_df['HMD_Y'].dropna())
        print(f"  Normality test p-value: {p_normal:.4f}")
        print(f"  Distribution: {'Normal' if p_normal > 0.05 else 'Non-normal'}")
        print(f"  Skewness: {stats.skew(continuous_df['HMD_Y'].dropna()):.3f}")
        print(f"  Kurtosis: {stats.kurtosis(continuous_df['HMD_Y'].dropna()):.3f}")

    # Autocorrelation (checking for patterns)
    if len(continuous_df) > 100:
        print("\nTemporal Dependencies:")
        # Simple lag-1 autocorrelation
        if 'HMD_Y' in continuous_df.columns:
            clean_data = continuous_df['HMD_Y'].dropna()
            if len(clean_data) > 1:
                autocorr = np.corrcoef(clean_data[:-1], clean_data[1:])[0, 1]
                print(f"  Lag-1 autocorrelation: {autocorr:.3f}")
                print(f"  Interpretation: {'Strong' if abs(autocorr) > 0.7 else 'Moderate' if abs(autocorr) > 0.3 else 'Weak'} temporal dependency")

    # ============================================================
    # SUMMARY
    # ============================================================
    print_section("ANALYSIS COMPLETE")

    print(f"""
Summary of {PARTICIPANT} Session {SESSION}:

  ✓ {len(events_df):,} events processed
  ✓ {len(continuous_df):,} continuous samples analyzed
  ✓ {len(correct) + len(incorrect)} tasks completed
  ✓ {len(participant_metrics)} sessions tracked longitudinally
  ✓ 10 analysis capabilities demonstrated

Key Findings:
  • Success Rate: {len(correct)/(len(correct)+len(incorrect)):.1%}
  • Session Duration: {events_df['RelativeTime'].iloc[-1]/60:.1f} minutes
  • Active Time: {(continuous_df['Trigger'] > 0.5).sum()/len(continuous_df):.1%}
  • Primary State: {[k for k, v in BehavioralStateDetector.STATES.items() if v == states.mode()[0]][0] if 'states' in locals() else 'N/A'}

Output Files:
  • full_capabilities_demo.png - Comprehensive visualization
  • Demonstrates all major analysis features
""")

if __name__ == "__main__":
    main()