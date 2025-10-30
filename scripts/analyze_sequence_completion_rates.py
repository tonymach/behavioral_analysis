"""
Analyze which VR sequences participants were most likely to complete successfully

Uses existing sequence_tracker and working_memory modules to calculate completion rates
by sequence length, position, and participant progression.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
from core.unified_loader import UnifiedDataLoader
from core.sequence_tracker import SequenceTracker
from metrics.working_memory import WorkingMemoryAnalyzer

# Set plot styling
rcParams['font.family'] = 'serif'
rcParams['font.size'] = 10

OUTPUT_DIR = Path(__file__).parent.parent / 'outputs' / 'sequence_analysis'
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def analyze_all_participants():
    """Analyze sequence completion rates across all participants"""

    loader = UnifiedDataLoader()
    participants = [p for p in loader.get_participants() if p != 'FAR_Organized']

    all_results = []

    print("="*80)
    print("SEQUENCE COMPLETION RATE ANALYSIS")
    print("="*80)

    for participant in participants:
        print(f"\nProcessing {participant}...")
        sessions = loader.get_sessions(participant)

        for session in sessions:
            try:
                # Load events
                events = loader.load_events(participant, session)

                # Skip if no events
                if not events or len(events) == 0:
                    continue

                # Convert to DataFrame (events is a list of dicts)
                events_df = pd.DataFrame(events)

                # Track sequences
                tracker = SequenceTracker(events_df)
                sequences = tracker.extract_sequences()

                if not sequences:
                    continue

                # Analyze each sequence
                for seq in sequences:
                    # Calculate completion metrics
                    total_stations = len(seq.completions)
                    successful_stations = sum(1 for c in seq.completions if c.success)
                    completion_rate = successful_stations / total_stations if total_stations > 0 else 0

                    # Get sequence length (should be 6 for this game)
                    sequence_length = len(seq.sequence) if hasattr(seq, 'sequence') else 6

                    # Count checks
                    checks_used = sum(1 for c in seq.completions if c.checked_before)

                    all_results.append({
                        'participant': participant,
                        'session': session,
                        'sequence_id': seq.sequence_id if hasattr(seq, 'sequence_id') else None,
                        'sequence_length': sequence_length,
                        'total_stations': total_stations,
                        'successful_stations': successful_stations,
                        'completion_rate': completion_rate,
                        'checks_used': checks_used,
                        'fully_completed': total_stations == 6,
                        'perfect_recall': completion_rate == 1.0
                    })

                print(f"  {session}: {len(sequences)} sequences analyzed")

            except Exception as e:
                print(f"  Error processing {session}: {e}")
                continue

    # Create results DataFrame
    df = pd.DataFrame(all_results)

    if df.empty:
        print("\n❌ No sequence data found!")
        return None

    # Save raw results
    csv_path = OUTPUT_DIR / 'sequence_completion_rates.csv'
    df.to_csv(csv_path, index=False)
    print(f"\n✅ Saved raw data: {csv_path}")

    return df


def generate_summary_statistics(df):
    """Generate summary statistics for sequence completion"""

    print("\n" + "="*80)
    print("SUMMARY STATISTICS")
    print("="*80)

    # Overall statistics
    print(f"\nTotal sequences analyzed: {len(df)}")
    print(f"Mean completion rate: {df['completion_rate'].mean():.1%}")
    print(f"Median completion rate: {df['completion_rate'].median():.1%}")
    print(f"Sequences with 100% success: {(df['perfect_recall']).sum()} ({(df['perfect_recall']).mean():.1%})")
    print(f"Sequences fully completed (6 stations): {df['fully_completed'].sum()} ({df['fully_completed'].mean():.1%})")

    # By participant
    print(f"\n{'Participant':<12} {'Sequences':<10} {'Avg Completion':<18} {'Perfect Recalls':<15}")
    print("-"*80)

    participant_stats = df.groupby('participant').agg({
        'sequence_id': 'count',
        'completion_rate': 'mean',
        'perfect_recall': 'sum'
    }).round(3)

    for participant, row in participant_stats.iterrows():
        print(f"{participant:<12} {int(row['sequence_id']):<10} "
              f"{row['completion_rate']:.1%:<18} {int(row['perfect_recall']):<15}")

    # Check usage vs success
    print(f"\n" + "="*80)
    print("CHECK USAGE vs SUCCESS RATE")
    print("="*80)

    check_bins = pd.cut(df['checks_used'], bins=[-0.1, 0, 1, 2, 10], labels=['No checks', '1 check', '2 checks', '3+ checks'])
    check_analysis = df.groupby(check_bins, observed=True).agg({
        'completion_rate': 'mean',
        'sequence_id': 'count'
    }).round(3)

    print(f"\n{'Check Usage':<15} {'Count':<10} {'Avg Completion Rate'}")
    print("-"*50)
    for check_level, row in check_analysis.iterrows():
        print(f"{check_level:<15} {int(row['sequence_id']):<10} {row['completion_rate']:.1%}")

    # Save summary stats
    summary_path = OUTPUT_DIR / 'sequence_summary_statistics.txt'
    with open(summary_path, 'w') as f:
        f.write("SEQUENCE COMPLETION RATE SUMMARY\n")
        f.write("="*80 + "\n\n")
        f.write(f"Total sequences: {len(df)}\n")
        f.write(f"Mean completion rate: {df['completion_rate'].mean():.1%}\n")
        f.write(f"Median completion rate: {df['completion_rate'].median():.1%}\n")
        f.write(f"Perfect recalls: {(df['perfect_recall']).sum()} ({(df['perfect_recall']).mean():.1%})\n")

    print(f"\n✅ Saved summary: {summary_path}")


def create_visualizations(df):
    """Create visualizations of sequence completion patterns"""

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    # 1. Completion rate distribution
    ax = axes[0, 0]
    ax.hist(df['completion_rate'], bins=20, edgecolor='black', alpha=0.7)
    ax.set_xlabel('Completion Rate')
    ax.set_ylabel('Frequency')
    ax.set_title('Distribution of Sequence Completion Rates')
    ax.axvline(df['completion_rate'].mean(), color='red', linestyle='--',
               label=f'Mean: {df["completion_rate"].mean():.1%}')
    ax.legend()

    # 2. Completion rate by participant
    ax = axes[0, 1]
    participant_means = df.groupby('participant')['completion_rate'].mean().sort_values()
    ax.barh(participant_means.index, participant_means.values)
    ax.set_xlabel('Mean Completion Rate')
    ax.set_title('Completion Rate by Participant')
    ax.set_xlim(0, 1)

    # 3. Check usage vs completion rate
    ax = axes[1, 0]
    check_groups = df.groupby('checks_used').agg({
        'completion_rate': 'mean',
        'sequence_id': 'count'
    })
    ax.bar(check_groups.index, check_groups['completion_rate'], alpha=0.7)
    ax.set_xlabel('Number of Checks Used')
    ax.set_ylabel('Mean Completion Rate')
    ax.set_title('Completion Rate vs Check Usage')
    ax.set_ylim(0, 1)

    # 4. Success rate over time (session progression)
    ax = axes[1, 1]
    # Add session number
    df['session_num'] = df.groupby('participant').cumcount() + 1
    session_means = df.groupby('session_num')['completion_rate'].agg(['mean', 'std', 'count'])
    session_means = session_means[session_means['count'] >= 3]  # Only sessions with 3+ data points

    ax.plot(session_means.index, session_means['mean'], marker='o', linewidth=2)
    ax.fill_between(session_means.index,
                     session_means['mean'] - session_means['std'],
                     session_means['mean'] + session_means['std'],
                     alpha=0.3)
    ax.set_xlabel('Session Number')
    ax.set_ylabel('Mean Completion Rate')
    ax.set_title('Completion Rate Progression Across Sessions')
    ax.set_ylim(0, 1)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()

    # Save figure
    fig_path = OUTPUT_DIR / 'sequence_completion_analysis.png'
    plt.savefig(fig_path, dpi=300, bbox_inches='tight')
    print(f"\n✅ Saved visualization: {fig_path}")

    plt.close()


def main():
    """Main analysis pipeline"""

    # Analyze all participants
    df = analyze_all_participants()

    if df is None:
        return

    # Generate statistics
    generate_summary_statistics(df)

    # Create visualizations
    create_visualizations(df)

    print("\n" + "="*80)
    print("ANALYSIS COMPLETE!")
    print("="*80)
    print(f"\nOutputs saved to: {OUTPUT_DIR}")


if __name__ == '__main__':
    main()
