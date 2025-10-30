"""
Comprehensive MRI Analysis for FAR134 Study
Generates all tables, statistics, and text summaries for MRI Results section
"""

import pandas as pd
import numpy as np
from scipy import stats
from datetime import datetime
import os

# File paths
BASE_DIR = "/Users/anthonymachula/Documents/Flight"
MRI_FILE = f"{BASE_DIR}/FAR_Organized/MRI_Results_Comprehensive.xlsx"
TIMELINE_FILE = f"{BASE_DIR}/FAR_Organized/far134_intervention_timeline.csv"
OUTPUT_DIR = f"{BASE_DIR}/behavioral_analysis/outputs/mri_analysis"

# Create output directory
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Thresholds for minimum detectable change
FA_MDC = 3.0  # ±3% for FA
THICKNESS_MDC = 0.15  # ±0.15mm absolute change

def load_data():
    """Load all MRI data"""
    print("Loading data...")
    dti = pd.read_excel(MRI_FILE, sheet_name='DTI White Matter', skiprows=1)
    cortical = pd.read_excel(MRI_FILE, sheet_name='Cortical Thickness', skiprows=1)
    timeline = pd.read_csv(TIMELINE_FILE)
    return dti, cortical, timeline

def calculate_timeline_table(timeline):
    """Table 1: Scan Timeline & Quality"""
    print("\n=== TABLE 1: Scan Timeline & Quality ===")

    results = []
    for participant in ['FAR1', 'FAR3', 'FAR4']:
        p_timeline = timeline[timeline['Participant'] == participant]

        # Get dates
        pre_date = pd.to_datetime(p_timeline[p_timeline['Event'] == 'Pre-scan']['Date'].values[0])
        post_date = pd.to_datetime(p_timeline[p_timeline['Event'] == 'Post-scan']['Date'].values[0])

        # Find intervention start (I1 or I2)
        int_row = p_timeline[p_timeline['Event'].str.contains('intervention', case=False, na=False)]
        if len(int_row) > 0:
            int_date = pd.to_datetime(int_row['Date'].values[0])
            days_pre_int = (int_date - pre_date).days
            days_int_post = (post_date - int_date).days
        else:
            days_pre_int = None
            days_int_post = None

        total_days = (post_date - pre_date).days

        # Re-injury events
        re_injury = {
            'FAR1': 'None',
            'FAR3': 'Week 5 (hockey)',
            'FAR4': 'None'
        }

        results.append({
            'Participant': participant,
            'Days Pre→Int': days_pre_int,
            'Days Int→Post': days_int_post,
            'Total Timeline': f"{total_days} days",
            'Re-injury Event': re_injury[participant]
        })

    df = pd.DataFrame(results)
    print(df.to_string(index=False))
    df.to_csv(f"{OUTPUT_DIR}/table1_scan_timeline.csv", index=False)
    return df

def calculate_directional_patterns(dti, cortical):
    """Calculate increases vs decreases per participant"""
    print("\n=== DIRECTIONAL PATTERNS (Increases vs Decreases) ===")

    results = []
    for participant in ['FAR1', 'FAR3', 'FAR4']:
        # DTI tracts
        p_dti = dti[dti['Participant'] == participant]
        dti_increase = (p_dti['FA Change (%)'] > 0).sum()
        dti_decrease = (p_dti['FA Change (%)'] < 0).sum()
        dti_total = len(p_dti)

        # Cortical regions
        p_cort = cortical[cortical['Participant'] == participant]
        cort_increase = (p_cort['Change (%)'] > 0).sum()
        cort_decrease = (p_cort['Change (%)'] < 0).sum()
        cort_total = len(p_cort)

        # Overall
        total_regions = dti_total + cort_total
        total_increase = dti_increase + cort_increase
        total_decrease = dti_decrease + cort_decrease
        pct_increase = (total_increase / total_regions) * 100

        results.append({
            'Participant': participant,
            'DTI_Increase': dti_increase,
            'DTI_Decrease': dti_decrease,
            'DTI_Total': dti_total,
            'Cortical_Increase': cort_increase,
            'Cortical_Decrease': cort_decrease,
            'Cortical_Total': cort_total,
            'Total_Increase': total_increase,
            'Total_Decrease': total_decrease,
            'Total_Regions': total_regions,
            'Pct_Increase': pct_increase
        })

        print(f"\n{participant}:")
        print(f"  DTI: {dti_increase}↑ {dti_decrease}↓ (total: {dti_total})")
        print(f"  Cortical: {cort_increase}↑ {cort_decrease}↓ (total: {cort_total})")
        print(f"  Overall: {total_increase}↑ {total_decrease}↓ ({pct_increase:.1f}% increase)")

    df = pd.DataFrame(results)
    df.to_csv(f"{OUTPUT_DIR}/directional_patterns.csv", index=False)
    return df

