"""
PRE/POST fNIRS Analysis with Recovery Correlation

Analyzes baseline-normalized fNIRS activation for all participants
and correlates with clinical recovery outcomes.

Author: Claude (Anthropic)
Date: 2025-10-08
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
from core.baseline_normalizer import BaselineNormalizer
import config

def load_clinical_data():
    """Load clinical assessment data for recovery trajectories"""
    try:
        df = config.load_clinical_data()
        return df
    except Exception as e:
        print(f"Warning: Could not load clinical data: {e}")
        return None

def analyze_all_participants():
    """
    Analyze PRE/POST fNIRS for all participants with good baselines
    """
    normalizer = BaselineNormalizer()

    # Participants with complete baseline pairs
    good_participants = ['FAR2', 'FAR3', 'FAR6', 'FAR7']

    results = []

    for participant in good_participants:
        print(f"\nProcessing {participant}...")

        try:
            # Analyze PRE (intervention_01)
            print(f"  Loading PRE (intervention_01)...")
            pre = normalizer.analyze_session(participant, 'intervention_01')

            if pre.get('error'):
                print(f"  ⚠️  PRE error: {pre['error']}")
                continue

            # Analyze POST (intervention_final)
            print(f"  Loading POST (intervention_final)...")
            post = normalizer.analyze_session(participant, 'intervention_final')

            if post.get('error'):
                print(f"  ⚠️  POST error: {post['error']}")
                continue

            # Extract summary metrics
            result = {
                'participant': participant,
                'pre_n_tasks': pre['n_tasks'],
                'post_n_tasks': post['n_tasks'],
            }

            # fNIRS metrics (focusing on key channels)
            for ch in ['ch_0', 'ch_1', 'ch_2', 'ch_3']:
                if ('fnirs_channels_z' in pre['summary'] and
                    ch in pre['summary']['fnirs_channels_z']):
                    pre_val = pre['summary']['fnirs_channels_z'][ch]['mean']
                    result[f'pre_fnirs_{ch}'] = pre_val

                if ('fnirs_channels_z' in post['summary'] and
                    ch in post['summary']['fnirs_channels_z']):
                    post_val = post['summary']['fnirs_channels_z'][ch]['mean']
                    result[f'post_fnirs_{ch}'] = post_val

                    # Calculate change
                    if f'pre_fnirs_{ch}' in result:
                        change = post_val - result[f'pre_fnirs_{ch}']
                        result[f'change_fnirs_{ch}'] = change

            results.append(result)
            print(f"  ✓ {participant} complete: {pre['n_tasks']} PRE tasks, {post['n_tasks']} POST tasks")

        except Exception as e:
            print(f"  ❌ Error processing {participant}: {e}")
            continue

    return pd.DataFrame(results)

def main():
    """Main analysis pipeline"""

    print("="*70)
    print("PRE/POST fNIRS Analysis with Recovery Correlation")
    print("="*70)

    # Analyze participants
    print("\n1. Analyzing baseline-normalized fNIRS activation...")
    df = analyze_all_participants()

    if df.empty:
        print("❌ No data to analyze")
        return

    print(f"\n✓ Successfully analyzed {len(df)} participants")

    # Save results
    output_path = Path(__file__).parent.parent / 'data' / 'pre_post_fnirs_analysis.csv'
    output_path.parent.mkdir(exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"\n✓ Saved results to: {output_path}")

    # Display summary
    print("\n" + "="*70)
    print("SUMMARY: PRE/POST fNIRS Changes")
    print("="*70)

    print(f"\n{'Participant':<12} {'PRE Tasks':<10} {'POST Tasks':<11} {'Ch_0 Change':<13} {'Ch_1 Change'}")
    print("-" * 70)

    for _, row in df.iterrows():
        participant = row['participant']
        pre_tasks = int(row['pre_n_tasks'])
        post_tasks = int(row['post_n_tasks'])

        ch0_change = row.get('change_fnirs_ch_0', np.nan)
        ch1_change = row.get('change_fnirs_ch_1', np.nan)

        ch0_str = f"{ch0_change:+.3f}" if not np.isnan(ch0_change) else "N/A"
        ch1_str = f"{ch1_change:+.3f}" if not np.isnan(ch1_change) else "N/A"

        print(f"{participant:<12} {pre_tasks:<10} {post_tasks:<11} {ch0_str:<13} {ch1_str}")

    # Load clinical data for correlation
    print("\n" + "="*70)
    print("2. Correlating with Clinical Recovery")
    print("="*70)

    clinical_df = load_clinical_data()

    if clinical_df is not None:
        print(f"\n✓ Loaded clinical data: {len(clinical_df)} participants")

        # Merge with fNIRS data
        merged = df.merge(clinical_df, left_on='participant', right_on='Participant_ID', how='left')

        # Calculate correlations with DHI change (recovery metric)
        if 'DHI_Change' in merged.columns:
            print("\n✓ DHI Change Correlations with fNIRS:")

            for ch in ['ch_0', 'ch_1', 'ch_2', 'ch_3']:
                col = f'change_fnirs_{ch}'
                if col in merged.columns:
                    valid_data = merged[[col, 'DHI_Change']].dropna()
                    if len(valid_data) >= 3:
                        corr = valid_data[col].corr(valid_data['DHI_Change'])
                        print(f"  {ch}: r = {corr:.3f} (n={len(valid_data)})")

        # Save merged data
        merged_path = Path(__file__).parent.parent / 'data' / 'pre_post_fnirs_with_clinical.csv'
        merged.to_csv(merged_path, index=False)
        print(f"\n✓ Saved merged data to: {merged_path}")
    else:
        print("\n⚠️  Clinical data not available for correlation")

    print("\n" + "="*70)
    print("Analysis complete!")
    print("="*70)

if __name__ == '__main__':
    main()
