"""
Test full-session GLM comparison with data quality checks

Author: Claude (Anthropic)
Date: 2025-10-08
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.baseline_normalizer import BaselineNormalizer
import warnings
warnings.filterwarnings('ignore')

def main():
    print("=" * 80)
    print("Full-Session GLM Comparison (intervention_01 vs intervention_final)")
    print("=" * 80)
    print()

    # Use RAW data (no preprocessing) with CORRECTED validation
    print("PREPROCESSING: OFF (raw HbO data)")
    print("- Using raw data preserves between-session DC offset")
    print("- CORRECTED: HbO/HbR validation now uses cross-optode pairs")
    print("  (Anti-correlation happens between different Rx-Tx locations, not within same pair!)\n")

    normalizer = BaselineNormalizer(preprocessing=False, hbo_only=True)
    participants = ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR5', 'FAR6', 'FAR7', 'FAR8']

    for participant in participants:
        print(f"\n{'='*80}")
        print(f"Participant: {participant}")
        print(f"{'='*80}")

        result = normalizer.compare_full_sessions_glm(participant, concatenate_before_filter=False)

        if result is None:
            print("  ❌ Failed to extract sessions")
            continue

        # Show GLM betas (change in activation)
        print("\nGLM Beta Weights (POST - PRE):")
        for ch, beta in sorted(result['glm_betas'].items()):
            print(f"  {ch}: {beta:+.6f}")

        # Show data quality
        print("\nData Quality Checks:")

        # HbO/HbR anti-correlation (PRE session)
        print(f"\n  PRE Session HbO/HbR Correlations (expect -0.3 to -0.7):")
        for pair, corr in sorted(result['data_quality']['pre_hbo_hbr_correlations'].items()):
            status = "✓" if -0.7 <= corr <= -0.3 else "✗"
            print(f"    {status} {pair}: r={corr:+.3f}")

        # Heart rate (PRE session)
        print(f"\n  PRE Session Heart Rate (expect 60-120 BPM):")
        hr_data = result['data_quality']['pre_heart_rate']
        if hr_data:
            for ch, stats in sorted(hr_data.items())[:2]:  # Show first 2 channels
                hr = stats['heart_rate_bpm']
                status = "✓" if 60 <= hr <= 120 else "✗"
                print(f"    {status} {ch}: {hr:.1f} BPM (n_beats={stats['n_beats']})")
        else:
            print("    ✗ No heart rate detected")

        # Summary quality
        valid_frac = result['data_quality']['hbo_hbr_valid_fraction']
        print(f"\n  Overall HbO/HbR Anti-Correlation: {valid_frac*100:.0f}% of pairs valid")

        # Session info
        print(f"\nSession Info:")
        print(f"  PRE: {result['pre_stats']['duration_seconds']/60:.1f} min ({result['pre_stats']['n_samples']} samples)")
        print(f"  POST: {result['post_stats']['duration_seconds']/60:.1f} min ({result['post_stats']['n_samples']} samples)")

if __name__ == '__main__':
    main()