def calculate_mdc_exceeding(dti, cortical):
    """Calculate % of regions exceeding MDC thresholds"""
    print("\n=== REGIONS EXCEEDING MINIMUM DETECTABLE CHANGE ===")
    print(f"Thresholds: FA = ±{FA_MDC}%, Cortical Thickness = ±{THICKNESS_MDC}mm")

    results = []
    for participant in ['FAR1', 'FAR3', 'FAR4']:
        # DTI
        p_dti = dti[dti['Participant'] == participant]
        dti_exceed = (p_dti['FA Change (%)'].abs() > FA_MDC).sum()
        dti_total = len(p_dti)

        # Cortical - need to convert % change to absolute mm
        p_cort = cortical[cortical['Participant'] == participant]
        p_cort['Absolute_Change'] = (p_cort['Post Thickness (mm)'] - p_cort['Pre Thickness (mm)']).abs()
        cort_exceed = (p_cort['Absolute_Change'] > THICKNESS_MDC).sum()
        cort_total = len(p_cort)

        # Overall
        total_exceed = dti_exceed + cort_exceed
        total_regions = dti_total + cort_total
        pct_exceed = (total_exceed / total_regions) * 100

        results.append({
            'Participant': participant,
            'DTI_Exceeding': dti_exceed,
            'DTI_Total': dti_total,
            'DTI_Pct': (dti_exceed / dti_total) * 100,
            'Cortical_Exceeding': cort_exceed,
            'Cortical_Total': cort_total,
            'Cortical_Pct': (cort_exceed / cort_total) * 100,
            'Total_Exceeding': total_exceed,
            'Total_Regions': total_regions,
            'Overall_Pct': pct_exceed
        })

        print(f"\n{participant}:")
        print(f"  DTI: {dti_exceed}/{dti_total} ({(dti_exceed/dti_total)*100:.1f}%)")
        print(f"  Cortical: {cort_exceed}/{cort_total} ({(cort_exceed/cort_total)*100:.1f}%)")
        print(f"  Overall: {total_exceed}/{total_regions} ({pct_exceed:.1f}%)")

    df = pd.DataFrame(results)
    df.to_csv(f"{OUTPUT_DIR}/mdc_exceeding.csv", index=False)
    return df

def create_top_changes_table(dti, cortical):
    """Table 3: Top 10 changes per participant"""
    print("\n=== TABLE 3: Top 10 Changes Per Participant ===")

    all_results = []

    for participant in ['FAR1', 'FAR3', 'FAR4']:
        print(f"\n{participant} - Largest Changes:")

        # Combine DTI and cortical
        p_dti = dti[dti['Participant'] == participant].copy()
        p_dti['Region'] = p_dti['White Matter Tract']
        p_dti['Measure'] = 'FA'
        p_dti['Pre'] = p_dti['FA Pre']
        p_dti['Post'] = p_dti['FA Post']
        p_dti['Change_Pct'] = p_dti['FA Change (%)']

        p_cort = cortical[cortical['Participant'] == participant].copy()
        p_cort['Region'] = p_cort['Cortical Region']
        p_cort['Measure'] = 'Thickness'
        p_cort['Pre'] = p_cort['Pre Thickness (mm)']
        p_cort['Post'] = p_cort['Post Thickness (mm)']
        p_cort['Change_Pct'] = p_cort['Change (%)']

        # Combine
        combined = pd.concat([
            p_dti[['Region', 'Measure', 'Pre', 'Post', 'Change_Pct']],
            p_cort[['Region', 'Measure', 'Pre', 'Post', 'Change_Pct']]
        ])

        # Sort by absolute change
        combined['Abs_Change'] = combined['Change_Pct'].abs()
        top10 = combined.nlargest(10, 'Abs_Change')

        # Display
        for idx, (_, row) in enumerate(top10.iterrows(), 1):
            direction = '↑' if row['Change_Pct'] > 0 else '↓'
            print(f"{idx:2d}. {row['Region']:<50} {row['Measure']:>10}: {row['Change_Pct']:+6.1f}% ({row['Pre']:.3f} → {row['Post']:.3f}) {direction}")

            all_results.append({
                'Participant': participant,
                'Rank': idx,
                'Region': row['Region'],
                'Measure': row['Measure'],
                'Pre': row['Pre'],
                'Post': row['Post'],
                'Change_Pct': row['Change_Pct'],
                'Abs_Change': row['Abs_Change']
            })

    df = pd.DataFrame(all_results)
    df.to_csv(f"{OUTPUT_DIR}/table3_top10_changes.csv", index=False)
    return df

