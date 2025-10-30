"""
Test task-averaged GLM approach (averaging betas across VR tasks)
This may reproduce the strong correlations (r=-0.835) seen previously

Author: Claude (Anthropic)
Date: 2025-10-08
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.baseline_normalizer import BaselineNormalizer
import numpy as np
import warnings
warnings.filterwarnings('ignore')

def main():
    print("=" * 80)
    print("Task-Averaged GLM Comparison (intervention_01 vs intervention_final)")
    print("=" * 80)
    print()
    print("METHOD: Average GLM betas across individual VR tasks")
    print("- PRE: intervention_01 tasks averaged")
    print("- POST: intervention_final tasks averaged")
    print("- CHANGE: POST - PRE for each channel\n")

    normalizer = BaselineNormalizer(preprocessing=False, hbo_only=True)
    participants = ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR5', 'FAR6', 'FAR7', 'FAR8']

    results = {}

    for participant in participants:
        print(f"\n{'='*80}")
        print(f"Participant: {participant}")
        print(f"{'='*80}")

        # Extract PRE session (intervention_01)
        try:
            pre_result = normalizer.analyze_session(participant, 'intervention_01')
            if pre_result.get('error'):
                print(f"  ❌ PRE failed: {pre_result['error']}")
                continue
        except Exception as e:
            print(f"  ❌ PRE failed: {e}")
            continue

        # Extract POST session (intervention_final)
        try:
            post_result = normalizer.analyze_session(participant, 'intervention_final')
            if post_result.get('error'):
                print(f"  ❌ POST failed: {post_result['error']}")
                continue
        except Exception as e:
            print(f"  ❌ POST failed: {e}")
            continue

        # Get task-averaged GLM betas
        pre_summary = pre_result.get('summary', {})
        post_summary = post_result.get('summary', {})

        pre_glm = pre_summary.get('fnirs_glm_mean', {})
        post_glm = post_summary.get('fnirs_glm_mean', {})

        if not pre_glm or not post_glm:
            print("  ❌ Failed to extract GLM betas")
            continue

        # Calculate PRE→POST change
        glm_change = {}
        for ch in pre_glm.keys():
            if ch in post_glm:
                glm_change[ch] = post_glm[ch] - pre_glm[ch]

        results[participant] = {
            'pre_glm': pre_glm,
            'post_glm': post_glm,
            'glm_change': glm_change,
            'pre_n_tasks': pre_result['n_tasks'],
            'post_n_tasks': post_result['n_tasks']
        }

        print(f"\n  PRE: {pre_result['n_tasks']} tasks, POST: {post_result['n_tasks']} tasks")
        print(f"\n  Task-Averaged GLM Change (POST - PRE):")
        for ch, change in sorted(glm_change.items()):
            print(f"    {ch}: {change:+.6f} (PRE={pre_glm[ch]:.3f}, POST={post_glm[ch]:.3f})")

    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"\nSuccessfully extracted {len(results)}/{len(participants)} participants")

    # Calculate cross-participant correlation
    if len(results) >= 2:
        print("\nCross-participant correlation (how similar are brain changes?):")
        all_changes = []
        for p, data in results.items():
            changes = [data['glm_change'][ch] for ch in sorted(data['glm_change'].keys())]
            all_changes.append(changes)

        all_changes = np.array(all_changes)
        corr_matrix = np.corrcoef(all_changes)

        # Get average correlation (excluding diagonal)
        mask = ~np.eye(len(corr_matrix), dtype=bool)
        avg_corr = corr_matrix[mask].mean()
        print(f"  Average r = {avg_corr:.3f}")
        print(f"  Interpretation: {'Similar patterns' if avg_corr > 0.3 else 'Individual patterns'}")

if __name__ == '__main__':
    main()
