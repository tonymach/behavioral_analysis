"""
Create Figure 4: 3D Brain Concordance Visualization
Shows anatomically concordant tract-cortex pairs as green connections
Discordant pairs shown as thin gray lines or hidden
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
from mpl_toolkits.mplot3d import Axes3D
import matplotlib.patches as mpatches

# File paths
BASE_DIR = "/Users/anthonymachula/Documents/Flight"
OUTPUT_DIR = f"{BASE_DIR}/behavioral_analysis/outputs/mri_analysis"

# Apply Nature journal styling
rcParams['font.family'] = 'sans-serif'
rcParams['font.sans-serif'] = ['Arial', 'Helvetica', 'DejaVu Sans']
rcParams['font.size'] = 9

# Participant colors from styling guide
PARTICIPANT_COLORS = {
    'FAR1': '#E41A1C',  # Red
    'FAR3': '#4DAF4A',  # Teal
    'FAR4': '#984EA3',  # Navy blue
}

# MNI coordinates for tracts (approximate anatomical locations)
TRACT_COORDS = {
    'Left Corticospinal Tract (Motor)': np.array([-25, -20, 40]),
    'Right Corticospinal Tract (Motor)': np.array([25, -20, 40]),
    'Left Anterior Thalamic Radiation': np.array([-20, -10, 15]),
    'Right Anterior Thalamic Radiation': np.array([20, -10, 15]),
    'Left Inferior Longitudinal Fasciculus': np.array([-40, -40, -10]),
    'Right Inferior Longitudinal Fasciculus': np.array([40, -40, -10]),
    'Left Uncinate Fasciculus (Limbic)': np.array([-25, 5, -10]),
    'Right Uncinate Fasciculus (Limbic)': np.array([25, 5, -10]),
    'Corpus Callosum Body': np.array([0, 0, 30]),
}

# MNI coordinates for cortical regions (approximate anatomical locations)
CORTEX_COORDS = {
    'Left Primary Motor Cortex': np.array([-35, -10, 55]),
    'Right Primary Motor Cortex': np.array([35, -10, 55]),
    'Left Primary Sensory Cortex': np.array([-40, -25, 55]),
    'Right Primary Sensory Cortex': np.array([40, -25, 55]),
    'Left Paracentral (Supplementary Motor)': np.array([-5, -25, 60]),
    'Right Paracentral (Supplementary Motor)': np.array([5, -25, 60]),
    'Left Superior Parietal': np.array([-25, -60, 55]),
    'Right Superior Parietal': np.array([25, -60, 55]),
    'Left Inferior Parietal': np.array([-40, -50, 45]),
    'Right Inferior Parietal': np.array([40, -50, 45]),
    'Left Superior Frontal': np.array([-15, 30, 45]),
    'Right Superior Frontal': np.array([15, 30, 45]),
    'Left Rostral Anterior Cingulate': np.array([-5, 35, 20]),
    'Right Rostral Anterior Cingulate': np.array([5, 35, 20]),
    'Left Caudal Anterior Cingulate': np.array([-5, 10, 30]),
    'Right Caudal Anterior Cingulate': np.array([5, 10, 30]),
    'Left Superior Temporal': np.array([-55, -25, 10]),
    'Right Superior Temporal': np.array([55, -25, 10]),
    'Left Precuneus': np.array([-10, -60, 40]),
    'Right Precuneus': np.array([10, -60, 40]),
    'Left Caudal Middle Frontal': np.array([-35, 10, 40]),
    'Right Caudal Middle Frontal': np.array([35, 10, 40]),
}

def plot_concordance_brain(ax, pairs_df, participant):
    """Plot 3D brain with concordant pathways highlighted"""

    # Draw cortical nodes (circles, larger)
    cortex_names = list(CORTEX_COORDS.keys())
    cortex_coords_array = np.array([CORTEX_COORDS[name] for name in cortex_names])

    ax.scatter(cortex_coords_array[:, 0], cortex_coords_array[:, 1], cortex_coords_array[:, 2],
               c='#95a5a6', s=120, alpha=0.6, edgecolors='black', linewidths=0.8,
               marker='o', label='Cortical Regions')

    # Draw tract nodes (triangles, smaller)
    tract_names = list(TRACT_COORDS.keys())
    tract_coords_array = np.array([TRACT_COORDS[name] for name in tract_names])

    ax.scatter(tract_coords_array[:, 0], tract_coords_array[:, 1], tract_coords_array[:, 2],
               c='#bdc3c7', s=100, alpha=0.6, edgecolors='black', linewidths=0.8,
               marker='^', label='White Matter Tracts')

    # Draw connections
    concordant_count = 0
    discordant_count = 0

    for _, row in pairs_df.iterrows():
        tract = row['Tract']
        cortex = row['Cortex']

        if tract not in TRACT_COORDS or cortex not in CORTEX_COORDS:
            continue

        start = TRACT_COORDS[tract]
        end = CORTEX_COORDS[cortex]

        if row['Concordant']:
            # Concordant pairs = THICK GREEN lines
            color = '#27ae60'
            alpha = 0.8
            linewidth = 3.5
            concordant_count += 1
        else:
            # Discordant pairs = THIN GRAY lines (barely visible)
            color = '#95a5a6'
            alpha = 0.15
            linewidth = 0.8
            discordant_count += 1

        # Draw line
        ax.plot([start[0], end[0]], [start[1], end[1]], [start[2], end[2]],
                color=color, alpha=alpha, linewidth=linewidth, zorder=1 if row['Concordant'] else 0)

    # Set labels
    ax.set_xlabel('L ← → R', fontsize=10, fontweight='bold', labelpad=10)
    ax.set_ylabel('Post ← → Ant', fontsize=10, fontweight='bold', labelpad=10)
    ax.set_zlabel('Inf ← → Sup', fontsize=10, fontweight='bold', labelpad=10)

    # Set equal aspect ratio and limits
    max_range = 70
    ax.set_xlim([-max_range, max_range])
    ax.set_ylim([-max_range, max_range])
    ax.set_zlim([-15, max_range])

    # Set viewing angle
    ax.view_init(elev=20, azim=45)

    # Title with stats
    total = concordant_count + discordant_count
    concordance_pct = (concordant_count / total * 100) if total > 0 else 0

    outcome = {'FAR1': 'Clinical Responder', 'FAR3': 'Partial Responder', 'FAR4': 'Non-Responder'}[participant]
    title_color = PARTICIPANT_COLORS[participant]

    title_text = (f'{participant} ({outcome})\n'
                 f'Concordance: {concordance_pct:.1f}%\n'
                 f'({concordant_count} of {total} anatomical pairs)')

    ax.set_title(title_text, fontsize=11, fontweight='bold', color=title_color, pad=20)

    # Remove grid
    ax.grid(False)
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False

    return concordant_count, discordant_count

def create_3d_concordance_visualization():
    """Create main 3D concordance figure"""

    print("="*70)
    print("CREATING FIGURE 4: 3D BRAIN CONCORDANCE NETWORKS")
    print("="*70)

    # Load concordance pair data
    far1 = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR1.csv")
    far3 = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR3.csv")
    far4 = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR4.csv")

    # Create figure with 3 subplots
    fig = plt.figure(figsize=(20, 7))

    # FAR1
    ax1 = fig.add_subplot(1, 3, 1, projection='3d')
    c1, d1 = plot_concordance_brain(ax1, far1, 'FAR1')

    # FAR3
    ax2 = fig.add_subplot(1, 3, 2, projection='3d')
    c2, d2 = plot_concordance_brain(ax2, far3, 'FAR3')

    # FAR4
    ax3 = fig.add_subplot(1, 3, 3, projection='3d')
    c3, d3 = plot_concordance_brain(ax3, far4, 'FAR4')

    # Add legend
    legend_elements = [
        mpatches.Patch(color='#27ae60', label='Concordant Connection (both ↑ or both ↓)', alpha=0.8),
        mpatches.Patch(color='#95a5a6', label='Discordant Connection (opposite directions)', alpha=0.15),
        plt.Line2D([0], [0], marker='o', color='w', markerfacecolor='#95a5a6',
                   markersize=10, label='Cortical Gray Matter', markeredgecolor='black', linewidth=0.8),
        plt.Line2D([0], [0], marker='^', color='w', markerfacecolor='#bdc3c7',
                   markersize=10, label='White Matter Tract', markeredgecolor='black', linewidth=0.8),
    ]

    fig.legend(handles=legend_elements, loc='lower center', bbox_to_anchor=(0.5, -0.02),
               ncol=4, fontsize=10, frameon=True, fancybox=True, shadow=True)

    # Add explanation
    explanation = ('Anatomical concordance measures whether white matter tracts and their connected cortical regions '
                  'change in coordinated patterns. Thick green lines = concordant pairs (both regions changed in same direction). '
                  'Thin gray lines = discordant pairs (opposite directions). '
                  'FAR1 shows dense green network (71.9% concordance), indicating coordinated neuroplasticity along functional pathways. '
                  'FAR3 and FAR4 show sparse green connections (34.4%, 31.2%), indicating fragmented structural response.')

    fig.text(0.5, 0.01, explanation, ha='center', va='bottom', fontsize=9,
            style='italic', wrap=True)

    # Overall title
    fig.suptitle('Figure 4: Anatomical Concordance of Tract-Cortex Structural Changes\n'
                 'Coordinated Neuroplasticity Networks',
                 fontsize=14, fontweight='bold', y=0.98)

    # Spacing
    plt.tight_layout(rect=[0, 0.12, 1, 0.96])

    # Save
    output_file = f"{OUTPUT_DIR}/Figure4_3D_Concordance_Networks.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"\nSaved: {output_file}")

    output_pdf = f"{OUTPUT_DIR}/Figure4_3D_Concordance_Networks.pdf"
    plt.savefig(output_pdf, bbox_inches='tight', facecolor='white')
    print(f"Saved: {output_pdf}")

    plt.close()

    print("\n" + "="*70)
    print("FIGURE 4 SUMMARY")
    print("="*70)
    print(f"FAR1: {c1} concordant, {d1} discordant ({c1/(c1+d1)*100:.1f}%)")
    print(f"FAR3: {c2} concordant, {d2} discordant ({c2/(c2+d2)*100:.1f}%)")
    print(f"FAR4: {c3} concordant, {d3} discordant ({c3/(c3+d3)*100:.1f}%)")
    print("\nVisual story:")
    print("  FAR1: Dense green network = coordinated neuroplasticity")
    print("  FAR3: Sparse green = fragmented response")
    print("  FAR4: Minimal green = absent plasticity")

if __name__ == "__main__":
    create_3d_concordance_visualization()
