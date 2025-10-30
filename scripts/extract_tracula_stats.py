"""
Extract comprehensive TRACULA tract data from stats text files
Includes CON network tracts (cingulum, ATR, uncinate)
"""
import pandas as pd
from pathlib import Path
import numpy as np

# Base data path
BASE_PATH = Path('/Users/anthonymachula/Documents/Flight')

# Participants with TRACULA data
PARTICIPANTS = ['FAR1', 'FAR3', 'FAR4']

# Measures to extract
MEASURES = ['FA', 'MD', 'RD', 'AD']

def extract_tract_measure(stats_file):
    """Extract PRE and POST values from a stats txt file"""
    try:
        with open(stats_file, 'r') as f:
            lines = f.readlines()

        # Line 0: headers (sub-001 sub-002)
        # Line 1: values we want (average values)
        if len(lines) < 2:
            return None, None

        values = lines[1].strip().split()
        if len(values) >= 2:
            pre_val = float(values[0])
            post_val = float(values[1])
            return pre_val, post_val

        return None, None
    except Exception as e:
        return None, None


def extract_all_tracts(participant):
    """Extract all tract data for a participant"""

    stats_path = BASE_PATH / participant / 'fMRI' / 'freesurfer' / 'subjects' / 'tracula_output' / 'stats'

    if not stats_path.exists():
        print(f"  Warning: {participant} - stats path not found")
        return []

    rows = []

    # Get all tract names by looking for FA files
    fa_files = list(stats_path.glob('*.FA_Avg.txt'))

    for fa_file in fa_files:
        # Extract tract name (e.g., lh.cbd from lh.cbd.avg16_syn_bbr.FA_Avg.txt)
        tract_name = fa_file.name.replace('.avg16_syn_bbr.FA_Avg.txt', '')

        # Extract all measures for this tract
        measures = {}
        for measure in MEASURES:
            measure_file = stats_path / f"{tract_name}.avg16_syn_bbr.{measure}_Avg.txt"
            if measure_file.exists():
                pre_val, post_val = extract_tract_measure(measure_file)
                measures[f'{measure}_pre'] = pre_val
                measures[f'{measure}_post'] = post_val

        # Create rows for PRE and POST
        if any(measures.values()):
            # PRE row
            pre_row = {
                'participant_id': participant,
                'tract': tract_name,
                'timepoint': 'PRE',
                'FA': measures.get('FA_pre'),
                'MD': measures.get('MD_pre'),
                'RD': measures.get('RD_pre'),
                'AD': measures.get('AD_pre')
            }
            rows.append(pre_row)

            # POST row
            post_row = {
                'participant_id': participant,
                'tract': tract_name,
                'timepoint': 'POST',
                'FA': measures.get('FA_post'),
                'MD': measures.get('MD_post'),
                'RD': measures.get('RD_post'),
                'AD': measures.get('AD_post')
            }
            rows.append(post_row)

    return rows


def main():
    """Extract all TRACULA data and save to CSV"""

    print("Extracting comprehensive TRACULA data from stats files...")
    print(f"Participants: {PARTICIPANTS}")
    print()

    all_data = []

    for participant in PARTICIPANTS:
        print(f"Processing {participant}...")
        rows = extract_all_tracts(participant)

        if rows:
            num_tracts = len(rows) // 2
            print(f"  ✓ Extracted {num_tracts} tracts")
            all_data.extend(rows)
        else:
            print(f"  ✗ No data found")
        print()

    # Create long-format DataFrame
    df_long = pd.DataFrame(all_data)

    print(f"\nTotal rows extracted: {len(df_long)}")
    print(f"Unique participants: {df_long['participant_id'].nunique()}")
    print(f"Unique tracts: {df_long['tract'].nunique()}")

    # Save long format
    output_long = BASE_PATH / 'behavioral_analysis' / 'data' / 'clinical' / 'dti_tracula_comprehensive.csv'
    df_long.to_csv(output_long, index=False)
    print(f"\n✅ Saved long-format to: {output_long}")

    # Create wide-format version
    print("\nCreating wide-format version...")

    wide_data = []

    for participant in df_long['participant_id'].unique():
        for tract in df_long['tract'].unique():
            pre_data = df_long[(df_long['participant_id'] == participant) &
                              (df_long['tract'] == tract) &
                              (df_long['timepoint'] == 'PRE')]
            post_data = df_long[(df_long['participant_id'] == participant) &
                               (df_long['tract'] == tract) &
                               (df_long['timepoint'] == 'POST')]

            if not pre_data.empty and not post_data.empty:
                pre = pre_data.iloc[0]
                post = post_data.iloc[0]

                row = {
                    'participant_id': participant,
                    'tract': tract,
                    'FA_pre': pre['FA'],
                    'FA_post': post['FA'],
                    'FA_change': post['FA'] - pre['FA'] if pd.notna(pre['FA']) and pd.notna(post['FA']) else np.nan,
                    'FA_percent_change': ((post['FA'] - pre['FA']) / pre['FA'] * 100) if pd.notna(pre['FA']) and pd.notna(post['FA']) and pre['FA'] != 0 else np.nan,
                    'MD_pre': pre['MD'],
                    'MD_post': post['MD'],
                    'MD_change': post['MD'] - pre['MD'] if pd.notna(pre['MD']) and pd.notna(post['MD']) else np.nan,
                    'MD_percent_change': ((post['MD'] - pre['MD']) / pre['MD'] * 100) if pd.notna(pre['MD']) and pd.notna(post['MD']) and pre['MD'] != 0 else np.nan,
                    'RD_pre': pre['RD'],
                    'RD_post': post['RD'],
                    'RD_change': post['RD'] - pre['RD'] if pd.notna(pre['RD']) and pd.notna(post['RD']) else np.nan,
                    'AD_pre': pre['AD'],
                    'AD_post': post['AD'],
                    'AD_change': post['AD'] - pre['AD'] if pd.notna(pre['AD']) and pd.notna(post['AD']) else np.nan,
                }
                wide_data.append(row)

    df_wide = pd.DataFrame(wide_data)

    output_wide = BASE_PATH / 'behavioral_analysis' / 'data' / 'clinical' / 'dti_tracula_comprehensive_wide.csv'
    df_wide.to_csv(output_wide, index=False)

    print(f"✅ Saved wide-format to: {output_wide}")
    print(f"\nWide format: {len(df_wide)} rows")

    # Show CON network tracts
    print("\n🧠 CON Network Tracts Found:")
    con_tracts = [t for t in df_long['tract'].unique() if any(x in t.lower() for x in ['cbd', 'cbv', 'atr', 'uf'])]
    for tract in sorted(con_tracts):
        print(f"  ✓ {tract}")

    print(f"\n📊 Summary:")
    print(f"  Total tracts: {df_long['tract'].nunique()}")
    print(f"  CON network tracts: {len(con_tracts)}")

    return df_long, df_wide


if __name__ == '__main__':
    df_long, df_wide = main()
