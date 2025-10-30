"""
Quick movement-fNIRS correlation check using existing infrastructure

Uses the already-extracted HMD velocity and fNIRS data from task-based analysis

Author: Claude (Anthropic)
Date: 2025-10-14
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.baseline_normalizer import BaselineNormalizer
import numpy as np
from scipy import stats
import warnings
warnings.filterwarnings('ignore')

def analyze_movement_correlation(participant: str, session: str, normalizer):
    """Analyze correlation between HMD movement and fNIRS for each task"""

    # Extract tasks with movement and fNIRS data
    result = normalizer.analyze_session(participant, session)

    if result.get('error') or len(result.get('tasks', [])) == 0:
        return None

    tasks = result['tasks']

    # Collect movement and fNIRS for all tasks
    movement_data = []
    fnirs_data = {f'ch_{i}': [] for i in range(0, 16, 2)}  # HbO channels only

    for task in tasks:
        raw_metrics = task.get('raw_metrics', {})

        # Get HMD velocity
        hmd_vel = raw_metrics.get('hmd_velocity_mean')
        if hmd_vel is None:
            continue

        # Get fNIRS channels
        fnirs_channels = raw_metrics.get('fnirs_channels', {})
        if not fnirs_channels:
            continue

        movement_data.append(hmd_vel)

        for ch_name, ch_value in fnirs_channels.items():
            if ch_name in fnirs_data:
                fnirs_data[ch_name].append(ch_value)

    if len(movement_data) < 3:  # Need at least 3 tasks for correlation
        return None

    # Debug: print data
    print(f"\n  DEBUG: Movement data (first 5): {movement_data[:5]}")
    print(f"  DEBUG: Ch_0 data (first 5): {fnirs_data['ch_0'][:5]}")
    print(f"  DEBUG: Movement std: {np.std(movement_data):.6f}")
    print(f"  DEBUG: Ch_0 std: {np.std(fnirs_data['ch_0']):.6f}")

    # Calculate correlation for each channel
    correlations = {}
    for ch_name, ch_values in fnirs_data.items():
        if len(ch_values) == len(movement_data) and len(ch_values) > 0:
            # Check for zero variance
            if np.std(ch_values) > 0 and np.std(movement_data) > 0:
                r, p = stats.pearsonr(movement_data, ch_values)
                correlations[ch_name] = {'r': r, 'p': p}
            else:
                correlations[ch_name] = {'r': np.nan, 'p': np.nan, 'zero_variance': True}

    return {
        'participant': participant,
        'session': session,
        'n_tasks': len(movement_data),
        'correlations': correlations
    }

def main():
    print("=" * 80)
    print("Movement-fNIRS Correlation Check")
    print("=" * 80)
    print()
    print("METHOD:")
    print("  - Use task-averaged HMD velocity and fNIRS values")
    print("  - Calculate correlation across ~8 tasks per session")
    print("  - Check if movement explains fNIRS signal\n")
    print("INTERPRETATION:")
    print("  |r| < 0.3: Movement not a concern ✓")
    print("  |r| 0.3-0.5: Weak movement correlation ⚠️")
    print("  |r| > 0.5: Movement confound present ❌")
    print()

    normalizer = BaselineNormalizer(preprocessing=False, hbo_only=True)
    participants = ['FAR1']  # Test with one participant first
    sessions = ['intervention_01']

    all_results = []

    for participant in participants:
        for session in sessions:
            print(f"\n{'='*80}")
            print(f"{participant} | {session}")
            print(f"{'='*80}")

            result = analyze_movement_correlation(participant, session, normalizer)

            if result is None:
                print("  ❌ Failed to extract data")
                continue

            all_results.append(result)

            print(f"  Tasks analyzed: {result['n_tasks']}")
            print(f"\n  Movement × fNIRS correlations:")

            correlations = result['correlations']
            for ch_name in sorted(correlations.keys()):
                r = correlations[ch_name]['r']
                p = correlations[ch_name]['p']

                # Flag if concerning
                flag = "❌" if abs(r) > 0.5 else "⚠️" if abs(r) > 0.3 else "✓"

                print(f"    {ch_name}: r={r:+.3f} (p={p:.3f}) {flag}")

    # Summary statistics
    print("\n" + "=" * 80)
    print("SUMMARY ACROSS ALL SESSIONS")
    print("=" * 80)

    if len(all_results) == 0:
        print("No data analyzed")
        return

    # Average absolute correlation per channel
    channel_corrs = {}
    for result in all_results:
        for ch_name, stats_dict in result['correlations'].items():
            if ch_name not in channel_corrs:
                channel_corrs[ch_name] = []
            channel_corrs[ch_name].append(abs(stats_dict['r']))

    print(f"\nAverage |r| across all sessions (n={len(all_results)}):")
    for ch_name in sorted(channel_corrs.keys()):
        avg_r = np.mean(channel_corrs[ch_name])
        flag = "❌" if avg_r > 0.5 else "⚠️" if avg_r > 0.3 else "✓"
        print(f"  {ch_name}: {avg_r:.3f} {flag}")

    overall_avg = np.mean([np.mean(vals) for vals in channel_corrs.values()])
    print(f"\nOverall average |r|: {overall_avg:.3f}")

    if overall_avg < 0.3:
        print("\n✅ CONCLUSION: Movement is NOT a major confound")
        print("   Your raw data approach is valid!")
    elif overall_avg < 0.5:
        print("\n⚠️  CONCLUSION: Weak movement correlation detected")
        print("   Consider adding HMD velocity as GLM regressor")
    else:
        print("\n❌ CONCLUSION: Strong movement confound present")
        print("   Need to regress out movement effects")

if __name__ == '__main__':
    main()
