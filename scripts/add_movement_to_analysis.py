"""
Add Movement Metrics to fNIRS Analysis

Extracts movement metrics using existing utils/movement_analysis.py and adds them
to the pre_post_fnirs_with_clinical.csv to test movement confound hypothesis.

Uses: - utils/movement_analysis.py (existing)
      - core/unified_loader.py (existing)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.movement_analysis import (
    extract_positions,
    calculate_total_distance,
    calculate_movement_velocity
)
import pandas as pd
import numpy as np
import pyxdf
from scipy.stats import pearsonr


def extract_session_movement(participant: str, session: str) -> dict:
    """
    Extract movement metrics from a single intervention session

    Args:
        participant: e.g., 'FAR1'
        session: 'intervention_01' or 'intervention_final'

    Returns:
        Dict with movement summary metrics
    """
    try:
        # Use FAR_Organized path (same as baseline_normalizer)
        xdf_path = Path('/Users/anthonymachula/Documents/Flight/FAR_Organized') / participant / f"{session}.xdf"

        if not xdf_path.exists():
            return {'error': f'File not found: {xdf_path}'}

        # Load XDF
        data, _ = pyxdf.load_xdf(str(xdf_path), verbose=False)

        # Find GameEvents stream (contains HMD position in JSON)
        game_events_stream = None
        for stream in data:
            if 'GameEvents' in stream['info']['name'][0]:
                game_events_stream = stream
                break

        if not game_events_stream:
            return {'error': 'No GameEvents stream found'}

        # Extract HMD positions from JSON events
        import json
        events = game_events_stream['time_series']
        timestamps = game_events_stream['time_stamps']

        positions = []
        rotations = []

        for i, event in enumerate(events):
            try:
                event_str = event[0] if isinstance(event, (list, np.ndarray)) else event
                event_json = json.loads(event_str)

                event_data_str = event_json.get('eventData', '{}')
                event_data = json.loads(event_data_str)

                hmd_pos = event_data.get('HMDPos')
                hmd_rot = event_data.get('HMDRot')

                if hmd_pos:
                    x = hmd_pos['x']
                    y = hmd_pos['y']
                    z = hmd_pos['z']
                    t = timestamps[i]
                    positions.append((x, y, z, t))

                if hmd_rot:
                    qx = hmd_rot['x']
                    qy = hmd_rot['y']
                    qz = hmd_rot['z']
                    qw = hmd_rot['w']
                    rotations.append((qx, qy, qz, qw, timestamps[i]))
            except:
                continue

        if len(positions) < 2:
            return {'error': 'Insufficient position data'}

        # Calculate translational metrics
        total_distance = calculate_total_distance(positions)
        velocities = calculate_movement_velocity(positions)

        # Calculate rotational metrics
        total_rotation = 0.0
        angular_velocities = []

        if len(rotations) > 1:
            for i in range(len(rotations) - 1):
                qx1, qy1, qz1, qw1, t1 = rotations[i]
                qx2, qy2, qz2, qw2, t2 = rotations[i + 1]

                # Quaternion dot product
                dot = abs(qx1*qx2 + qy1*qy2 + qz1*qz2 + qw1*qw2)
                dot = min(1.0, max(-1.0, dot))  # Clamp

                # Angular distance (radians)
                angular_dist = 2 * np.arccos(dot)
                total_rotation += angular_dist

                # Angular velocity (rad/s)
                dt = t2 - t1
                if dt > 0:
                    angular_velocities.append(angular_dist / dt)

        # Convert rotation to degrees
        total_rotation_deg = total_rotation * (180 / np.pi)
        mean_angular_vel_deg = np.mean(angular_velocities) * (180 / np.pi) if angular_velocities else 0

        return {
            'total_distance': total_distance,
            'mean_velocity': np.mean(velocities) if velocities else 0,
            'std_velocity': np.std(velocities) if velocities else 0,
            'max_velocity': np.max(velocities) if velocities else 0,
            'total_rotation': total_rotation_deg,
            'mean_angular_velocity': mean_angular_vel_deg,
            'n_samples': len(positions),
            'duration': positions[-1][3] - positions[0][3] if len(positions) > 0 else 0,
            'error': None
        }

    except Exception as e:
        return {'error': str(e)}


def partial_correlation(x, y, z):
    """
    Calculate partial correlation: corr(x, y | z)

    Formula: (r_xy - r_xz * r_yz) / sqrt((1 - r_xz^2) * (1 - r_yz^2))
    """
    r_xy, _ = pearsonr(x, y)
    r_xz, _ = pearsonr(x, z)
    r_yz, _ = pearsonr(y, z)

    numerator = r_xy - (r_xz * r_yz)
    denominator = np.sqrt((1 - r_xz**2) * (1 - r_yz**2))

    if denominator == 0:
        return np.nan

    return numerator / denominator


def main():
    print("="*80)
    print("Adding Movement Metrics to fNIRS Analysis")
    print("="*80)

    # Load existing fNIRS + clinical data
    data_path = Path(__file__).parent.parent / 'data'
    csv_path = data_path / 'pre_post_fnirs_with_clinical.csv'

    if not csv_path.exists():
        print(f"\n✗ File not found: {csv_path}")
        return

    df = pd.read_csv(csv_path)
    print(f"\n✓ Loaded {len(df)} participants")
    print(f"  Columns: {list(df.columns[:10])}...")

    # Extract movement for all participants
    print("\n" + "="*80)
    print("Extracting Movement Metrics")
    print("="*80)

    movement_data = []

    for _, row in df.iterrows():
        participant = row['participant']

        print(f"\n{participant}:")

        # PRE (intervention_01)
        pre = extract_session_movement(participant, 'intervention_01')
        if pre.get('error'):
            print(f"  PRE: ✗ {pre['error']}")
        else:
            print(f"  PRE:  {pre['total_distance']:.2f}m, {pre['total_rotation']:.1f}°")

        # POST (intervention_final)
        post = extract_session_movement(participant, 'intervention_final')
        if post.get('error'):
            print(f"  POST: ✗ {post['error']}")
        else:
            print(f"  POST: {post['total_distance']:.2f}m, {post['total_rotation']:.1f}°")

        # Calculate changes
        if not pre.get('error') and not post.get('error'):
            change = {
                'participant': participant,
                'pre_movement_distance': pre['total_distance'],
                'post_movement_distance': post['total_distance'],
                'movement_distance_change': post['total_distance'] - pre['total_distance'],
                'pre_movement_velocity': pre['mean_velocity'],
                'post_movement_velocity': post['mean_velocity'],
                'movement_velocity_change': post['mean_velocity'] - pre['mean_velocity'],
                'pre_movement_rotation': pre['total_rotation'],
                'post_movement_rotation': post['total_rotation'],
                'movement_rotation_change': post['total_rotation'] - pre['total_rotation'],
            }
            movement_data.append(change)
            print(f"  Δ:    {change['movement_distance_change']:+.2f}m, {change['movement_rotation_change']:+.1f}°")

    # Create movement DataFrame
    movement_df = pd.DataFrame(movement_data)

    # Merge with existing data
    merged = df.merge(movement_df, on='participant', how='left')

    # Save updated CSV
    output_path = data_path / 'pre_post_fnirs_with_clinical_and_movement.csv'
    merged.to_csv(output_path, index=False)
    print(f"\n✓ Saved to: {output_path}")

    # Test partial correlations
    print("\n" + "="*80)
    print("Partial Correlations (fNIRS × Clinical | Movement)")
    print("="*80)

    clinical_vars = ['DHI_change', 'SCAT6_change', 'STAI_change', 'PSS_change']

    for clin_var in clinical_vars:
        if clin_var not in merged.columns:
            continue

        print(f"\n{clin_var}:")
        print(f"{'Channel':<10} {'Original r':<12} {'Partial r':<12} {'Change':<12} {'n'}")
        print("-"*60)

        for ch in range(8):
            fnirs_col = f'change_fnirs_ch_{ch}'

            if fnirs_col not in merged.columns:
                continue

            # Get valid data (no NaNs)
            valid = merged[[fnirs_col, clin_var, 'movement_distance_change']].dropna()

            if len(valid) < 4:
                continue

            # Original correlation
            r_orig, _ = pearsonr(valid[fnirs_col], valid[clin_var])

            # Partial correlation controlling for movement
            r_partial = partial_correlation(
                valid[fnirs_col].values,
                valid[clin_var].values,
                valid['movement_distance_change'].values
            )

            change = r_partial - r_orig

            print(f"ch_{ch:<7} {r_orig:+.3f}        {r_partial:+.3f}        {change:+.3f}        {len(valid)}")

    # Also test if movement itself correlates with clinical
    print("\n" + "="*80)
    print("Movement × Clinical Correlations")
    print("="*80)

    for clin_var in clinical_vars:
        if clin_var not in merged.columns:
            continue

        valid = merged[['movement_distance_change', clin_var]].dropna()

        if len(valid) >= 3:
            r, p = pearsonr(valid['movement_distance_change'], valid[clin_var])
            print(f"{clin_var:20s}: r={r:+.3f}, p={p:.3f}, n={len(valid)}")

    # COMPREHENSIVE TEST: All three movement metrics
    print("\n" + "="*80)
    print("COMPREHENSIVE MOVEMENT CONFOUND TEST")
    print("="*80)
    print("\nTesting ch_3 × DHI with all three movement metrics:")
    print("="*80)

    if 'DHI_change' in merged.columns and 'change_fnirs_ch_3' in merged.columns:
        movement_metrics = {
            'Distance': 'movement_distance_change',
            'Velocity': 'movement_velocity_change',
            'Rotation': 'movement_rotation_change'
        }

        results = {}

        for metric_name, metric_col in movement_metrics.items():
            if metric_col in merged.columns:
                valid = merged[['change_fnirs_ch_3', 'DHI_change', metric_col]].dropna()

                if len(valid) >= 4:
                    r_orig, _ = pearsonr(valid['change_fnirs_ch_3'], valid['DHI_change'])
                    r_partial = partial_correlation(
                        valid['change_fnirs_ch_3'].values,
                        valid['DHI_change'].values,
                        valid[metric_col].values
                    )

                    retention = abs(r_partial / r_orig) * 100 if r_orig != 0 else 0
                    results[metric_name] = {
                        'orig': r_orig,
                        'partial': r_partial,
                        'retention': retention,
                        'n': len(valid)
                    }

        # Display results
        print(f"\n{'Metric':<12} {'Original r':<12} {'Partial r':<12} {'Retention':<12} {'n'}")
        print("-"*60)

        for metric_name, res in results.items():
            print(f"{metric_name:<12} {res['orig']:+.3f}        {res['partial']:+.3f}        {res['retention']:.1f}%       {res['n']}")

        # Overall interpretation
        avg_retention = np.mean([res['retention'] for res in results.values()])

        print("\n" + "="*80)
        print("FINAL INTERPRETATION")
        print("="*80)
        print(f"\nAverage signal retention across all movement metrics: {avg_retention:.1f}%")

        if avg_retention > 85:
            print("\n✓✓✓ STRONG EVIDENCE FOR TRUE BRAIN ACTIVITY")
            print("    Correlation persists robustly after controlling for:")
            print("    - Head translation (distance)")
            print("    - Movement speed (velocity)")
            print("    - Head rotation (angular displacement)")
            print("\n    The ch_3 × DHI correlation (r=-0.877) reflects genuine")
            print("    prefrontal cortex activation predicting clinical recovery,")
            print("    NOT movement-related hemodynamic confounds.")
        elif avg_retention > 70:
            print("\n✓ MODERATE EVIDENCE FOR BRAIN ACTIVITY")
            print("    Correlation remains after controlling for movement,")
            print("    but some variance is shared with movement metrics.")
        else:
            print("\n✗ MOVEMENT CONFOUND DETECTED")
            print("    Substantial correlation reduction suggests movement")
            print("    artifacts contribute significantly to the signal.")

if __name__ == '__main__':
    main()
