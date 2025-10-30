"""
Extract comprehensive TRACULA tract data for all participants
Includes CON network tracts (cingulum, ATR, uncinate)
"""
import pandas as pd
from pathlib import Path
import numpy as np

# Base data path
BASE_PATH = Path('/Users/anthonymachula/Documents/Flight')

# Participants with TRACULA data
PARTICIPANTS = ['FAR1', 'FAR3', 'FAR4']

# Timepoints
TIMEPOINTS = {
    'sub-001': 'PRE',
    'sub-002': 'POST'
}

def extract_tract_stats(participant, subject):
    """Extract tract statistics from TRACULA pathstats.overall.txt files"""

    tracula_path = BASE_PATH / participant / 'fMRI' / 'freesurfer' / 'subjects' / 'tracula_output' / subject / 'dpath'

    if not tracula_path.exists():
        print(f"  Warning: {participant}/{subject} - tracula path not found")
        return []

    rows = []

    # Get all tract directories
    tract_dirs = [d for d in tracula_path.iterdir() if d.is_dir()]

    for tract_dir in tract_dirs:
        tract_name = tract_dir.name.replace('_avg16_syn_bbr', '')

        # Look for pathstats.overall.txt
        stats_file = tract_dir / 'pathstats.overall.txt'

        if not stats_file.exists():
            continue

        # Parse the stats file
        try:
            with open(stats_file, 'r') as f:
                lines = f.readlines()

            # TRACULA stats files have this format:
            # # Title Pathway Statistics
            # ...
            # # ColHeaders Count_Vox AD_Avg AD_Avg_Weight AD_Avg_Center ... FA_Avg ... MD_Avg ... RD_Avg ...
            # <values>

            # Find the data line (skip comments)
            data_line = None
            header_line = None

            for line in lines:
                if line.startswith('# ColHeaders'):
                    header_line = line.replace('# ColHeaders', '').strip().split()
                elif not line.startswith('#') and line.strip():
                    data_line = line.strip().split()
                    break

            if data_line and header_line:
                # Create a dict from headers and values
                stats = dict(zip(header_line, data_line))

                # Extract key measures
                row = {
                    'participant_id': participant,
                    'timepoint': TIMEPOINTS[subject],
                    'subject_id': subject,
                    'tract': tract_name,
                    'FA': float(stats.get('FA_Avg', np.nan)),
                    'MD': float(stats.get('MD_Avg', np.nan)),
                    'RD': float(stats.get('RD_Avg', np.nan)),
                    'AD': float(stats.get('AD_Avg', np.nan)),
                    'volume': float(stats.get('Count_Vox', np.nan))
                }

                rows.append(row)

        except Exception as e:
            print(f"  Error parsing {tract_name}: {e}")
            continue

    return rows


def main():
    """Extract all TRACULA data and save to CSV"""

    print("Extracting comprehensive TRACULA data...")
    print(f"Participants: {PARTICIPANTS}")
    print()

    all_data = []

    for participant in PARTICIPANTS:
        print(f"Processing {participant}...")

        for subject in ['sub-001', 'sub-002']:
            print(f"  {subject} ({TIMEPOINTS[subject]})...")

            rows = extract_tract_stats(participant, subject)

            if rows:
                print(f"    ✓ Extracted {len(rows)} tracts")
                all_data.extend(rows)
            else:
                print(f"    ✗ No data found")

        print()

    # Create DataFrame
    df = pd.DataFrame(all_data)

    print(f"\nTotal rows extracted: {len(df)}")
    print(f"Unique participants: {df['participant_id'].nunique()}")
    print(f"Unique tracts: {df['tract'].nunique()}")
    print("\nTracts found:")
    for tract in sorted(df['tract'].unique()):
        print(f"  - {tract}")

    # Save to CSV
    output_path = BASE_PATH / 'behavioral_analysis' / 'data' / 'clinical' / 'dti_tracula_comprehensive.csv'
    df.to_csv(output_path, index=False)

    print(f"\n✅ Saved to: {output_path}")

    # Create wide-format version (PRE/POST comparison)
    print("\nCreating wide-format version (PRE/POST comparison)...")

    # Pivot to have PRE and POST as separate columns
    wide_data = []

    for participant in df['participant_id'].unique():
        for tract in df['tract'].unique():
            pre_data = df[(df['participant_id'] == participant) &
                         (df['tract'] == tract) &
                         (df['timepoint'] == 'PRE')]
            post_data = df[(df['participant_id'] == participant) &
                          (df['tract'] == tract) &
                          (df['timepoint'] == 'POST')]

            if not pre_data.empty and not post_data.empty:
                row = {
                    'participant_id': participant,
                    'tract': tract,
                    'FA_pre': pre_data.iloc[0]['FA'],
                    'FA_post': post_data.iloc[0]['FA'],
                    'FA_change': post_data.iloc[0]['FA'] - pre_data.iloc[0]['FA'],
                    'FA_percent_change': ((post_data.iloc[0]['FA'] - pre_data.iloc[0]['FA']) / pre_data.iloc[0]['FA'] * 100) if pre_data.iloc[0]['FA'] != 0 else 0,
                    'MD_pre': pre_data.iloc[0]['MD'],
                    'MD_post': post_data.iloc[0]['MD'],
                    'MD_change': post_data.iloc[0]['MD'] - pre_data.iloc[0]['MD'],
                    'MD_percent_change': ((post_data.iloc[0]['MD'] - pre_data.iloc[0]['MD']) / pre_data.iloc[0]['MD'] * 100) if pre_data.iloc[0]['MD'] != 0 else 0,
                    'RD_pre': pre_data.iloc[0]['RD'],
                    'RD_post': post_data.iloc[0]['RD'],
                    'RD_change': post_data.iloc[0]['RD'] - pre_data.iloc[0]['RD'],
                    'AD_pre': pre_data.iloc[0]['AD'],
                    'AD_post': post_data.iloc[0]['AD'],
                    'AD_change': post_data.iloc[0]['AD'] - pre_data.iloc[0]['AD'],
                }
                wide_data.append(row)

    df_wide = pd.DataFrame(wide_data)

    output_wide_path = BASE_PATH / 'behavioral_analysis' / 'data' / 'clinical' / 'dti_tracula_comprehensive_wide.csv'
    df_wide.to_csv(output_wide_path, index=False)

    print(f"✅ Saved wide-format to: {output_wide_path}")
    print(f"\nWide format: {len(df_wide)} rows (participant x tract combinations)")

    # Show CON network tracts specifically
    print("\n🧠 CON Network Tracts Found:")
    con_tracts = [t for t in df['tract'].unique() if any(x in t.lower() for x in ['cbd', 'cbv', 'atr', 'uf'])]
    for tract in sorted(con_tracts):
        count = len(df[df['tract'] == tract])
        print(f"  ✓ {tract} ({count} measurements)")

    return df, df_wide


if __name__ == '__main__':
    df_long, df_wide = main()
