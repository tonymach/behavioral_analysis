"""
Generate publication-ready demographics and outcomes table for manuscript

Creates LaTeX booktabs-style table with:
- Participant demographics (age, sex, education)
- VR session counts
- Clinical outcomes (DHI, SCAT6) with pre/post/change scores
- Comorbidities

Output: PNG table at 300 DPI for Word/LaTeX insertion
"""
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import rcParams
from datetime import datetime
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
from core.unified_loader import UnifiedDataLoader

# Set LaTeX-style defaults
rcParams['font.family'] = 'serif'
rcParams['font.serif'] = ['Computer Modern Roman', 'Times New Roman', 'DejaVu Serif']
rcParams['font.size'] = 9
rcParams['text.usetex'] = False

# File paths
DEMO_CSV = PROJECT_ROOT.parent / 'FAR_demographics.csv'
CLINICAL_CSV = PROJECT_ROOT / 'data' / 'clinical' / 'participant_questionnaire_data.csv'
OUTPUT_PNG = PROJECT_ROOT / 'outputs' / 'demographics' / 'participant_demographics_outcomes_table.png'

# Education mapping (standardized)
EDUCATION_MAPPING = {
    'High school': 'HS',
    'Some post-secondary': 'Some College',
    'Post-secondary': 'Some College',
    'Undergrad': 'Bachelor',
    'University': 'Bachelor',
    'Masters': 'Master',
    'Post-grad': 'Graduate'
}


def get_session_counts():
    """Get VR session counts for each participant (hard-coded accurate counts)"""
    # Hard-coded session counts: FAR1=10, FAR5=2 (dropout), all others=16
    session_counts = {
        'FAR1': 10,
        'FAR2': 16,
        'FAR3': 16,
        'FAR4': 16,
        'FAR5': 2,
        'FAR6': 16,
        'FAR7': 16,
        'FAR8': 16,
    }
    return session_counts


