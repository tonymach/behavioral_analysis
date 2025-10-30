"""
Create publication-ready tables in LaTeX booktabs style
Minimal borders, clean typography, ready for manuscript submission
"""

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import rcParams
import numpy as np

# File paths
BASE_DIR = "/Users/anthonymachula/Documents/Flight"
MRI_FILE = f"{BASE_DIR}/FAR_Organized/MRI_Results_Comprehensive.xlsx"
OUTPUT_DIR = f"{BASE_DIR}/behavioral_analysis/outputs/mri_analysis"

# Set LaTeX-style defaults
rcParams['font.family'] = 'serif'
rcParams['font.serif'] = ['Computer Modern Roman', 'Times New Roman', 'DejaVu Serif']
rcParams['font.size'] = 9
rcParams['text.usetex'] = False

def create_table1_booktabs():
    """Table 1: Timeline - Booktabs style"""

    timeline_df = pd.read_csv(f"{OUTPUT_DIR}/table1_scan_timeline.csv")

    fig, ax = plt.subplots(figsize=(11, 3.2))  # Increased height for better spacing
    ax.axis('tight')
    ax.axis('off')

    # Table data with extenuating circumstances
    extenuating_circumstances = {
        'FAR1': 'None',
        'FAR3': 'Re-injury during intervention',
        'FAR4': 'Non-concussive etiology'
    }

    table_data = []
    for _, row in timeline_df.iterrows():
        pid = row['Participant']
        table_data.append([
            pid,
            str(row['Days Pre→Int']),
            str(row['Days Int→Post']),
            row['Total Timeline'].replace(' days', ''),
            extenuating_circumstances[pid]
        ])

    headers = ['Participant', 'Pre-scan to\nIntervention\n(days)', 'Intervention to\nPost-scan\n(days)',
               'Total\nTimeline\n(days)', 'Extenuating\nCircumstances']

    # Create table
    table = ax.table(cellText=table_data, colLabels=headers,
                    cellLoc='center', loc='center',
                    colWidths=[0.13, 0.17, 0.17, 0.13, 0.40])

    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 2.8)  # Increased from 2.2 for more vertical breathing room in multi-line headers

    # Booktabs styling - minimal borders
    for (i, j), cell in table.get_celld().items():
        cell.set_facecolor('white')
        cell.set_edgecolor('none')
        cell.set_linewidth(0)

        if i == 0:  # Header
            cell.set_text_props(weight='bold', fontsize=9)
            cell.visible_edges = 'TB'  # Top and bottom only
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        elif i == len(table_data):  # Last row
            cell.visible_edges = 'B'  # Bottom only
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        else:
            cell.visible_edges = ''  # No borders

    # Title with more spacing
    plt.text(0.5, 0.98, 'Table 1',
             fontsize=11, fontweight='bold',
             ha='center', va='top', transform=fig.transFigure)
    plt.text(0.5, 0.93, 'Scan Timeline and Data Quality',
             fontsize=10, style='italic',
             ha='center', va='top', transform=fig.transFigure)

    # Footnote
    footnote = ('Note. All scans passed quality control. FreeSurfer longitudinal stream used '
                '(test-retest ICC > 0.9). Extenuating circumstances: FAR3 sustained re-concussion during Week 5 '
                'of 8-week intervention (hockey incident), potentially disrupting neuroplastic response trajectory; '
                'FAR4 presented with cervicogenic pain as primary symptom etiology rather than vestibular/concussive pathophysiology, '
                'limiting expected response to AR-based sensorimotor intervention.')

    plt.figtext(0.5, 0.02, footnote, ha='center', fontsize=8,
               wrap=True, style='italic', family='serif')

    # Spacing: title at 0.98, subtitle at 0.93, footnote at 0.02
    # Lowered top from 0.89 to 0.86 to accommodate taller cell heights (scale=2.8)
    plt.subplots_adjust(left=0.05, right=0.95, top=0.86, bottom=0.15)

    # Save
    output_file = f"{OUTPUT_DIR}/Table1_Timeline_Publication.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    print(f"Saved: {output_file}")

    plt.close()

