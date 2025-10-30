"""
Create Table 5: Complete Anatomical Concordance Pairs Reference
Shows all 96 tract-cortex pairs analyzed (32 per participant × 3 participants)
"""

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import rcParams

# File paths
BASE_DIR = "/Users/anthonymachula/Documents/Flight"
OUTPUT_DIR = f"{BASE_DIR}/behavioral_analysis/outputs/mri_analysis"

# Apply LaTeX/Academic styling
rcParams['font.family'] = 'serif'
rcParams['font.serif'] = ['Computer Modern Roman', 'Times New Roman', 'DejaVu Serif']
rcParams['font.size'] = 7
rcParams['text.usetex'] = False

def create_concordance_pairs_table():
    """Create comprehensive table of all concordance pairs"""

    # Load all concordance pair data
    far1 = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR1.csv")
    far3 = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR3.csv")
    far4 = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR4.csv")

    # Combine all data
    all_pairs = pd.concat([far1, far3, far4], ignore_index=True)

    # Create figure (very tall to fit all 96 rows)
    fig, ax = plt.subplots(figsize=(14, 24))
    ax.axis('tight')
    ax.axis('off')

    # Prepare table data
    table_data = []
    prev_participant = None

    for _, row in all_pairs.iterrows():
        participant = row['Participant']

        # Add section header when participant changes
        if participant != prev_participant:
            if prev_participant is not None:
                # Add blank row between participants
                table_data.append(['', '', '', '', '', ''])

            outcome = {'FAR1': 'Responder', 'FAR3': 'Partial Responder', 'FAR4': 'Non-Responder'}[participant]
            table_data.append([f"{participant} ({outcome})", '', '', '', '', ''])
            prev_participant = participant

        # Shorten tract names if too long
        tract = row['Tract']
        if len(tract) > 40:
            tract = tract[:37] + '...'

        cortex = row['Cortex']
        if len(cortex) > 35:
            cortex = cortex[:32] + '...'

        # Format changes
        fa_change = f"{row['FA_Change_%']:+.1f}%"
        thickness_change = f"{row['Thickness_Change_%']:+.2f}%"

        # Concordance status
        status = row['Status']  # ✓ or ✗

        # Categorize pathway type
        if 'Motor' in tract or 'Motor' in cortex:
            pathway = 'Motor'
        elif 'Limbic' in tract or 'Cingulate' in cortex:
            pathway = 'Limbic'
        elif 'Sensory' in cortex or 'Parietal' in cortex:
            pathway = 'Sensory'
        elif 'Frontal' in cortex:
            pathway = 'Frontal'
        elif 'Temporal' in cortex:
            pathway = 'Temporal'
        else:
            pathway = 'Other'

        table_data.append([
            tract,
            cortex,
            fa_change,
            thickness_change,
            status,
            pathway
        ])

    headers = ['White Matter Tract', 'Connected Cortical Region',
               'FA\nChange', 'Thickness\nChange', 'Concordant', 'Pathway\nType']

    # Create table
    table = ax.table(cellText=table_data, colLabels=headers,
                    cellLoc='left', loc='center',
                    colWidths=[0.28, 0.28, 0.10, 0.10, 0.09, 0.09])

    table.auto_set_font_size(False)
    table.set_fontsize(7)
    table.scale(1, 1.3)

    # Booktabs styling with section headers
    section_rows = []
    for i, row_data in enumerate(table_data):
        if row_data[1] == '' and row_data[2] == '':  # Section header
            section_rows.append(i + 1)  # +1 for header row

    for (i, j), cell in table.get_celld().items():
        cell.set_facecolor('white')
        cell.set_edgecolor('none')
        cell.set_linewidth(0)

        if i == 0:  # Header
            cell.set_text_props(weight='bold', fontsize=8, ha='left')
            cell.visible_edges = 'TB'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        elif i in section_rows:  # Section headers
            cell.set_text_props(weight='bold', fontsize=8, ha='left')
            cell.set_facecolor('#f0f0f0')
            cell.visible_edges = 'TB'
            cell.set_edgecolor('gray')
            cell.set_linewidth(1.0)
        elif i == len(table_data):  # Last row
            cell.visible_edges = 'B'
            cell.set_edgecolor('black')
            cell.set_linewidth(1.5)
        else:
            cell.visible_edges = ''
            # Color-code concordant vs discordant
            if j == 4:  # Concordant column
                text = cell.get_text().get_text()
                if text == '✓':
                    cell.set_text_props(color='#27ae60', weight='bold', fontsize=9)
                elif text == '✗':
                    cell.set_text_props(color='#c0392b', weight='bold', fontsize=9)

            # Right-align numeric columns
            if j in [2, 3]:  # FA Change and Thickness Change
                cell.set_text_props(ha='right', fontsize=7)
            else:
                cell.set_text_props(fontsize=7, ha='left')

    # Title
    plt.text(0.5, 0.99, 'Table 5',
             fontsize=12, fontweight='bold',
             ha='center', va='top', transform=fig.transFigure)
    plt.text(0.5, 0.975, 'Complete Anatomical Tract-Cortex Concordance Pairs',
             fontsize=10, style='italic',
             ha='center', va='top', transform=fig.transFigure)

    # Footnote
    footnote = ('Note. All 96 anatomically connected tract-cortex pairs analyzed for concordance (32 pairs × 3 participants). '
                'Concordant (✓) = both regions changed in same direction (both ↑ or both ↓). '
                'Discordant (✗) = regions changed in opposite directions. '
                'FA = Fractional Anisotropy (white matter integrity). '
                'Thickness = cortical thickness change. '
                'FAR1 shows 23/32 concordant pairs (71.9%), FAR3 shows 11/32 (34.4%), FAR4 shows 10/32 (31.2%). '
                'Anatomical specificity: FAR1\'s 71.9% concordance exceeds random pairing baseline (65.7%), '
                'indicating coordinated neuroplasticity along functional pathways.')

    plt.figtext(0.5, 0.005, footnote, ha='center', fontsize=7,
               wrap=True, style='italic', family='serif')

    # Spacing
    plt.subplots_adjust(left=0.02, right=0.98, top=0.96, bottom=0.02)

    # Save
    output_file = f"{OUTPUT_DIR}/Table5_Concordance_Pairs_Complete.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    print(f"Saved: {output_file}")

    plt.close()

    print("\n" + "="*70)
    print("TABLE 5 SUMMARY")
    print("="*70)
    print(f"Total pairs shown: {len(all_pairs)}")
    print(f"FAR1 concordant: {far1['Concordant'].sum()}/32 ({far1['Concordant'].sum()/32*100:.1f}%)")
    print(f"FAR3 concordant: {far3['Concordant'].sum()}/32 ({far3['Concordant'].sum()/32*100:.1f}%)")
    print(f"FAR4 concordant: {far4['Concordant'].sum()}/32 ({far4['Concordant'].sum()/32*100:.1f}%)")

if __name__ == "__main__":
    print("="*70)
    print("CREATING TABLE 5: COMPLETE CONCORDANCE PAIRS")
    print("="*70)
    create_concordance_pairs_table()