def generate_table():
    """Generate demographics and outcomes table"""

    # Load data
    demo_df = pd.read_csv(DEMO_CSV)
    clin_df = pd.read_csv(CLINICAL_CSV)
    session_counts = get_session_counts()

    # Create figure
    fig, ax = plt.subplots(figsize=(14, 6))
    ax.axis('tight')
    ax.axis('off')

    # Prepare data
    table_data = []
    headers = ['ID', 'Age', 'Sex', 'Ethnicity', 'Education', 'Sport\nExp', 'Sessions',
               'Months\nSince Injury', 'SCAT6\nΔ', 'DHI\nΔ', 'PSS\nΔ', 'Energy\nΔ', 'Comorbidities']

    for _, row in demo_df.iterrows():
        pid = row['Participant ID']

        # Get outcomes
        pre = clin_df[(clin_df['Participant'] == pid) & (clin_df['Session'] == 'PRE')]
        post = clin_df[(clin_df['Participant'] == pid) & (clin_df['Session'] == 'POST')]

        # SCAT6 delta
        scat_delta = str(int(post['SCAT6_score'].values[0] - pre['SCAT6_score'].values[0])) if (
            not pre.empty and not post.empty and
            pd.notna(pre['SCAT6_score'].values[0]) and pd.notna(post['SCAT6_score'].values[0])
        ) else '—'

        # DHI delta (negative is improvement)
        dhi_delta = str(int(post['DHI'].values[0] - pre['DHI'].values[0])) if (
            not pre.empty and not post.empty and
            pd.notna(pre['DHI'].values[0]) and pd.notna(post['DHI'].values[0])
        ) else '—'

        # PSS delta (negative is improvement)
        pss_delta = str(int(post['PSS'].values[0] - pre['PSS'].values[0])) if (
            not pre.empty and not post.empty and
            pd.notna(pre['PSS'].values[0]) and pd.notna(post['PSS'].values[0])
        ) else '—'

        # Energy/Fatigue delta (positive is improvement)
        energy_delta = str(int(post['Energy_fatigue'].values[0] - pre['Energy_fatigue'].values[0])) if (
            not pre.empty and not post.empty and
            pd.notna(pre['Energy_fatigue'].values[0]) and pd.notna(post['Energy_fatigue'].values[0])
        ) else '—'

        # Comorbidities
        comorbidities = []
        if row['ADHD'] == 'Yes':
            comorbidities.append('ADHD')
        if row['Learning Disorder'] == 'Yes':
            comorbidities.append('LD')
        if row['Mental Health Treatment'].startswith('Yes'):
            comorbidities.append('MH')
        if row['Migraine/Headache'].startswith('Yes'):
            comorbidities.append('Migr')
        comorbid_str = ', '.join(comorbidities) if comorbidities else '—'

        # Education
        edu = EDUCATION_MAPPING.get(row['Education'], row['Education'])

        # Ethnicity (abbreviated)
        ethnicity_map = {
            'White': 'White',
            'Indian - South Asian': 'S. Asian',
            'Black': 'Black',
            'Italian': 'White',
            'White + Filipino': 'Mixed',
            'Caucasian': 'White'
        }
        ethnicity = ethnicity_map.get(row['Ethnicity'], row['Ethnicity'])

        # Sport experience (Yes if any sport listed, No otherwise)
        sport_exp = 'Yes' if pd.notna(row['Sports/Activities']) and row['Sports/Activities'] not in ['None', 'N/A', ''] else 'No'

        # Sessions
        sessions = str(session_counts.get(pid, 2 if pid == 'FAR5' else '—'))

        # Months since injury
        injury_date_str = row['Injury Date']
        assessment_date_str = row['Assessment Date']

        if pd.notna(injury_date_str) and injury_date_str not in ['N/A', '']:
            try:
                # Handle different date formats
                if '/' in str(injury_date_str):
                    # Check if it's just month/year (like "07/2014")
                    parts = str(injury_date_str).split('/')
                    if len(parts) == 2:  # Month/Year only
                        injury_date_str = f"{parts[0]}/15/{parts[1]}"  # Assume mid-month

                injury_date = pd.to_datetime(injury_date_str)
                assessment_date = pd.to_datetime(assessment_date_str)
                days_since = (assessment_date - injury_date).days
                months_since = days_since / 30.44  # Average days per month

                # Format: show as integer for most, but note chronic cases
                if months_since > 100:  # More than ~8 years
                    months_since_str = f"{int(months_since)} ({months_since/12:.1f}y)"
                else:
                    months_since_str = str(int(round(months_since)))
            except:
                months_since_str = '—'
        else:
            months_since_str = '—'

        table_data.append([
            pid,
            str(row['Age']),
            row['Sex'][0],
            ethnicity,
            edu,
            sport_exp,
            sessions,
            months_since_str,
            scat_delta,
            dhi_delta,
            pss_delta,
            energy_delta,
            comorbid_str
        ])

    # Create table
    table = ax.table(cellText=table_data, colLabels=headers,
                    cellLoc='center', loc='center',
                    colWidths=[0.05, 0.04, 0.03, 0.08, 0.10, 0.04, 0.05, 0.07, 0.05, 0.05, 0.05, 0.05, 0.16])

    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1, 2.4)

    # LaTeX booktabs styling
    for (i, j), cell in table.get_celld().items():
        cell.set_facecolor('white')
        cell.set_edgecolor('none')
        cell.set_linewidth(0)

        if i == 0:  # Header
            cell.set_text_props(weight='bold', color='black', fontsize=8)
            cell.visible_edges = 'TB'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        elif i == len(table_data):  # Last row
            cell.visible_edges = 'B'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        else:
            cell.visible_edges = ''

    # Title
    plt.text(0.5, 0.98, 'Table 1',
             fontsize=11, fontweight='bold',
             ha='center', va='top', transform=fig.transFigure)
    plt.text(0.5, 0.95, 'Participant Demographics and Clinical Outcomes',
             fontsize=10, style='italic',
             ha='center', va='top', transform=fig.transFigure)

    # Footnote
    footnote = (
        r'Note. $N$ = 7 (5 female, 2 male). Age: $M$ = 50.0 years ($SD$ = 14.9). '
        'Sport Exp = prior sport/athletic experience. Sessions = number of VR intervention sessions completed. '
        'Months Since Injury = time from initial injury to intervention start (calculated from injury date to assessment date). '
        'Δ = Post − Pre change score. '
        'SCAT6 = Sport Concussion Assessment Tool 6 (0–60, positive change = improvement); '
        'DHI = Dizziness Handicap Inventory (0–100, negative change = improvement); '
        'PSS = Perceived Stress Scale (0–40, negative change = improvement); '
        'Energy = SF-36 Vitality/Energy-Fatigue (0–100, positive change = improvement). '
        'Comorbidities: ADHD = attention deficit hyperactivity disorder; LD = learning disorder; '
        'MH = mental health treatment; Migr = migraine. '
        'DTI neuroimaging available for FAR1, FAR3, FAR4.'
    )

    plt.figtext(0.07, 0.01, footnote, ha='left', fontsize=7,
               wrap=True, style='italic', family='serif')

    plt.tight_layout()
    plt.subplots_adjust(top=0.92, bottom=0.14)

    # Save
    OUTPUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUTPUT_PNG, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')

    print(f"✅ Generated table: {OUTPUT_PNG}")
    print(f"\nSession counts:")
    for pid in sorted(session_counts.keys()):
        print(f"  {pid}: {session_counts[pid]}")


if __name__ == '__main__':
    generate_table()