def create_table2_booktabs():
    """Table 2: Directional Patterns - Booktabs style with FA/MD specificity"""

    directional = pd.read_csv(f"{OUTPUT_DIR}/directional_patterns.csv")
    dti = pd.read_excel(MRI_FILE, sheet_name='DTI White Matter', skiprows=1)

    # Calculate FA and MD separately
    fa_patterns = []
    md_patterns = []

    for participant in ['FAR1', 'FAR3', 'FAR4']:
        p_dti = dti[dti['Participant'] == participant]
        fa_inc = (p_dti['FA Change (%)'] > 0).sum()
        fa_dec = (p_dti['FA Change (%)'] < 0).sum()
        md_inc = (p_dti['MD Change (%)'] < 0).sum()  # Lower = better
        md_dec = (p_dti['MD Change (%)'] > 0).sum()
        fa_patterns.append((fa_inc, fa_dec))
        md_patterns.append((md_inc, md_dec))

    fig, ax = plt.subplots(figsize=(12, 3.5))  # Increased height to match Table 1
    ax.axis('tight')
    ax.axis('off')

    # Table data
    table_data = []
    for i, (_, row) in enumerate(directional.iterrows()):
        p = row['Participant']
        fa_inc, fa_dec = fa_patterns[i]
        md_inc, md_dec = md_patterns[i]

        table_data.append([
            p,
            f"{fa_inc}/{int(row['DTI_Total'])}",
            f"{fa_dec}/{int(row['DTI_Total'])}",
            f"{md_inc}/{int(row['DTI_Total'])}",
            f"{md_dec}/{int(row['DTI_Total'])}",
            f"{int(row['Cortical_Increase'])}/{int(row['Cortical_Total'])}",
            f"{int(row['Cortical_Decrease'])}/{int(row['Cortical_Total'])}",
            f"{row['Pct_Increase']:.1f}%"
        ])

    headers = ['ID', 'DTI FA\nIncreases', 'DTI FA\nDecreases',
               'DTI MD\nDecreases†', 'DTI MD\nIncreases†',
               'Cortical\nIncreases', 'Cortical\nDecreases',
               'Overall\n% Increase']

    # Create table
    table = ax.table(cellText=table_data, colLabels=headers,
                    cellLoc='center', loc='center',
                    colWidths=[0.08, 0.12, 0.12, 0.13, 0.13, 0.12, 0.12, 0.12])

    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 2.8)  # Increased from 2.2 to match Table 1 for consistent cell height

    # Booktabs styling
    for (i, j), cell in table.get_celld().items():
        cell.set_facecolor('white')
        cell.set_edgecolor('none')
        cell.set_linewidth(0)

        if i == 0:  # Header
            cell.set_text_props(weight='bold', fontsize=9)
            cell.visible_edges = 'TB'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        elif i == len(table_data):  # Last row
            cell.visible_edges = 'B'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        else:
            cell.visible_edges = ''

    # Title with more spacing
    plt.text(0.5, 0.98, 'Table 2',
             fontsize=11, fontweight='bold',
             ha='center', va='top', transform=fig.transFigure)
    plt.text(0.5, 0.93, 'Directional Patterns of Structural Brain Changes',
             fontsize=10, style='italic',
             ha='center', va='top', transform=fig.transFigure)

    # Footnote
    footnote = ('Note. DTI FA (Fractional Anisotropy): white matter integrity, higher = better. '
                '† MD (Mean Diffusivity): water movement, lower = better (thus "decreases" indicate improvement). '
                'Cortical: thickness in mm. Overall % = (DTI FA increases + Cortical increases) / total regions. '
                'FAR1 shows predominantly increases (75.8%), indicating coordinated improvement. '
                'FAR3 and FAR4 show near-random patterns (54.5%, 51.5%).')

    plt.figtext(0.5, 0.02, footnote, ha='center', fontsize=8,
               wrap=True, style='italic', family='serif')

    # Spacing: title at 0.98, subtitle at 0.93, footnote at 0.02
    # Lowered top from 0.89 to 0.86 to accommodate taller cell heights (scale=2.8)
    plt.subplots_adjust(left=0.05, right=0.95, top=0.86, bottom=0.15)

    # Save
    output_file = f"{OUTPUT_DIR}/Table2_Directional_Patterns_Publication.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    print(f"Saved: {output_file}")

    plt.close()

