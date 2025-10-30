"""
Figure 3: Brain Concordance Visualization
3D brain plots showing concordant/discordant tract-cortex connections
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import matplotlib.patches as mpatches

# File paths
BASE_DIR = "/Users/anthonymachula/Documents/Flight"
OUTPUT_DIR = f"{BASE_DIR}/behavioral_analysis/outputs/mri_analysis"

# MNI coordinates for tracts (approximate midpoints)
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

def plot_brain_connections(ax, pairs_df, participant, coords_tract, coords_cortex):
    """Plot brain connections on 3D axes"""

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
    ax.set_xlabel('X (Left-Right)', fontsize=10, fontweight='bold')
    ax.set_ylabel('Y (Post-Ant)', fontsize=10, fontweight='bold')
    ax.set_zlabel('Z (Inf-Sup)', fontsize=10, fontweight='bold')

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

    outcome = {'FAR1': 'Responder', 'FAR3': 'Partial Responder', 'FAR4': 'Non-Responder'}[participant]
    title_color = {'FAR1': '#27ae60', 'FAR3': '#f39c12', 'FAR4': '#c0392b'}[participant]

    ax.set_title(f'{participant} ({outcome})\nConcordance: {concordance_pct:.1f}% ({concordant_count}/{total})',
                 fontsize=12, fontweight='bold', color=title_color, pad=10)

    return concordant_count, discordant_count

def create_brain_visualization():
    """Create comprehensive brain visualization"""

    # Load data
    concordance_data = load_concordance_data()

    # Create figure with 3 subplots (one for each participant)
    fig = plt.figure(figsize=(20, 7))

    # FAR1
    ax1 = fig.add_subplot(1, 3, 1, projection='3d')
    c1, d1 = plot_brain_connections(ax1, concordance_data['FAR1'], 'FAR1',
                                      TRACT_COORDS, CORTEX_COORDS)

    # FAR3
    ax2 = fig.add_subplot(1, 3, 2, projection='3d')
    c2, d2 = plot_brain_connections(ax2, concordance_data['FAR3'], 'FAR3',
                                      TRACT_COORDS, CORTEX_COORDS)

    # FAR4
    ax3 = fig.add_subplot(1, 3, 3, projection='3d')
    c3, d3 = plot_brain_connections(ax3, concordance_data['FAR4'], 'FAR4',
                                      TRACT_COORDS, CORTEX_COORDS)

    # Add legend (shared)
    legend_elements = [
        mpatches.Patch(color='#27ae60', label='Concordant Connection', alpha=0.7),
        mpatches.Patch(color='#e74c3c', label='Discordant Connection', alpha=0.5),
        plt.Line2D([0], [0], marker='o', color='w', markerfacecolor='#3498db',
                   markersize=12, label='Cortical Region', markeredgecolor='black'),
        plt.Line2D([0], [0], marker='^', color='w', markerfacecolor='#e74c3c',
                   markersize=12, label='White Matter Tract', markeredgecolor='black'),
    ]

    fig.legend(handles=legend_elements, loc='upper center', bbox_to_anchor=(0.5, 0.08),
               ncol=4, fontsize=11, frameon=True, fancybox=True, shadow=True)

    # Overall title
    fig.suptitle('Figure 3: Anatomical Concordance Visualization\nTract-Cortex Structural Change Coordination',
                 fontsize=18, fontweight='bold', y=0.98)

    plt.tight_layout(rect=[0, 0.1, 1, 0.96])

    # Save
    output_file = f"{OUTPUT_DIR}/figure3_brain_concordance_visualization.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"Saved: {output_file}")

    output_pdf = f"{OUTPUT_DIR}/figure3_brain_concordance_visualization.pdf"
    plt.savefig(output_pdf, bbox_inches='tight', facecolor='white')
    print(f"Saved: {output_pdf}")

    plt.close()

    print("\n" + "="*60)
    print("VISUALIZATION SUMMARY")
    print("="*60)
    print(f"FAR1: {c1} concordant, {d1} discordant ({c1/(c1+d1)*100:.1f}%)")
    print(f"FAR3: {c2} concordant, {d2} discordant ({c2/(c2+d2)*100:.1f}%)")
    print(f"FAR4: {c3} concordant, {d3} discordant ({c3/(c3+d3)*100:.1f}%)")

def create_2d_network_diagram():
    """Create 2D network diagram as alternative visualization"""

    concordance_data = load_concordance_data()

    fig, axes = plt.subplots(1, 3, figsize=(20, 7))

    for i, (participant, ax) in enumerate(zip(['FAR1', 'FAR3', 'FAR4'], axes)):
        pairs_df = concordance_data[participant]

        # Circular layout
        n_nodes = len(TRACT_COORDS) + len(CORTEX_COORDS)

        # Position tracts on left semicircle
        n_tracts = len(TRACT_COORDS)
        tract_angles = np.linspace(np.pi * 0.2, np.pi * 0.8, n_tracts)
        tract_positions = {name: (2 * np.cos(angle), 2 * np.sin(angle))
                          for name, angle in zip(TRACT_COORDS.keys(), tract_angles)}

        # Position cortex on right semicircle
        n_cortex = len(CORTEX_COORDS)
        cortex_angles = np.linspace(np.pi * 1.2, np.pi * 1.8, n_cortex)
        cortex_positions = {name: (2 * np.cos(angle), 2 * np.sin(angle))
                           for name, angle in zip(CORTEX_COORDS.keys(), cortex_angles)}

        # Draw connections
        concordant_count = 0
        discordant_count = 0

        for _, row in pairs_df.iterrows():
            tract = row['Tract']
            cortex = row['Cortex']

            if tract not in tract_positions or cortex not in cortex_positions:
                continue

            start = tract_positions[tract]
            end = cortex_positions[cortex]

            if row['Concordant']:
                color = '#27ae60'
                alpha = 0.6
                linewidth = 2
                concordant_count += 1
            else:
                color = '#e74c3c'
                alpha = 0.3
                linewidth = 1
                discordant_count += 1

            ax.plot([start[0], end[0]], [start[1], end[1]],
                   color=color, alpha=alpha, linewidth=linewidth)

        # Draw tract nodes
        for name, pos in tract_positions.items():
            ax.scatter(*pos, c='#e74c3c', s=300, alpha=0.9,
                      edgecolors='black', linewidths=1.5, marker='^', zorder=10)

        # Draw cortex nodes
        for name, pos in cortex_positions.items():
            ax.scatter(*pos, c='#3498db', s=300, alpha=0.9,
                      edgecolors='black', linewidths=1.5, marker='o', zorder=10)

        # Stats
        total = concordant_count + discordant_count
        concordance_pct = (concordant_count / total * 100) if total > 0 else 0

        outcome = {'FAR1': 'Responder', 'FAR3': 'Partial', 'FAR4': 'Non-Resp.'}[participant]
        title_color = {'FAR1': '#27ae60', 'FAR3': '#f39c12', 'FAR4': '#c0392b'}[participant]

        ax.set_title(f'{participant} ({outcome})\n{concordance_pct:.1f}% Concordant\n({concordant_count}/{total} pairs)',
                    fontsize=14, fontweight='bold', color=title_color)

        ax.set_xlim(-3, 3)
        ax.set_ylim(-3, 3)
        ax.set_aspect('equal')
        ax.axis('off')

    fig.suptitle('Figure 3 Alternative: Network View of Tract-Cortex Concordance',
                 fontsize=18, fontweight='bold', y=0.98)

    plt.tight_layout()

    # Save
    output_file = f"{OUTPUT_DIR}/figure3_network_diagram.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"\nSaved: {output_file}")

    plt.close()

def create_chord_diagram():
    """Create chord diagram showing connection patterns"""

    concordance_data = load_concordance_data()

    fig, axes = plt.subplots(1, 3, figsize=(21, 7), subplot_kw=dict(projection='polar'))

    for participant, ax in zip(['FAR1', 'FAR3', 'FAR4'], axes):
        pairs_df = concordance_data[participant]

        # Count concordant vs discordant
        concordant = pairs_df['Concordant'].sum()
        discordant = len(pairs_df) - concordant
        total = len(pairs_df)

        # Pie chart in polar coordinates
        sizes = [concordant, discordant]
        colors = ['#27ae60', '#e74c3c']
        explode = (0.05, 0)

        wedges, texts, autotexts = ax.pie(sizes, explode=explode, labels=None,
                                           colors=colors, autopct='%1.1f%%',
                                           startangle=90, textprops={'fontsize': 14, 'fontweight': 'bold'})

        # Title
        outcome = {'FAR1': 'Responder', 'FAR3': 'Partial', 'FAR4': 'Non-Resp.'}[participant]
        title_color = {'FAR1': '#27ae60', 'FAR3': '#f39c12', 'FAR4': '#c0392b'}[participant]

        ax.set_title(f'{participant}\n({outcome})\n{concordant}/{total} Concordant',
                    fontsize=14, fontweight='bold', color=title_color, pad=20)

    fig.suptitle('Concordance Rate Comparison', fontsize=18, fontweight='bold', y=0.98)

    plt.tight_layout()

    # Save
    output_file = f"{OUTPUT_DIR}/figure_concordance_pie_charts.png"
    plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"\nSaved: {output_file}")

    plt.close()

def main():
    """Create all brain visualizations"""
    print("="*60)
    print("CREATING BRAIN CONCORDANCE VISUALIZATIONS")
    print("="*60)

    # 3D brain visualization
    print("\n1. Creating 3D brain visualization...")
    create_brain_visualization()

    # 2D network diagram
    print("\n2. Creating 2D network diagram...")
    create_2d_network_diagram()

    # Pie charts
    print("\n3. Creating concordance pie charts...")
    create_chord_diagram()

    print("\n" + "="*60)
    print("All visualizations complete!")
    print("="*60)

if __name__ == "__main__":
    main()