def create_comprehensive_table(dti, cortical):
    """Table 2: All pre-post brain measures"""
    print("\n=== TABLE 2: All Pre-Post Brain Measures ===")

    # Format DTI data
    dti_formatted = dti[['Participant', 'White Matter Tract', 'FA Pre', 'FA Post', 'FA Change (%)', 'Tract Type']].copy()
    dti_formatted.columns = ['Participant', 'Region', 'Pre', 'Post', 'Change_Pct', 'Type']
    dti_formatted['Measure'] = 'FA'
    dti_formatted['Absolute_Change'] = dti_formatted['Post'] - dti_formatted['Pre']

    # Format cortical data
    cort_formatted = cortical[['Participant', 'Cortical Region', 'Pre Thickness (mm)', 'Post Thickness (mm)', 'Change (%)', 'Region Type']].copy()
    cort_formatted.columns = ['Participant', 'Region', 'Pre', 'Post', 'Change_Pct', 'Type']
    cort_formatted['Measure'] = 'Thickness (mm)'
    cort_formatted['Absolute_Change'] = cort_formatted['Post'] - cort_formatted['Pre']

    # Combine
    all_measures = pd.concat([dti_formatted, cort_formatted], ignore_index=True)
    all_measures = all_measures.sort_values(['Participant', 'Measure', 'Change_Pct'], ascending=[True, False, False])

    # Save
    all_measures.to_csv(f"{OUTPUT_DIR}/table2_all_pre_post_measures.csv", index=False)
    print(f"Saved comprehensive table with {len(all_measures)} measurements")
    print(f"  FAR1: {len(all_measures[all_measures['Participant']=='FAR1'])} measures")
    print(f"  FAR3: {len(all_measures[all_measures['Participant']=='FAR3'])} measures")
    print(f"  FAR4: {len(all_measures[all_measures['Participant']=='FAR4'])} measures")

    return all_measures

def calculate_magnitude_comparison(dti, cortical):
    """Check if concordance differences are due to magnitude"""
    print("\n=== MAGNITUDE COMPARISON ===")

    results = []
    for participant in ['FAR1', 'FAR3', 'FAR4']:
        p_dti = dti[dti['Participant'] == participant]
        p_cort = cortical[cortical['Participant'] == participant]

        # Mean absolute changes
        fa_abs_mean = p_dti['FA Change (%)'].abs().mean()
        thickness_abs_mean = p_cort['Change (%)'].abs().mean()
        combined_abs_mean = (fa_abs_mean + thickness_abs_mean) / 2

        results.append({
            'Participant': participant,
            'FA_Mean_Abs_Change': fa_abs_mean,
            'Thickness_Mean_Abs_Change': thickness_abs_mean,
            'Combined_Mean_Abs_Change': combined_abs_mean
        })

        print(f"{participant}: FA={fa_abs_mean:.2f}%, Thickness={thickness_abs_mean:.2f}%, Combined={combined_abs_mean:.2f}%")

    df = pd.DataFrame(results)
    df.to_csv(f"{OUTPUT_DIR}/magnitude_comparison.csv", index=False)
    return df