def create_table3_booktabs():
    """Table 3: Top Changes - Booktabs style"""

    top10 = pd.read_csv(f"{OUTPUT_DIR}/table3_top10_changes.csv")

    fig, ax = plt.subplots(figsize=(12, 8))
    ax.axis('tight')
    ax.axis('off')

    # Take only top 5 per participant
    table_data = []

    for participant in ['FAR1', 'FAR3', 'FAR4']:
        p_data = top10[top10['Participant'] == participant].head(5)

        # Add section header
        outcome = {'FAR1': 'Responder', 'FAR3': 'Partial Responder', 'FAR4': 'Non-Responder'}[participant]
        table_data.append([f"{participant} ({outcome})", '', '', '', '', ''])

        # Add data rows
        for rank, (_, row) in enumerate(p_data.iterrows(), 1):
            region = row['Region'][:50] + '...' if len(row['Region']) > 50 else row['Region']
            direction = '↑' if row['Change_Pct'] > 0 else '↓'

            table_data.append([
                f"  {rank}",
                region,
                row['Measure'],
                f"{row['Pre']:.3f}",
                f"{row['Post']:.3f}",
                f"{row['Change_Pct']:+.1f}% {direction}"
            ])

    headers = ['', 'Brain Region / White Matter Tract', 'Measure', 'Pre', 'Post', 'Change']

    # Create table
    table = ax.table(cellText=table_data, colLabels=headers,
                    cellLoc='left', loc='center',
                    colWidths=[0.05, 0.52, 0.12, 0.09, 0.09, 0.11])

    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1, 1.6)

    # Booktabs styling
    section_rows = [1, 7, 13]  # Rows where sections start

    for (i, j), cell in table.get_celld().items():
        cell.set_facecolor('white')
        cell.set_edgecolor('none')
        cell.set_linewidth(0)

        if i == 0:  # Header
            cell.set_text_props(weight='bold', fontsize=9, ha='left' if j > 0 else 'center')
            cell.visible_edges = 'TB'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        elif i in section_rows:  # Section headers
            cell.set_text_props(weight='bold', fontsize=8, ha='left')
            cell.visible_edges = 'B'
            cell.set_edgecolor('gray')
            cell.set_linewidth(0.5)
        elif i == len(table_data):  # Last row
            cell.visible_edges = 'B'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        else:
            cell.visible_edges = ''
            cell.set_text_props(fontsize=8, ha='left' if j <= 2 else 'right')

    # Title with more spacing
    plt.text(0.5, 0.99, 'Table 3',
             fontsize=11, fontweight='bold',
             ha='center', va='top', transform=fig.transFigure)
    plt.text(0.5, 0.95, 'Top 5 Structural Changes Per Participant',
             fontsize=10, style='italic',
             ha='center', va='top', transform=fig.transFigure)

    # Footnote
    footnote = ('Note. Ranked by absolute magnitude. FA = Fractional Anisotropy. '
                'Thickness = cortical thickness (mm). '
                'FAR1: predominantly increases in motor/limbic pathways. '
                'FAR3: mixed patterns with right hemisphere decreases (potential re-injury effect). '
                'FAR4: predominantly decreases, minimal plasticity.')

    plt.figtext(0.5, 0.01, footnote, ha='center', fontsize=8,
               wrap=True, style='italic', family='serif')

    # Spacing: title at 0.99, subtitle at 0.95, footnote at 0.01 (taller table)
    plt.subplots_adjust(left=0.05, right=0.95, top=0.91, bottom=0.08)

    # Save
    output_file = f"{OUTPUT_DIR}/Table3_Top_Changes_Publication.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    print(f"Saved: {output_file}")

    plt.close()

