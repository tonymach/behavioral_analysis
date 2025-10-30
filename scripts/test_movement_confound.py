"""
Test Movement Confound in fNIRS-Clinical Correlations

Tests whether strong fNIRS-clinical correlations (e.g., ch_3 × DHI: r=-0.877)
are driven by movement-related hemodynamic changes rather than brain activity.

Method:
1. Extract movement metrics (distance, velocity, rotation) from PRE/POST
2. Calculate Δ_movement (POST - PRE) for each participant
3. Test if Δ_movement correlates with Δ_clinical (DHI, SCAT6, STAI, PSS)
4. Calculate partial correlations: corr(Δ_fNIRS, Δ_clinical | Δ_movement)

Expected outcomes:
- If correlation drops to near-zero: Movement confound explains everything
- If correlation stays strong: True brain activity signal
- If drops moderately: Mixed contribution (movement + brain)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.movement_extractor import MovementExtractor
import pandas as pd
import numpy as np
from scipy.stats import pearsonr
from scipy.stats import spearmanr
import json


def partial_correlation(x, y, z):
    """
    Calculate partial correlation between x and y controlling for z

    partial_corr(x, y | z) = (r_xy - r_xz * r_yz) / sqrt((1 - r_xz^2) * (1 - r_yz^2))

    Args:
        x, y, z: Arrays to correlate

    Returns:
        r: Partial correlation coefficient
        p: Two-tailed p-value (approximate via Fisher z-transform)
    """
    # Calculate pairwise correlations
    r_xy, _ = pearsonr(x, y)
    r_xz, _ = pearsonr(x, z)
    r_yz, _ = pearsonr(y, z)

    # Partial correlation formula
    numerator = r_xy - (r_xz * r_yz)
    denominator = np.sqrt((1 - r_xz**2) * (1 - r_yz**2))

    if denominator == 0:
        return np.nan, np.nan

    partial_r = numerator / denominator

    # Approximate p-value using Fisher z-transform
    n = len(x)
    if n <= 3:
        return partial_r, np.nan

    z = 0.5 * np.log((1 + partial_r) / (1 - partial_r))
    se = 1 / np.sqrt(n - 3 - 1)  # -1 for controlling for z
    p_value = 2 * (1 - np.abs(z) / se)  # Two-tailed

    return partial_r, p_value


def main():
    print("="*80)
    print("Testing Movement Confound in fNIRS-Clinical Correlations")
    print("="*80)

    # Load existing fNIRS + clinical data
    data_path = Path('/Users/anthonymachula/Documents/Flight/behavioral_analysis/data')
    fnirs_clinical_df = pd.read_csv(data_path / 'pre_post_fnirs_with_clinical.csv')

    print(f"\nLoaded fNIRS+clinical data: {len(fnirs_clinical_df)} rows")
    print(f"Columns: {list(fnirs_clinical_df.columns[:5])}...")

    # Check column names (might be lowercase)
    participant_col = 'Participant' if 'Participant' in fnirs_clinical_df.columns else 'participant'
    print(f"Participants: {fnirs_clinical_df[participant_col].unique()}")

    # Extract movement metrics for all participants
    print("\n" + "="*80)
    print("STEP 1: Extracting Movement Metrics")
    print("="*80)

    extractor = MovementExtractor()
    participants = ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR5', 'FAR6', 'FAR7', 'FAR8']

    movement_data = []

    for participant in participants:
        print(f"\n{participant}:")
        comparison = extractor.compare_pre_post_movement(participant)

        if comparison.get('error'):
            print(f"  ✗ Error: {comparison['error']}")
            continue

        pre = comparison['pre']
        post = comparison['post']
        changes = comparison['changes']

        print(f"  PRE:  distance={pre['total_distance']:.2f}m, velocity={pre['mean_velocity']:.3f}m/s")
        print(f"  POST: distance={post['total_distance']:.2f}m, velocity={post['mean_velocity']:.3f}m/s")
        print(f"  Δ:    distance={changes['total_distance_change']:.2f}m, velocity={changes['mean_velocity_change']:.3f}m/s")

        movement_data.append({
            'Participant': participant,
            'pre_total_distance': pre['total_distance'],
            'post_total_distance': post['total_distance'],
            'pre_mean_velocity': pre['mean_velocity'],
            'post_mean_velocity': post['mean_velocity'],
            'pre_movement_volume': pre['movement_volume'],
            'post_movement_volume': post['movement_volume'],
            'total_distance_change': changes['total_distance_change'],
            'mean_velocity_change': changes['mean_velocity_change'],
            'movement_volume_change': changes['movement_volume_change'],
            'position_variance_change': changes['position_variance_change'],
        })

    movement_df = pd.DataFrame(movement_data)

    # Save movement data
    movement_df.to_csv(data_path / 'movement_metrics.csv', index=False)
    print(f"\n✓ Saved movement metrics to: {data_path / 'movement_metrics.csv'}")

    # Merge with existing fNIRS+clinical data
    print("\n" + "="*80)
    print("STEP 2: Test Movement-Clinical Correlations")
    print("="*80)

    # Get clinical changes (already calculated in CSV as _change columns)
    # CSV format: one row per participant with change_fnirs_ch_X and DHI_change, etc.

    clinical_changes_df = fnirs_clinical_df[['participant', 'DHI_change', 'SCAT6_change',
                                              'STAI_change', 'PSS_change']].copy()
    clinical_changes_df.rename(columns={'participant': 'Participant'}, inplace=True)

    # Merge movement and clinical changes
    merged_df = movement_df.merge(clinical_changes_df, on='Participant', how='inner')

    print(f"\n✓ Merged data: n={len(merged_df)} participants")
    print(f"  Participants: {list(merged_df['Participant'])}")

    # Test correlations between movement and clinical changes
    print("\n" + "-"*80)
    print("Movement × Clinical Correlations")
    print("-"*80)

    movement_vars = ['total_distance_change', 'mean_velocity_change', 'movement_volume_change']
    clinical_vars = ['DHI_change', 'SCAT6_score_change', 'STAI_score_change', 'PSS_score_change']

    movement_clinical_corrs = {}

    for mov_var in movement_vars:
        print(f"\n{mov_var}:")
        for clin_var in clinical_vars:
            if clin_var in merged_df.columns:
                valid_data = merged_df[[mov_var, clin_var]].dropna()
                if len(valid_data) >= 3:
                    r, p = pearsonr(valid_data[mov_var], valid_data[clin_var])
                    print(f"  {clin_var:20s}: r={r:+.3f}, p={p:.3f}, n={len(valid_data)}")

                    movement_clinical_corrs[f"{mov_var}_x_{clin_var}"] = {
                        'r': r,
                        'p': p,
                        'n': len(valid_data)
                    }

    # Load fNIRS channel changes
    print("\n" + "="*80)
    print("STEP 3: Partial Correlations (fNIRS × Clinical | Movement)")
    print("="*80)

    # Need to get fNIRS changes per participant
    fnirs_changes = {}

    for participant in merged_df['Participant'].unique():
        participant_data = fnirs_clinical_df[fnirs_clinical_df['Participant'] == participant]

        pre = participant_data[participant_data['Timepoint'] == 'PRE']
        post = participant_data[participant_data['Timepoint'] == 'POST']

        if len(pre) > 0 and len(post) > 0:
            changes = {'Participant': participant}

            # Get fNIRS channel changes
            for ch in range(8):  # Assuming 8 channels reported
                ch_col = f'Ch_{ch}_mean_z'
                if ch_col in pre.columns:
                    if not pre[ch_col].isna().all() and not post[ch_col].isna().all():
                        pre_val = pre[ch_col].values[0]
                        post_val = post[ch_col].values[0]
                        if not np.isnan(pre_val) and not np.isnan(post_val):
                            changes[f'ch_{ch}_change'] = post_val - pre_val

            if len(changes) > 1:  # Has at least one channel
                fnirs_changes[participant] = changes

    fnirs_changes_df = pd.DataFrame(list(fnirs_changes.values()))

    # Merge all together
    full_df = merged_df.merge(fnirs_changes_df, on='Participant', how='inner')

    print(f"\n✓ Full merged data: n={len(full_df)} participants")

    # Calculate partial correlations
    results = {}

    for clin_var in ['DHI_change', 'PSS_score_change', 'STAI_score_change']:
        if clin_var not in full_df.columns:
            continue

        print(f"\n{clin_var.replace('_', ' ').title()}:")
        print(f"{'Channel':<10} {'Original r':<12} {'Partial r':<12} {'Change':<12} {'n':<5}")
        print("-"*55)

        results[clin_var] = {}

        for ch in range(8):
            fnirs_col = f'ch_{ch}_change'
            if fnirs_col not in full_df.columns:
                continue

            # Get valid data (no NaNs)
            valid_data = full_df[['Participant', fnirs_col, clin_var, 'movement_volume_change']].dropna()

            if len(valid_data) < 4:  # Need at least 4 points for partial correlation
                continue

            # Original correlation
            r_orig, p_orig = pearsonr(valid_data[fnirs_col], valid_data[clin_var])

            # Partial correlation controlling for movement
            r_partial, p_partial = partial_correlation(
                valid_data[fnirs_col].values,
                valid_data[clin_var].values,
                valid_data['movement_volume_change'].values
            )

            change = r_partial - r_orig

            print(f"ch_{ch:<7} {r_orig:+.3f}        {r_partial:+.3f}        {change:+.3f}        {len(valid_data)}")

            results[clin_var][f'ch_{ch}'] = {
                'original_r': r_orig,
                'original_p': p_orig,
                'partial_r': r_partial,
                'partial_p': p_partial,
                'change': change,
                'n': len(valid_data)
            }

    # Save results
    output_file = data_path / 'movement_confound_analysis.json'
    with open(output_file, 'w') as f:
        json.dump({
            'movement_clinical_correlations': movement_clinical_corrs,
            'partial_correlations': results
        }, f, indent=2)

    print(f"\n✓ Saved results to: {output_file}")

    # Summary interpretation
    print("\n" + "="*80)
    print("INTERPRETATION")
    print("="*80)

    print("\nKey finding: ch_3 × DHI")
    if 'DHI_change' in results and 'ch_3' in results['DHI_change']:
        ch3_dhi = results['DHI_change']['ch_3']
        orig = ch3_dhi['original_r']
        partial = ch3_dhi['partial_r']

        print(f"  Original correlation:     r = {orig:.3f}")
        print(f"  Partial correlation:      r = {partial:.3f}")
        print(f"  Change after controlling: Δr = {partial - orig:.3f}")

        retention = abs(partial / orig) * 100 if orig != 0 else 0
        print(f"  Signal retention:         {retention:.1f}%")

        if retention > 80:
            print("\n  ✓ INTERPRETATION: Strong correlation persists after controlling for movement.")
            print("    This suggests TRUE BRAIN ACTIVITY, not just movement confound.")
        elif retention > 50:
            print("\n  ⚠ INTERPRETATION: Moderate correlation persists.")
            print("    Signal reflects BOTH brain activity AND movement-related hemodynamics.")
        else:
            print("\n  ✗ INTERPRETATION: Correlation drops substantially.")
            print("    Original correlation largely driven by MOVEMENT CONFOUND.")

    print("\n" + "="*80)

if __name__ == '__main__':
    main()
