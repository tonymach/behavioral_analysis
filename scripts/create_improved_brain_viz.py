"""
Create improved brain concordance visualization with clearer labels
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
rcParams['font.size'] = 8
rcParams['axes.linewidth'] = 0.5
rcParams['xtick.major.width'] = 0.5
rcParams['ytick.major.width'] = 0.5

# Participant colors from styling guide
PARTICIPANT_COLORS = {
    'FAR1': '#E41A1C',  # Red
    'FAR3': '#4DAF4A',  # Teal
    'FAR4': '#984EA3',  # Navy blue
}

# MNI coordinates for tracts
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

# MNI coordinates for cortical regions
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

def load_concordance_data():
    """Load concordance pair data"""
    far1 = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR1.csv")
    far3 = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR3.csv")
    far4 = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR4.csv")
    return {'FAR1': far1, 'FAR3': far3, 'FAR4': far4}

def plot_brain_connections_improved(ax, pairs_df, participant, coords_tract, coords_cortex):
    """Plot brain connections with improved clarity"""

    # Draw cortical nodes (larger)
    cortex_names = list(coords_cortex.keys())
    cortex_coords_array = np.array([coords_cortex[name] for name in cortex_names])

    ax.scatter(cortex_coords_array[:, 0], cortex_coords_array[:, 1], cortex_coords_array[:, 2],
               c='#3498db', s=200, alpha=0.9, edgecolors='black', linewidths=1.5,
               label='Cortical Regions', marker='o')

    # Draw tract nodes (smaller, triangles)
    tract_names = list(coords_tract.keys())
    tract_coords_array = np.array([coords_tract[name] for name in tract_names])

    ax.scatter(tract_coords_array[:, 0], tract_coords_array[:, 1], tract_coords_array[:, 2],
               c='#e74c3c', s=150, alpha=0.9, edgecolors='black', linewidths=1.5,
               label='White Matter Tracts', marker='^')

    # Draw connections
    concordant_count = 0
    discordant_count = 0

    for _, row in pairs_df.iterrows():
        tract = row['Tract']
        cortex = row['Cortex']

        if tract not in coords_tract or cortex not in coords_cortex:
            continue

        start = coords_tract[tract]
        end = coords_cortex[cortex]

        if row['Concordant']:
            color = '#27ae60'  # Green
            alpha = 0.7
            linewidth = 2.5
            concordant_count += 1
        else:
            color = '#e74c3c'  # Red
            alpha = 0.5
            linewidth = 1.5
            discordant_count += 1

        # Draw line
        ax.plot([start[0], end[0]], [start[1], end[1]], [start[2], end[2]],
                color=color, alpha=alpha, linewidth=linewidth)

    # Set labels and title
    ax.set_xlabel('L ← → R', fontsize=11, fontweight='bold')
    ax.set_ylabel('Post ← → Ant', fontsize=11, fontweight='bold')
    ax.set_zlabel('Inf ← → Sup', fontsize=11, fontweight='bold')

    # Set equal aspect ratio
    max_range = 80
    ax.set_xlim([-max_range, max_range])
    ax.set_ylim([-max_range, max_range])
    ax.set_zlim([-20, max_range])

    # Set viewing angle
    ax.view_init(elev=15, azim=45)

    # Title with concordance stats
    total = concordant_count + discordant_count
    concordance_pct = (concordant_count / total * 100) if total > 0 else 0

    outcome = {'FAR1': 'Clinical Responder', 'FAR3': 'Partial Responder', 'FAR4': 'Non-Responder'}[participant]
    title_color = PARTICIPANT_COLORS[participant]  # Use styling guide colors

    title_text = (f'{participant} ({outcome})\n'
                 f'Concordance: {concordance_pct:.1f}%\n'
                 f'{concordant_count} concordant / {discordant_count} discordant\n'
                 f'(n={total} anatomical pairs)')

    ax.set_title(title_text, fontsize=12, fontweight='bold', color=title_color, pad=15)

    return concordant_count, discordant_count

def create_improved_brain_visualization():
    """Create improved brain visualization"""

    # Load data
    concordance_data = load_concordance_data()

    # Create figure with 3 subplots - significantly increased height to prevent all overlaps
    fig = plt.figure(figsize=(20, 12))

    # FAR1
    ax1 = fig.add_subplot(1, 3, 1, projection='3d')
    c1, d1 = plot_brain_connections_improved(ax1, concordance_data['FAR1'], 'FAR1',
                                             TRACT_COORDS, CORTEX_COORDS)

    # FAR3
    ax2 = fig.add_subplot(1, 3, 2, projection='3d')
    c2, d2 = plot_brain_connections_improved(ax2, concordance_data['FAR3'], 'FAR3',
                                             TRACT_COORDS, CORTEX_COORDS)

    # FAR4
    ax3 = fig.add_subplot(1, 3, 3, projection='3d')
    c3, d3 = plot_brain_connections_improved(ax3, concordance_data['FAR4'], 'FAR4',
                                             TRACT_COORDS, CORTEX_COORDS)

    # Add comprehensive legend
    legend_elements = [
        mpatches.Patch(color='#27ae60', label='Concordant Connection\n(both regions changed same direction)', alpha=0.7),
        mpatches.Patch(color='#e74c3c', label='Discordant Connection\n(opposite directions)', alpha=0.5),
        plt.Line2D([0], [0], marker='o', color='w', markerfacecolor='#3498db',
                   markersize=14, label='Cortical Gray Matter Region', markeredgecolor='black', linewidth=1.5),
        plt.Line2D([0], [0], marker='^', color='w', markerfacecolor='#e74c3c',
                   markersize=14, label='White Matter Tract (DTI)', markeredgecolor='black', linewidth=1.5),
    ]

    fig.legend(handles=legend_elements, loc='lower center', bbox_to_anchor=(0.5, -0.05),
               ncol=4, fontsize=11, frameon=True, fancybox=True, shadow=True, title='Legend',
               title_fontsize=12)

    # Add detailed explanation
    explanation = ('CONCORDANCE: Measures whether anatomically connected brain regions (white matter tract + cortical area) '
                  'changed in coordinated patterns.\n'
                  'Green lines = Concordant (both ↑ or both ↓) | Red lines = Discordant (one ↑, one ↓)\n'
                  'High concordance (FAR1: 71.9%) indicates coordinated neuroplasticity along functional pathways.\n'
                  'Low concordance (FAR3: 34.4%, FAR4: 31.2%) indicates fragmented, non-specific structural changes.')

    fig.text(0.5, 0.01, explanation, ha='center', va='bottom', fontsize=10,
            style='italic', wrap=True,
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.7, pad=10))

    # Overall title - placed higher with better spacing
    fig.suptitle('Figure 3: Anatomical Concordance of Tract-Cortex Structural Changes\n'
                 'Coordinated Neuroplasticity (FAR1) vs. Fragmented Response (FAR3, FAR4)',
                 fontsize=14, fontweight='bold', y=0.985)

    # Spacing: suptitle at 0.985, legend at -0.05, explanation at 0.01
    # Leave generous margins: 1.5% at top for title, 15% at bottom for legend + explanation
    plt.tight_layout(rect=[0, 0.15, 1, 0.975])

    # Save
    output_file = f"{OUTPUT_DIR}/Figure3_Brain_Concordance_Improved.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"Saved: {output_file}")

    output_pdf = f"{OUTPUT_DIR}/Figure3_Brain_Concordance_Improved.pdf"
    plt.savefig(output_pdf, bbox_inches='tight', facecolor='white')
    print(f"Saved: {output_pdf}")

    plt.close()

    print("\n" + "="*60)
    print("IMPROVED BRAIN VISUALIZATION SUMMARY")
    print("="*60)
    print(f"FAR1: {c1} concordant, {d1} discordant ({c1/(c1+d1)*100:.1f}%)")
    print(f"FAR3: {c2} concordant, {d2} discordant ({c2/(c2+d2)*100:.1f}%)")
    print(f"FAR4: {c3} concordant, {d3} discordant ({c3/(c3+d3)*100:.1f}%)")
    print("\nKey improvements:")
    print("  ✓ Detailed explanation of concordance concept")
    print("  ✓ Clear axis labels (L-R, Post-Ant, Inf-Sup)")
    print("  ✓ Comprehensive legend with definitions")
    print("  ✓ Statistics in title (concordant/discordant counts)")
    print("  ✓ Clinical interpretation in caption")

if __name__ == "__main__":
    print("="*60)
    print("CREATING IMPROVED BRAIN CONCORDANCE VISUALIZATION")
    print("="*60)
    create_improved_brain_visualization()
    print("\n" + "="*60)
    print("Done!")
    print("="*60)
