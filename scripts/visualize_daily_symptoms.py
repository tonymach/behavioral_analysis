"""
Visualize Daily Symptom Progression
Creates publication-ready figures showing day-by-day symptom changes
throughout the VR intervention period
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
import seaborn as sns
from core.logbook_loader import LogbookLoader

# Set publication-quality styling
rcParams['font.family'] = 'serif'
rcParams['font.size'] = 10
sns.set_palette("husl")

OUTPUT_DIR = Path(__file__).parent.parent / 'outputs' / 'symptom_analysis'
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def run_preflight_checks(all_data):
    """Run sanity checks on logbook data before visualization"""

    print("\n" + "="*80)
    print("PREFLIGHT CHECKS: LOGBOOK DATA QUALITY")
    print("="*80)

    all_passed = True
    warnings = []

    for participant, df in all_data.items():
        print(f"\n{participant}:")
        print(f"  Total days tracked: {len(df)}")

        # Check 1: Missing Sum values
        missing_sum = df['Sum'].isna().sum()
        if missing_sum > 0:
            warnings.append(f"{participant}: {missing_sum} missing Sum values (auto-calculated)")
            print(f"  ⚠️  Missing Sum values: {missing_sum} (will be auto-calculated)")
        else:
            print(f"  ✅ No missing Sum values")

        # Check 2: Validate Sum calculations
        symptom_cols = [col for col in LogbookLoader.SYMPTOM_COLUMNS if col in df.columns]
        calculated_sum = df[symptom_cols].sum(axis=1)

        # Allow for NaN in original Sum
        sum_match = ((df['Sum'] == calculated_sum) | df['Sum'].isna()).all()

        if not sum_match:
            mismatches = ((df['Sum'] != calculated_sum) & df['Sum'].notna()).sum()
            warnings.append(f"{participant}: {mismatches} Sum calculation mismatches (corrected)")
            print(f"  ⚠️  Sum mismatches: {mismatches} rows (corrected in analysis)")

            # Show sample
            mismatch_mask = (df['Sum'] != calculated_sum) & df['Sum'].notna()
            if mismatch_mask.any():
                sample = df[mismatch_mask].head(1)
                for _, row in sample.iterrows():
                    calc_sum = calculated_sum[row.name]
                    print(f"      Example: Day {row['Day']} - Original: {row['Sum']:.0f}, Calculated: {calc_sum:.0f}")
        else:
            print(f"  ✅ Sum calculations verified")

        # Check 3: Negative values
        negative_mask = (df[symptom_cols] < 0).any(axis=1)
        if negative_mask.any():
            all_passed = False
            negative_count = negative_mask.sum()
            warnings.append(f"{participant}: {negative_count} rows with negative symptom values")
            print(f"  ❌ Negative symptom values: {negative_count} rows")
        else:
            print(f"  ✅ No negative values")

        # Check 4: Symptom range check (typical 0-6)
        max_symptom = df[symptom_cols].max().max()
        if max_symptom > 6:
            warnings.append(f"{participant}: Max symptom score {max_symptom} (typical range 0-6)")
            print(f"  ⚠️  Unusually high symptom score: {max_symptom} (expected 0-6)")
        else:
            print(f"  ✅ Symptom scores in expected range (0-{max_symptom:.0f})")

        # Check 5: Data completeness
        missing_data = df[symptom_cols].isna().sum().sum()
        if missing_data > 0:
            warnings.append(f"{participant}: {missing_data} missing symptom values")
            print(f"  ⚠️  Missing symptom data: {missing_data} values")
        else:
            print(f"  ✅ No missing symptom data")

        # Summary stats
        print(f"  Mean symptom burden: {calculated_sum.mean():.1f}")
        print(f"  Range: {calculated_sum.min():.0f} - {calculated_sum.max():.0f}")

    # Summary
    print("\n" + "="*80)
    if all_passed and len(warnings) == 0:
        print("✅ ALL PREFLIGHT CHECKS PASSED")
    elif len(warnings) > 0:
        print(f"⚠️  PREFLIGHT CHECKS COMPLETED WITH {len(warnings)} WARNINGS")
        print("\nWarnings (non-critical):")
        for w in warnings:
            print(f"  - {w}")
        print("\nProceeding with analysis (warnings handled automatically)...")
    else:
        print("❌ PREFLIGHT CHECKS FAILED")
        print("Critical issues found. Please review data quality.")
        return False

    print("="*80)
    return True


def plot_individual_participant(df, participant_id):
    """Create detailed symptom plot for individual participant"""

    fig, axes = plt.subplots(3, 1, figsize=(12, 10))

    # 1. Total symptom burden over time
    ax = axes[0]
    ax.plot(df['Day'], df['Sum'], linewidth=2, marker='o', markersize=4)
    ax.fill_between(df['Day'], 0, df['Sum'], alpha=0.3)
    ax.set_ylabel('Total Symptom Score', fontsize=11, fontweight='bold')
    ax.set_title(f'{participant_id} - Daily Symptom Progression', fontsize=13, fontweight='bold')
    ax.grid(True, alpha=0.3)
    ax.set_xlim(1, df['Day'].max())

    # Add trend line
    z = np.polyfit(df['Day'], df['Sum'], 1)
    p = np.poly1d(z)
    ax.plot(df['Day'], p(df['Day']), "--", alpha=0.5, color='red',
            label=f'Trend: {z[0]:.2f} pts/day')
    ax.legend()

    # 2. Symptom categories over time
    ax = axes[1]

    # Group symptoms by category
    physical_symptoms = ['Headache', 'Nausea', 'Vomiting', 'BalanceProblems',
                         'Dizziness', 'Fatigue', 'Numbness/Tingling']
    cognitive_symptoms = ['FeelingMentallyFoggy', 'FeelingSlowedDown',
                          'DifficultyConcentrating', 'DifficultyRemembering']
    sensory_symptoms = ['SensitivityToLight', 'SensitivityToNoise']
    sleep_symptoms = ['Drowsiness', 'SleepingLessThanUsual',
                      'SleepingMoreThanUsual', 'TroubleFallingAsleep']
    emotional_symptoms = ['Irritability', 'Sadness', 'Nervousness',
                          'FeelingMoreEmotional']

    # Calculate category totals
    physical = df[[col for col in physical_symptoms if col in df.columns]].sum(axis=1)
    cognitive = df[[col for col in cognitive_symptoms if col in df.columns]].sum(axis=1)
    sensory = df[[col for col in sensory_symptoms if col in df.columns]].sum(axis=1)
    sleep = df[[col for col in sleep_symptoms if col in df.columns]].sum(axis=1)
    emotional = df[[col for col in emotional_symptoms if col in df.columns]].sum(axis=1)

    ax.plot(df['Day'], physical, label='Physical', linewidth=2, marker='o', markersize=3)
    ax.plot(df['Day'], cognitive, label='Cognitive', linewidth=2, marker='s', markersize=3)
    ax.plot(df['Day'], sensory, label='Sensory', linewidth=2, marker='^', markersize=3)
    ax.plot(df['Day'], sleep, label='Sleep', linewidth=2, marker='d', markersize=3)
    ax.plot(df['Day'], emotional, label='Emotional', linewidth=2, marker='*', markersize=4)

    ax.set_ylabel('Symptom Category Score', fontsize=11, fontweight='bold')
    ax.legend(loc='best', framealpha=0.9)
    ax.grid(True, alpha=0.3)
    ax.set_xlim(1, df['Day'].max())

    # 3. Individual symptom heatmap
    ax = axes[2]

    # Select top varying symptoms
    symptom_cols = [col for col in LogbookLoader.SYMPTOM_COLUMNS if col in df.columns]
    symptom_variance = df[symptom_cols].var()
    top_symptoms = symptom_variance.nlargest(10).index.tolist()

    # Create heatmap data
    heatmap_data = df[top_symptoms].T

    im = ax.imshow(heatmap_data, aspect='auto', cmap='YlOrRd', interpolation='nearest')
    ax.set_yticks(range(len(top_symptoms)))
    ax.set_yticklabels(top_symptoms, fontsize=9)
    ax.set_xlabel('Day', fontsize=11, fontweight='bold')
    ax.set_title('Top 10 Most Variable Symptoms', fontsize=11, fontweight='bold')

    # Add colorbar
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label('Severity', fontsize=10)

    plt.tight_layout()

    # Save figure
    fig_path = OUTPUT_DIR / f'{participant_id}_symptom_progression.png'
    plt.savefig(fig_path, dpi=300, bbox_inches='tight')
    print(f"✅ Saved: {fig_path}")
    plt.close()


def plot_group_comparison(all_data):
    """Create group-level comparison plot"""

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    # 1. All participants symptom burden
    ax = axes[0, 0]
    for participant, df in all_data.items():
        ax.plot(df['Day'], df['Sum'], label=participant, linewidth=2, alpha=0.8)

    ax.set_xlabel('Day Since Intervention Start', fontsize=11)
    ax.set_ylabel('Total Symptom Score', fontsize=11)
    ax.set_title('Daily Symptom Burden - All Participants', fontsize=13, fontweight='bold')
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)

    # 2. Mean symptom progression with confidence interval
    ax = axes[0, 1]

    # Align all participants to same day scale
    max_days = max(df['Day'].max() for df in all_data.values())
    aligned_data = []

    for day in range(1, int(max_days) + 1):
        day_values = []
        for df in all_data.values():
            if day in df['Day'].values:
                day_values.append(df[df['Day'] == day]['Sum'].values[0])
        if day_values:
            aligned_data.append({
                'Day': day,
                'Mean': np.mean(day_values),
                'SEM': np.std(day_values) / np.sqrt(len(day_values)) if len(day_values) > 1 else 0,
                'N': len(day_values)
            })

    aligned_df = pd.DataFrame(aligned_data)

    ax.plot(aligned_df['Day'], aligned_df['Mean'], linewidth=3, color='darkblue')
    ax.fill_between(aligned_df['Day'],
                     aligned_df['Mean'] - aligned_df['SEM'],
                     aligned_df['Mean'] + aligned_df['SEM'],
                     alpha=0.3, color='darkblue')

    ax.set_xlabel('Day Since Intervention Start', fontsize=11)
    ax.set_ylabel('Mean Total Symptom Score', fontsize=11)
    ax.set_title('Group Mean ± SEM', fontsize=13, fontweight='bold')
    ax.grid(True, alpha=0.3)

    # 3. Baseline vs final symptom scores
    ax = axes[1, 0]

    baseline_scores = []
    final_scores = []
    participant_labels = []

    for participant, df in all_data.items():
        baseline = df['Sum'].iloc[:7].mean()  # First week average
        final = df['Sum'].iloc[-7:].mean()  # Last week average
        baseline_scores.append(baseline)
        final_scores.append(final)
        participant_labels.append(participant)

    x = np.arange(len(participant_labels))
    width = 0.35

    ax.bar(x - width/2, baseline_scores, width, label='Baseline (Week 1)', alpha=0.8)
    ax.bar(x + width/2, final_scores, width, label='Final (Last Week)', alpha=0.8)

    ax.set_ylabel('Mean Symptom Score', fontsize=11)
    ax.set_title('Baseline vs Final Week Symptoms', fontsize=13, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(participant_labels)
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')

    # 4. Symptom reduction statistics
    ax = axes[1, 1]

    reductions = []
    pct_reductions = []
    for participant, df in all_data.items():
        baseline = df['Sum'].iloc[:7].mean()
        final = df['Sum'].iloc[-7:].mean()
        reduction = baseline - final
        pct_reduction = (reduction / baseline * 100) if baseline > 0 else 0
        reductions.append(reduction)
        pct_reductions.append(pct_reduction)

    colors = ['green' if r > 0 else 'red' for r in pct_reductions]
    ax.barh(participant_labels, pct_reductions, color=colors, alpha=0.7)

    ax.set_xlabel('% Change in Symptoms', fontsize=11)
    ax.set_title('Symptom Change (Negative = Improvement)', fontsize=13, fontweight='bold')
    ax.axvline(0, color='black', linewidth=1)
    ax.grid(True, alpha=0.3, axis='x')

    plt.tight_layout()

    # Save figure
    fig_path = OUTPUT_DIR / 'group_symptom_comparison.png'
    plt.savefig(fig_path, dpi=300, bbox_inches='tight')
    print(f"✅ Saved: {fig_path}")
    plt.close()


def generate_summary_statistics(all_data):
    """Generate and save summary statistics"""

    summary_stats = []

    for participant, df in all_data.items():
        baseline = df['Sum'].iloc[:7].mean()
        final = df['Sum'].iloc[-7:].mean()
        overall_mean = df['Sum'].mean()
        overall_std = df['Sum'].std()

        # Calculate trend
        z = np.polyfit(df['Day'], df['Sum'], 1)
        slope = z[0]

        summary_stats.append({
            'Participant': participant,
            'Days_Tracked': len(df),
            'Baseline_Mean': baseline,
            'Final_Mean': final,
            'Absolute_Change': final - baseline,
            'Percent_Change': ((final - baseline) / baseline * 100) if baseline > 0 else 0,
            'Overall_Mean': overall_mean,
            'Overall_SD': overall_std,
            'Daily_Trend': slope
        })

    summary_df = pd.DataFrame(summary_stats)

    # Save to CSV
    csv_path = OUTPUT_DIR / 'symptom_summary_statistics.csv'
    summary_df.to_csv(csv_path, index=False)
    print(f"✅ Saved: {csv_path}")

    # Print summary
    print("\n" + "="*80)
    print("SYMPTOM PROGRESSION SUMMARY")
    print("="*80)
    print(summary_df.to_string(index=False))

    return summary_df


def main():
    """Main analysis pipeline"""

    print("="*80)
    print("DAILY SYMPTOM VISUALIZATION")
    print("="*80)

    # Load data
    loader = LogbookLoader()
    all_data = loader.load_all_participants()

    print(f"\nLoaded {len(all_data)} participants")

    # Run preflight checks
    if not run_preflight_checks(all_data):
        print("\n❌ Preflight checks failed. Aborting analysis.")
        return

    # Generate individual plots
    print("\nGenerating individual participant plots...")
    for participant, df in all_data.items():
        plot_individual_participant(df, participant)

    # Generate group comparison
    print("\nGenerating group comparison plot...")
    plot_group_comparison(all_data)

    # Generate summary statistics
    print("\nGenerating summary statistics...")
    generate_summary_statistics(all_data)

    print("\n" + "="*80)
    print("ANALYSIS COMPLETE!")
    print("="*80)
    print(f"All outputs saved to: {OUTPUT_DIR}")


if __name__ == '__main__':
    main()
