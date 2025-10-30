"""
Analyze FA vs MD concordance to assess quality of white matter changes
Shows whether FA and MD move in coordinated healthy directions
"""

import pandas as pd
import numpy as np

# File paths
BASE_DIR = "/Users/anthonymachula/Documents/Flight"
MRI_FILE = f"{BASE_DIR}/FAR_Organized/MRI_Results_Comprehensive.xlsx"
OUTPUT_DIR = f"{BASE_DIR}/behavioral_analysis/outputs/mri_analysis"

def analyze_fa_md_concordance():
    """
    Categorize each white matter tract based on FA and MD change directions

    Categories:
    - True Improvement: FA↑ AND MD↓ (both healthy directions)
    - Mixed Positive: FA↑ AND MD↑ (FA good, MD bad)
    - Mixed Negative: FA↓ AND MD↓ (both declining)
    - True Worsening: FA↓ AND MD↑ (both unhealthy)
    """

    print("="*70)
    print("FA vs MD CONCORDANCE ANALYSIS")
    print("="*70)

    # Load DTI data
    dti = pd.read_excel(MRI_FILE, sheet_name='DTI White Matter', skiprows=1)

    results = []
    tract_details = []  # Move outside loop to accumulate all participants

    for participant in ['FAR1', 'FAR3', 'FAR4']:
        p_dti = dti[dti['Participant'] == participant]

        # Categorize each tract
        true_improvement = 0
        mixed_positive = 0
        mixed_negative = 0
        true_worsening = 0

        for _, row in p_dti.iterrows():
            fa_change = row['FA Change (%)']
            md_change = row['MD Change (%)']
            tract = row['White Matter Tract']

            # Determine category
            if fa_change > 0 and md_change < 0:
                category = "True Improvement"
                true_improvement += 1
            elif fa_change > 0 and md_change > 0:
                category = "Mixed Positive"
                mixed_positive += 1
            elif fa_change < 0 and md_change < 0:
                category = "Mixed Negative"
                mixed_negative += 1
            else:  # fa_change < 0 and md_change > 0
                category = "True Worsening"
                true_worsening += 1

            tract_details.append({
                'Participant': participant,
                'Tract': tract,
                'FA_Change_%': fa_change,
                'MD_Change_%': md_change,
                'Category': category
            })

        results.append({
            'Participant': participant,
            'True_Improvement': true_improvement,
            'Mixed_Positive': mixed_positive,
            'Mixed_Negative': mixed_negative,
            'True_Worsening': true_worsening,
            'Total_Tracts': len(p_dti)
        })

        print(f"\n{participant}:")
        print(f"  True Improvement (FA↑ MD↓): {true_improvement}/{len(p_dti)}")
        print(f"  Mixed Positive (FA↑ MD↑):   {mixed_positive}/{len(p_dti)}")
        print(f"  Mixed Negative (FA↓ MD↓):   {mixed_negative}/{len(p_dti)}")
        print(f"  True Worsening (FA↓ MD↑):   {true_worsening}/{len(p_dti)}")
        print(f"  Quality Score: {true_improvement/len(p_dti)*100:.1f}% true improvement")

    # Save results
    summary_df = pd.DataFrame(results)
    summary_df.to_csv(f"{OUTPUT_DIR}/fa_md_concordance_summary.csv", index=False)
    print(f"\nSaved: {OUTPUT_DIR}/fa_md_concordance_summary.csv")

    details_df = pd.DataFrame(tract_details)
    details_df.to_csv(f"{OUTPUT_DIR}/fa_md_concordance_details.csv", index=False)
    print(f"Saved: {OUTPUT_DIR}/fa_md_concordance_details.csv")

    print("\n" + "="*70)
    print("INTERPRETATION:")
    print("="*70)
    print("True Improvement = FA↑ (better integrity) AND MD↓ (better organization)")
    print("This indicates coordinated, healthy neuroplastic changes")
    print("Higher % = better quality response to intervention")

    return summary_df, details_df

if __name__ == "__main__":
    analyze_fa_md_concordance()