def create_table4_booktabs():
    """Table 4: Concordance - Booktabs style"""

    concordance = pd.read_csv(f"{OUTPUT_DIR}/table4_concordance_summary.csv")
    specificity = pd.read_csv(f"{OUTPUT_DIR}/anatomical_specificity_test.csv")

    fig, ax = plt.subplots(figsize=(12, 3.5))  # Increased height to match Table 1
    ax.axis('tight')
    ax.axis('off')

    # Table data
    table_data = []
    for i, (_, row) in enumerate(concordance.iterrows()):
        p = row['Participant']
        spec_row = specificity[specificity['Participant'] == p].iloc[0]

        # Significance marker
        sig = '' if row['Significance'] == 'ns' else row['Significance']

        table_data.append([
            p,
            f"{int(row['Concordant'])}/{int(row['Total_Pairs'])}",
            f"{row['Concordance_Rate_%']:.1f}%{sig}",
            f"{row['P_value']:.3f}",
            f"{row['Cohens_h']:+.2f}",
            f"{spec_row['Anatomical_Concordance_%']:.1f}%",
            f"{spec_row['Random_Concordance_%']:.1f}%",
            f"{spec_row['Difference_pp']:+.1f}"
        ])

    headers = ['ID', 'Concordant/\nTotal Pairs', 'Concordance\nRate',
               'p-value', "Cohen's h", 'Anatomical\nPairs %', 'Random\nPairs %', 'Difference\n(pp)']

    # Create table
    table = ax.table(cellText=table_data, colLabels=headers,
                    cellLoc='center', loc='center',
                    colWidths=[0.08, 0.13, 0.13, 0.10, 0.11, 0.13, 0.11, 0.12])

    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 2.8)  # Increased from 2.2 to match Table 1 for consistent cell height

    # Booktabs styling
    for (i, j), cell in table.get_celld().items():
        cell.set_facecolor('white')
        cell.set_edgecolor('none')
        cell.set_linewidth(0)

        if i == 0:  # Header
            cell.set_text_props(weight='bold', fontsize=9)
            cell.visible_edges = 'TB'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        elif i == len(table_data):  # Last row
            cell.visible_edges = 'B'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        else:
            cell.visible_edges = ''

    # Title with more spacing
    plt.text(0.5, 0.98, 'Table 4',
             fontsize=11, fontweight='bold',
             ha='center', va='top', transform=fig.transFigure)
    plt.text(0.5, 0.93, 'Tract-Cortex Anatomical Concordance Analysis',
             fontsize=10, style='italic',
             ha='center', va='top', transform=fig.transFigure)

    # Footnote
    footnote = (r'Note. Concordance = percentage of anatomically connected tract-cortex pairs changing in same direction. '
                r'$p$-value: binomial test vs. 50% chance. Cohen\'s $h$: effect size (0.2 = small, 0.5 = medium, 0.8 = large). '
                'pp = percentage points. * $p$ < .05. '
                'Only FAR1 shows above-chance concordance with anatomical specificity, '
                'indicating coordinated neuroplasticity along functional pathways.')

    plt.figtext(0.5, 0.02, footnote, ha='center', fontsize=8,
               wrap=True, style='italic', family='serif')

    # Spacing: title at 0.98, subtitle at 0.93, footnote at 0.02
    # Lowered top from 0.89 to 0.86 to accommodate taller cell heights (scale=2.8)
    plt.subplots_adjust(left=0.05, right=0.95, top=0.86, bottom=0.15)

    # Save
    output_file = f"{OUTPUT_DIR}/Table4_Concordance_Publication.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    print(f"Saved: {output_file}")

    plt.close()

def main():
    """Generate all publication tables"""
    print("="*70)
    print("CREATING PUBLICATION-READY TABLES (Booktabs Style)")
    print("="*70)

    print("\n1. Creating Table 1 (Timeline)...")
    create_table1_booktabs()

    print("\n2. Creating Table 2 (Directional Patterns)...")
    create_table2_booktabs()

    print("\n3. Creating Table 3 (Top Changes)...")
    create_table3_booktabs()

    print("\n4. Creating Table 4 (Concordance)...")
    create_table4_booktabs()

    print("\n" + "="*70)
    print("All publication tables created!")
    print("="*70)
    print("\nStyle features:")
    print("  ✓ LaTeX booktabs style (minimal borders)")
    print("  ✓ Serif fonts (Times/Computer Modern)")
    print("  ✓ 300 DPI resolution")
    print("  ✓ Clean typography")
    print("  ✓ Comprehensive footnotes")
    print("  ✓ Ready for manuscript submission")

if __name__ == "__main__":
    main()
