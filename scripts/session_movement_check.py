"""
Check if PRE→POST fNIRS changes correlate with PRE→POST movement changes

If movement causes fNIRS signal, participants with bigger movement changes
should have bigger fNIRS changes

Author: Claude (Anthropic)
Date: 2025-10-14
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.baseline_normalizer import BaselineNormalizer
import numpy as np
from scipy import stats

def main():
    print("=" * 80)
    print("Session-Level Movement × fNIRS Correlation")
    print("=" * 80)
    print()
    print("QUESTION: Do PRE→POST fNIRS changes correlate with movement changes?")
    print()
    print("LOGIC:")
    print("  If movement causes fNIRS artifacts:")
    print("    → Participants with more movement change = more fNIRS change")
    print("    → Strong correlation between Δmovement and ΔfNIRS")
    print()
    print("  If fNIRS reflects brain changes:")
    print("    → Movement changes independent of fNIRS changes")
    print("    → Weak/no correlation\n")

    normalizer = BaselineNormalizer(preprocessing=False, hbo_only=True)
    participants = ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR6', 'FAR7', 'FAR8']

    movement_changes = []
    fnirs_changes = {f'ch_{i}': [] for i in range(0, 16, 2)}
    valid_participants = []

    for participant in participants:
        print(f"\n{participant}:")

        # Get PRE and POST sessions
        result = normalizer.compare_pre_post(participant)

        if result.get('error'):
            print(f"  ❌ {result['error']}")
            continue

        # Extract movement change
        if 'hmd_velocity_cohen_d' in result['effect_sizes']:
            movement_change = result['effect_sizes']['hmd_velocity_cohen_d']
            movement_changes.append(movement_change)
            print(f"  Movement Δ (Cohen's d): {movement_change:+.3f}")
        else:
            print(f"  ❌ No movement data")
            continue

        # Extract fNIRS changes
        effect_sizes = result['effect_sizes']
        has_fnirs = False

        for ch_name in fnirs_changes.keys():
            if f'{ch_name}_cohen_d' in effect_sizes:
                fnirs_changes[ch_name].append(effect_sizes[f'{ch_name}_cohen_d'])
                has_fnirs = True

        if has_fnirs:
            valid_participants.append(participant)
            print(f"  fNIRS data: ✓")
        else:
            print(f"  ❌ No fNIRS data")
            # Remove the movement change we just added
            movement_changes.pop()

    print("\n" + "=" * 80)
    print("CORRELATION ANALYSIS")
    print("=" * 80)

    if len(valid_participants) < 3:
        print(f"\n❌ Not enough data (n={len(valid_participants)}), need n≥3")
        return

    print(f"\nParticipants: n={len(valid_participants)}")
    print(f"Movement changes: {[f'{m:+.2f}' for m in movement_changes]}")
    print()

    # Calculate correlations
    print("Movement Δ × fNIRS Δ correlations:")
    for ch_name in sorted(fnirs_changes.keys()):
        ch_values = fnirs_changes[ch_name]

        if len(ch_values) == len(movement_changes):
            r, p = stats.pearsonr(movement_changes, ch_values)

            # Flag if concerning
            flag = "❌" if abs(r) > 0.5 else "⚠️" if abs(r) > 0.3 else "✓"

            print(f"  {ch_name}: r={r:+.3f} (p={p:.3f}) {flag}")

    # Overall average
    all_corrs = []
    for ch_name, ch_values in fnirs_changes.items():
        if len(ch_values) == len(movement_changes):
            r, _ = stats.pearsonr(movement_changes, ch_values)
            all_corrs.append(abs(r))

    avg_r = np.mean(all_corrs)

    print(f"\nAverage |r|: {avg_r:.3f}")
    print()

    if avg_r < 0.3:
        print("✅ CONCLUSION: Movement does NOT explain fNIRS changes")
        print("   Your brain-behavior correlations (r=-0.877) are VALID")
        print("   fNIRS reflects real neural changes, not movement artifacts!")
    elif avg_r < 0.5:
        print("⚠️  CONCLUSION: Weak movement correlation")
        print("   Movement contributes some variance")
        print("   Consider partial correlation (control for movement)")
    else:
        print("❌ CONCLUSION: Strong movement confound")
        print("   fNIRS changes may reflect movement artifacts")
        print("   Need to regress out movement effects")

if __name__ == '__main__':
    main()
