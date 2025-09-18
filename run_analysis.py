#!/usr/bin/env python3
"""
Quick analysis script for Magic Leap behavioral data
Run this directly to test the analysis pipeline
"""

import sys
import os
sys.path.append('/Users/anthonymachula/Documents/Flight/behavioral_analysis')

from magic_leap_analyzer import *
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

def main():
    print("=== Magic Leap Behavioral Data Analysis ===\n")

    # Initialize parser
    base_path = "/Users/anthonymachula/Documents/Flight"
    parser = MagicLeapDataParser(base_path)

    print(f"Found {len(parser.participants)} participants: {', '.join(parser.participants)}\n")

    # Check available sessions for each participant
    for participant in parser.participants:
        intervention_path = Path(base_path) / participant / "Intervention"
        if intervention_path.exists():
            sessions = sorted([s.name for s in intervention_path.glob("I*") if s.is_dir()])
            print(f"{participant}: {len(sessions)} sessions ({', '.join(sessions[:5])}{'...' if len(sessions) > 5 else ''})")

    print("\n" + "="*50 + "\n")

    # Analyze FAR6 if available
    if 'FAR6' in parser.participants:
        participant = 'FAR6'
        session = 'I1'

        print(f"Analyzing {participant} - Session {session}\n")

        # Load event data
        events_df = parser.load_session_events(participant, session)

        if len(events_df) > 0:
            print(f"✓ Loaded {len(events_df)} events")
            print(f"  Duration: {events_df['RelativeTime'].iloc[-1]:.1f} seconds")

            # Event type distribution
            event_counts = events_df['Type'].value_counts()
            print(f"\nTop 5 Event Types:")
            for event_type, count in event_counts.head(5).items():
                # Handle both EventType enum and int
                if hasattr(event_type, 'name'):
                    name = event_type.name
                else:
                    name = f"Type_{event_type}"
                print(f"  • {name:25s}: {count:6d}")

            # Extract continuous metrics
            continuous_df = parser.extract_continuous_metrics(events_df)
            print(f"\n✓ Extracted {len(continuous_df)} continuous samples")

            if len(continuous_df) > 1:
                # Estimate sample rate
                time_diffs = continuous_df['RelativeTime'].diff().dropna()
                sample_rate = 1.0 / time_diffs.median()
                print(f"  Sample rate: ~{sample_rate:.1f} Hz")

                # Basic movement statistics
                if 'HMD_Y' in continuous_df.columns:
                    head_range = continuous_df['HMD_Y'].max() - continuous_df['HMD_Y'].min()
                    print(f"  Head vertical range: {head_range:.3f} m")

                if 'Trigger' in continuous_df.columns:
                    trigger_active = (continuous_df['Trigger'] > 0.5).sum() / len(continuous_df)
                    print(f"  Trigger active: {trigger_active:.1%} of time")

            # Performance metrics
            correct = len(events_df[events_df['Type'] == EventType.CORRECT_PLACEMENT])
            incorrect = len(events_df[events_df['Type'] == EventType.INCORRECT_PLACEMENT])

            if (correct + incorrect) > 0:
                success_rate = correct / (correct + incorrect)
                print(f"\n✓ Performance Metrics:")
                print(f"  Correct placements: {correct}")
                print(f"  Incorrect placements: {incorrect}")
                print(f"  Success rate: {success_rate:.1%}")

            # Save a simple plot
            if len(continuous_df) > 0 and 'HMD_Y' in continuous_df.columns:
                print("\n✓ Creating visualization...")

                fig, axes = plt.subplots(2, 1, figsize=(12, 8))

                # Plot 1: Event timeline
                ax1 = axes[0]
                event_types = events_df['Type'].unique()[:10]  # Limit to 10 types for clarity
                colors = plt.cm.tab10(np.linspace(0, 1, len(event_types)))

                for i, event_type in enumerate(event_types):
                    event_times = events_df[events_df['Type'] == event_type]['RelativeTime'].values
                    y_pos = [i] * len(event_times)
                    # Handle both EventType enum and int
                    if hasattr(event_type, 'name'):
                        label = event_type.name[:20]
                    else:
                        label = f"Type_{event_type}"
                    ax1.scatter(event_times, y_pos, c=[colors[i]], label=label,
                               alpha=0.6, s=20)

                ax1.set_xlabel('Time (seconds)')
                ax1.set_ylabel('Event Type')
                ax1.set_title(f'Event Timeline - {participant} Session {session}')
                ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
                ax1.grid(True, alpha=0.3)

                # Plot 2: Head height over time
                ax2 = axes[1]
                ax2.plot(continuous_df['RelativeTime'], continuous_df['HMD_Y'],
                        linewidth=0.5, alpha=0.8, color='blue')
                ax2.set_xlabel('Time (seconds)')
                ax2.set_ylabel('Head Height (m)')
                ax2.set_title('Head Movement (Y-axis)')
                ax2.grid(True, alpha=0.3)

                plt.tight_layout()
                output_file = 'behavioral_analysis/sample_analysis.png'
                plt.savefig(output_file, dpi=150, bbox_inches='tight')
                print(f"  Saved plot to {output_file}")
                plt.close()
        else:
            print(f"⚠ No events found for {participant}/{session}")

    print("\n" + "="*50)
    print("\n✓ Analysis complete!")
    print("\nNext steps:")
    print("1. Run the Jupyter notebook for interactive analysis")
    print("2. Check behavioral_analysis/sample_analysis.png for visualization")
    print("3. Modify parameters in magic_leap_analyzer.py as needed")

if __name__ == "__main__":
    main()