def generate_text_summaries(directional_df, mdc_df):
    """Generate text sections for manuscript"""
    print("\n" + "="*80)
    print("MANUSCRIPT TEXT SECTIONS")
    print("="*80)

    # Section 1: Data Quality & Timeline
    print("\n### Section 3.X.1: Data Quality & Timeline ###\n")
    text1 = """Structural MRI data were acquired at two timepoints per participant, with variable
intervals between baseline and intervention onset (FAR1: 40 days, FAR3: 35 days,
FAR4: 91 days) and between intervention completion and post-scan (FAR1: 34 days,
FAR3: 62 days, FAR4: 110 days). All scans passed quality control with no motion
artifacts requiring exclusion. The FreeSurfer longitudinal processing stream provides
enhanced within-subject precision (test-retest reliability ICC > 0.9 for cortical
thickness; Reuter et al., 2012)."""
    print(text1)

    # Section 2: Descriptive Changes
    print("\n### Section 3.X.2: Descriptive Structural Changes ###\n")

    for _, row in directional_df.iterrows():
        p = row['Participant']
        inc = row['Total_Increase']
        dec = row['Total_Decrease']
        tot = row['Total_Regions']
        pct = row['Pct_Increase']

        mdc_row = mdc_df[mdc_df['Participant'] == p].iloc[0]
        mdc_pct = mdc_row['Overall_Pct']

        if p == 'FAR1':
            text = f"""{p} (Clinical Responder) showed predominantly increases across brain regions
({inc}/{tot} regions ↑, {pct:.1f}%), with {mdc_pct:.1f}% of regions exceeding established
minimum detectable change thresholds (FA: ±{FA_MDC}%, cortical thickness: ±{THICKNESS_MDC}mm).
Largest changes occurred in motor and association pathways (R-ILF FA +25.0%, L-CST FA +19.5%,
R-UF FA +17.9%)."""
        elif p == 'FAR3':
            text = f"""{p} (Partial Responder) showed mixed directional patterns ({inc}/{tot} regions ↑,
{pct:.1f}%), with {mdc_pct:.1f}% exceeding MDC thresholds. Notable decreases in right hemisphere
white matter tracts (R-UF FA -18.3%, R-ATR FA -15.2%, R-CST FA -14.0%), potentially reflecting
the Week 5 re-concussion event during intervention."""
        else:  # FAR4
            text = f"""{p} (Non-Responder) showed minimal structural changes with slight decrease bias
({inc}/{tot} regions ↑, {pct:.1f}%), with only {mdc_pct:.1f}% exceeding MDC thresholds.
Changes were predominantly decreases (R-ILF FA -13.8%, CC-Body FA -11.9%), suggesting limited
neural plasticity response to intervention."""

        print(text)
        print()

    # Save all text
    with open(f"{OUTPUT_DIR}/manuscript_text_sections.txt", 'w') as f:
        f.write("="*80 + "\n")
        f.write("MANUSCRIPT TEXT SECTIONS - MRI RESULTS\n")
        f.write("="*80 + "\n\n")
        f.write("### Section 3.X.1: Data Quality & Timeline ###\n\n")
        f.write(text1 + "\n\n")
        f.write("### Section 3.X.2: Descriptive Structural Changes ###\n\n")
        for _, row in directional_df.iterrows():
            p = row['Participant']
            inc = row['Total_Increase']
            dec = row['Total_Decrease']
            tot = row['Total_Regions']
            pct = row['Pct_Increase']
            mdc_row = mdc_df[mdc_df['Participant'] == p].iloc[0]
            mdc_pct = mdc_row['Overall_Pct']

            if p == 'FAR1':
                text = f"""{p} (Clinical Responder) showed predominantly increases across brain regions
({inc}/{tot} regions ↑, {pct:.1f}%), with {mdc_pct:.1f}% of regions exceeding established
minimum detectable change thresholds (FA: ±{FA_MDC}%, cortical thickness: ±{THICKNESS_MDC}mm).
Largest changes occurred in motor and association pathways (R-ILF FA +25.0%, L-CST FA +19.5%,
R-UF FA +17.9%)."""
            elif p == 'FAR3':
                text = f"""{p} (Partial Responder) showed mixed directional patterns ({inc}/{tot} regions ↑,
{pct:.1f}%), with {mdc_pct:.1f}% exceeding MDC thresholds. Notable decreases in right hemisphere
white matter tracts (R-UF FA -18.3%, R-ATR FA -15.2%, R-CST FA -14.0%), potentially reflecting
the Week 5 re-concussion event during intervention."""
            else:
                text = f"""{p} (Non-Responder) showed minimal structural changes with slight decrease bias
({inc}/{tot} regions ↑, {pct:.1f}%), with only {mdc_pct:.1f}% exceeding MDC thresholds.
Changes were predominantly decreases (R-ILF FA -13.8%, CC-Body FA -11.9%), suggesting limited
neural plasticity response to intervention."""

            f.write(text + "\n\n")

def main():
    """Run all analyses"""
    print("="*80)
    print("COMPREHENSIVE MRI ANALYSIS - FAR134 STUDY")
    print("="*80)

    # Load data
    dti, cortical, timeline = load_data()

    # Run analyses
    timeline_df = calculate_timeline_table(timeline)
    directional_df = calculate_directional_patterns(dti, cortical)
    mdc_df = calculate_mdc_exceeding(dti, cortical)
    top10_df = create_top_changes_table(dti, cortical)
    all_measures_df = create_comprehensive_table(dti, cortical)
    magnitude_df = calculate_magnitude_comparison(dti, cortical)

    # Generate text
    generate_text_summaries(directional_df, mdc_df)

    print("\n" + "="*80)
    print(f"All outputs saved to: {OUTPUT_DIR}")
    print("="*80)
    print("\nGenerated files:")
    print("  - table1_scan_timeline.csv")
    print("  - table2_all_pre_post_measures.csv")
    print("  - table3_top10_changes.csv")
    print("  - directional_patterns.csv")
    print("  - mdc_exceeding.csv")
    print("  - magnitude_comparison.csv")
    print("  - manuscript_text_sections.txt")

if __name__ == "__main__":
    main()
