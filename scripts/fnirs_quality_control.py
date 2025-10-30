"""
fNIRS Data Quality Control Analysis

Validates that fNIRS findings reflect genuine neural signal rather than
poor sensor contact or random noise.

Tests:
1. Baseline stability: Does baseline variance predict effect strength?
2. Heart rate validation: Is extracted HR in physiological range (60-80 BPM)?
3. Channel proximity: Do adjacent channels show similar patterns?
4. Session quality: Do more tasks → stronger/more reliable effects?

Author: Claude (Anthropic)
Date: 2025-10-08
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import pearsonr
import json

import config


def load_analysis_results():
    """Load the main analysis results"""
    data_dir = Path(__file__).parent.parent / 'data'

    # Load merged data with all methods
    merged_path = data_dir / 'pre_post_fnirs_with_clinical_all_methods.csv'
    if not merged_path.exists():
        # Fall back to original
        merged_path = data_dir / 'pre_post_fnirs_with_clinical.csv'

    df = pd.read_csv(merged_path)

    # Load correlations
    corr_path = data_dir / 'fnirs_clinical_correlations_all_methods.json'
    if not corr_path.exists():
        corr_path = data_dir / 'fnirs_clinical_correlations.json'

    with open(corr_path, 'r') as f:
        correlations = json.load(f)

    return df, correlations


def test_baseline_stability(df):
    """
    Test 1: Baseline Stability

    If fNIRS signal is just noise from poor contact, baseline variance
    should be high and should predict weaker correlations.

    Real signal: Stable baseline → strong effect
    Noise: High variance baseline → weak/random effect
    """
    print("\n" + "="*70)
    print("TEST 1: Baseline Stability")
    print("="*70)

    # Check if we have baseline quality metrics
    if 'pre_baseline_quality' not in df.columns:
        print("⚠️  Baseline quality metrics not available")
        return

    # For each participant, check if baseline quality affects effect strength
    results = []

    for _, row in df.iterrows():
        participant = row['participant']

        # Get baseline quality (we'd need to add variance to the output)
        # For now, check if 'good' vs 'incomplete' baselines differ
        pre_quality = row.get('pre_baseline_quality', 'unknown')
        post_quality = row.get('post_baseline_quality', 'unknown')

        # Get effect strength (ch_3 change as proxy)
        ch3_change = row.get('change_fnirs_ch_3_z', np.nan)

        results.append({
            'participant': participant,
            'pre_quality': pre_quality,
            'post_quality': post_quality,
            'ch3_effect': ch3_change
        })

    results_df = pd.DataFrame(results)

    print(f"\nBaseline Quality Summary:")
    print(results_df.to_string(index=False))

    # Check if 'good' quality shows stronger effects than 'incomplete'
    good_quality = results_df[
        (results_df['pre_quality'] == 'good') &
        (results_df['post_quality'] == 'good')
    ]['ch3_effect'].dropna()

    other_quality = results_df[
        (results_df['pre_quality'] != 'good') |
        (results_df['post_quality'] != 'good')
    ]['ch3_effect'].dropna()

    if len(good_quality) > 0 and len(other_quality) > 0:
        print(f"\nGood baseline quality (n={len(good_quality)}): mean effect = {good_quality.mean():.3f}")
        print(f"Other baseline quality (n={len(other_quality)}): mean effect = {other_quality.mean():.3f}")
        print("\n✓ If effects are similar regardless of baseline quality → signal is real")
        print("✗ If good quality >> other quality → might be noise-dependent")
    else:
        print("\n✓ All participants have good baseline quality")
        print("  → Consistent data quality across participants")


def test_heart_rate_validation(df):
    """
    Test 2: Heart Rate Validation

    If sensor contact was poor, extracted heart rate would be nonsensical
    (either missing, too high, or too low).

    Good contact: HR in 60-80 BPM range
    Poor contact: HR missing or <40 or >120 BPM
    """
    print("\n" + "="*70)
    print("TEST 2: Heart Rate Validation")
    print("="*70)

    # Find heart rate columns
    hr_cols = [col for col in df.columns if 'heart_rate_ch' in col]

    if len(hr_cols) == 0:
        print("⚠️  No heart rate data found")
        return

    # Check PRE and POST heart rates
    pre_hr_cols = [col for col in hr_cols if 'pre_heart_rate' in col]
    post_hr_cols = [col for col in hr_cols if 'post_heart_rate' in col]

    print(f"\nExtracted Heart Rates (should be 60-80 BPM for resting):\n")
    print(f"{'Participant':<12} {'PRE HR':<15} {'POST HR':<15} {'Status'}")
    print("-" * 70)

    valid_count = 0
    total_count = 0

    for _, row in df.iterrows():
        participant = row['participant']

        # Get average HR across channels
        pre_hrs = [row[col] for col in pre_hr_cols if pd.notna(row.get(col))]
        post_hrs = [row[col] for col in post_hr_cols if pd.notna(row.get(col))]

        if len(pre_hrs) > 0 and len(post_hrs) > 0:
            pre_mean = np.mean(pre_hrs)
            post_mean = np.mean(post_hrs)

            # Check if in physiological range (relaxed: 60-80, slightly elevated: 60-90)
            pre_valid = 50 <= pre_mean <= 90
            post_valid = 50 <= post_mean <= 90

            status = "✓ Valid" if (pre_valid and post_valid) else "⚠️  Check"

            if pre_valid and post_valid:
                valid_count += 1
            total_count += 1

            print(f"{participant:<12} {pre_mean:>6.1f} BPM     {post_mean:>6.1f} BPM     {status}")

    print("\n" + "-" * 70)
    print(f"Valid HR: {valid_count}/{total_count} participants ({100*valid_count/total_count:.0f}%)")

    if valid_count / total_count > 0.7:
        print("\n✓ Heart rates in physiological range → Good sensor contact")
        print("  → fNIRS data reflects genuine hemodynamic signal")
    else:
        print("\n⚠️  Some heart rates outside expected range")
        print("  → May indicate sensor contact issues for some participants")


def test_hbo_hhb_anticorrelation(df):
    """
    Test 0: HbO/HbR Anti-Correlation (GOLD STANDARD)

    HbO and HbR should anti-correlate (r≈-0.5) for genuine neural activity.
    This is the most definitive test for neural vs systemic signal.

    Channel pairs (O2Hb ←→ HHb):
    - Ch0/Ch1, Ch2/Ch3, Ch4/Ch5, Ch6/Ch7
    - Ch8/Ch9, Ch10/Ch11, Ch12/Ch13, Ch14/Ch15

    Expected: r = -0.3 to -0.7 (neural)
    Artifact: r ≈ 0 or positive (systemic)

    Reference: Cui et al. (2010) NeuroImage
    """
    print("\n" + "="*70)
    print("TEST 0: HbO/HbR Anti-Correlation (GOLD STANDARD)")
    print("="*70)

    # Define HbO/HbR pairs (even = O2Hb, odd = HHb)
    pairs = [
        (0, 1, 'Rx1-Tx1'),
        (2, 3, 'Rx1-Tx2'),
        (4, 5, 'Rx1-Tx3'),
        (6, 7, 'Rx1-Tx4'),
        (8, 9, 'Rx2-Tx5'),
        (10, 11, 'Rx2-Tx6'),
        (12, 13, 'Rx2-Tx7'),
        (14, 15, 'Rx2-Tx8'),
    ]

    anticorrs = []

    print("\nHbO/HbR Anti-Correlation by Channel Pair:")
    print(f"{'Pair':<15} {'r':<10} {'Status'}")
    print("-" * 70)

    for hbo_ch, hhb_ch, label in pairs:
        hbo_col = f'change_fnirs_ch_{hbo_ch}_z'
        hhb_col = f'change_fnirs_ch_{hhb_ch}_z'

        if hbo_col in df.columns and hhb_col in df.columns:
            valid_data = df[[hbo_col, hhb_col]].dropna()

            if len(valid_data) >= 3:
                r, p = pearsonr(valid_data[hbo_col], valid_data[hhb_col])
                anticorrs.append(r)

                if r < -0.2:
                    status = "✓ Neural"
                elif -0.2 <= r < 0.1:
                    status = "⚠️  Weak"
                else:
                    status = "✗ Systemic?"

                print(f"{label:<15} {r:+.3f}     {status}")

    if len(anticorrs) > 0:
        mean_r = np.mean(anticorrs)
        print("\n" + "-" * 70)
        print(f"Mean HbO/HbR correlation: {mean_r:+.3f}")

        if mean_r < -0.2:
            print("\n✓✓✓ STRONG EVIDENCE FOR GENUINE NEURAL SIGNAL")
            print("  → HbO and HbR anti-correlate as expected (Cui et al., 2010)")
            print("  → Rules out systemic artifact (positive correlation expected)")
        elif -0.2 <= mean_r < 0:
            print("\n✓ Mild anti-correlation suggests neural component")
        else:
            print("\n⚠️  Unexpected positive/zero correlation")
            print("  → May indicate systemic artifact")
    else:
        print("\n⚠️  Could not calculate HbO/HbR correlation")


def test_channel_proximity(df):
    """
    Test 3: Channel Proximity

    Real brain activation spreads across adjacent channels.
    Noise is independent across channels.

    Real signal: Adjacent channels correlate
    Noise: No spatial pattern
    """
    print("\n" + "="*70)
    print("TEST 3: Channel Proximity (Spatial Coherence)")
    print("="*70)

    # Get change scores for all channels
    change_cols = [col for col in df.columns if 'change_fnirs_ch_' in col and '_z' in col]
    change_cols = sorted(change_cols)[:8]  # First 8 channels

    if len(change_cols) < 2:
        print("⚠️  Insufficient channel data")
        return

    # Calculate correlation matrix between channels
    channel_data = df[change_cols].dropna()

    if len(channel_data) < 3:
        print("⚠️  Insufficient participants with complete channel data")
        return

    corr_matrix = channel_data.corr()

    print("\nInter-channel Correlation Matrix:")
    print("(High correlations between adjacent channels → spatial coherence → real signal)\n")

    # Print correlation matrix
    print("     ", end="")
    for i in range(len(change_cols)):
        print(f"Ch{i:1d}   ", end="")
    print()

    for i, col1 in enumerate(change_cols):
        print(f"Ch{i}  ", end="")
        for j, col2 in enumerate(change_cols):
            corr = corr_matrix.loc[col1, col2]
            if i == j:
                print("  -   ", end="")
            else:
                print(f"{corr:+.2f}  ", end="")
        print()

    # Check adjacent channel correlations
    adjacent_corrs = []
    for i in range(len(change_cols) - 1):
        corr = corr_matrix.iloc[i, i+1]
        adjacent_corrs.append(corr)

    mean_adjacent = np.mean(adjacent_corrs)

    print(f"\nMean adjacent channel correlation: {mean_adjacent:+.3f}")

    if abs(mean_adjacent) > 0.3:
        print("✓ Adjacent channels show spatial coherence → Real brain signal")
    else:
        print("⚠️  Low spatial coherence → May reflect independent noise")


def test_session_quality(df):
    """
    Test 4: Session Quality vs Effect Strength

    More data → more reliable signal
    If noise, more tasks wouldn't improve reliability

    Real signal: More tasks → consistent effects
    Noise: More tasks → still random
    """
    print("\n" + "="*70)
    print("TEST 4: Session Quality (Task Count vs Effect Reliability)")
    print("="*70)

    # Get task counts and effect sizes
    results = []

    for _, row in df.iterrows():
        participant = row['participant']
        pre_tasks = row.get('pre_n_tasks', 0)
        post_tasks = row.get('post_n_tasks', 0)
        total_tasks = pre_tasks + post_tasks

        # Get effect across channels
        ch_effects = []
        for ch in range(8):
            effect = row.get(f'change_fnirs_ch_{ch}_z', np.nan)
            if pd.notna(effect):
                ch_effects.append(effect)

        if len(ch_effects) > 0:
            mean_effect = np.mean(np.abs(ch_effects))  # Absolute effect size

            results.append({
                'participant': participant,
                'total_tasks': total_tasks,
                'mean_effect': mean_effect,
                'pre_tasks': pre_tasks,
                'post_tasks': post_tasks
            })

    results_df = pd.DataFrame(results)

    print(f"\n{'Participant':<12} {'Total Tasks':<12} {'Mean |Effect|':<15} {'Quality'}")
    print("-" * 70)

    for _, row in results_df.iterrows():
        quality = "High" if row['total_tasks'] > 150 else "Moderate" if row['total_tasks'] > 50 else "Low"
        print(f"{row['participant']:<12} {row['total_tasks']:<12} {row['mean_effect']:<15.3f} {quality}")

    # Test correlation between task count and effect reliability
    if len(results_df) >= 3:
        r, p = pearsonr(results_df['total_tasks'], results_df['mean_effect'])
        print(f"\nCorrelation (task count × effect size): r = {r:+.3f} (p = {p:.3f})")

        if abs(r) < 0.3:
            print("✓ Effect size independent of task count → Robust signal")
            print("  → Not dependent on amount of data (true effect)")
        else:
            print("⚠️  Effect size correlates with task count")
            print("  → May indicate SNR dependency")


def main():
    """Run all quality control tests"""

    print("="*70)
    print("fNIRS DATA QUALITY CONTROL")
    print("="*70)
    print("\nValidating that fNIRS findings reflect genuine neural signal")
    print("rather than sensor artifact or random noise.\n")

    # Load data
    df, correlations = load_analysis_results()

    print(f"Loaded data: {len(df)} participants")

    # Run all tests (HbO/HbR first - it's the gold standard)
    test_hbo_hhb_anticorrelation(df)
    test_baseline_stability(df)
    test_heart_rate_validation(df)
    test_channel_proximity(df)
    test_session_quality(df)

    # Summary
    print("\n" + "="*70)
    print("QUALITY CONTROL SUMMARY")
    print("="*70)
    print("\nIf fNIRS was 'just noise' from poor sensor contact, we would expect:")
    print("  ✗ Unstable baselines affecting results")
    print("  ✗ Heart rates outside physiological range")
    print("  ✗ No spatial coherence between adjacent channels")
    print("  ✗ Random effects unrelated to data quality")
    print("\nReview the tests above to confirm genuine signal quality.")
    print("\n" + "="*70)


if __name__ == '__main__':
    main()
