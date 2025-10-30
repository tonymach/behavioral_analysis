"""
Generate comprehensive glass brain gallery (30-40 variations)
Shows concordance, FA/MD quality, magnitude from different angles
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from nilearn import plotting
import os

# File paths
BASE_DIR = "/Users/anthonymachula/Documents/Flight"
OUTPUT_DIR = f"{BASE_DIR}/behavioral_analysis/outputs/mri_analysis"
GALLERY_DIR = f"{OUTPUT_DIR}/glass_brain_gallery"

# Participant colors
PARTICIPANT_COLORS = {
    'FAR1': '#E41A1C',  # Red
    'FAR3': '#4DAF4A',  # Teal
    'FAR4': '#984EA3',  # Navy
}

# MNI coordinates for tracts (midpoint approximations)
TRACT_COORDS = {
    'Left Corticospinal Tract (Motor)': [-25, -20, 40],
    'Right Corticospinal Tract (Motor)': [25, -20, 40],
    'Left Anterior Thalamic Radiation': [-20, -10, 15],
    'Right Anterior Thalamic Radiation': [20, -10, 15],
    'Left Inferior Longitudinal Fasciculus': [-40, -40, -10],
    'Right Inferior Longitudinal Fasciculus': [40, -40, -10],
    'Left Uncinate Fasciculus (Limbic)': [-25, 5, -10],
    'Right Uncinate Fasciculus (Limbic)': [25, 5, -10],
    'Corpus Callosum Body': [0, 0, 30],
}

# MNI coordinates for cortical regions
CORTEX_COORDS = {
    'Left Primary Motor Cortex': [-35, -10, 55],
    'Right Primary Motor Cortex': [35, -10, 55],
    'Left Primary Sensory Cortex': [-40, -25, 55],
    'Right Primary Sensory Cortex': [40, -25, 55],
    'Left Paracentral (Supplementary Motor)': [-5, -25, 60],
    'Right Paracentral (Supplementary Motor)': [5, -25, 60],
    'Left Superior Parietal': [-25, -60, 55],
    'Right Superior Parietal': [25, -60, 55],
    'Left Inferior Parietal': [-40, -50, 45],
    'Right Inferior Parietal': [40, -50, 45],
    'Left Superior Frontal': [-15, 30, 45],
    'Right Superior Frontal': [15, 30, 45],
    'Left Rostral Anterior Cingulate': [-5, 35, 20],
    'Right Rostral Anterior Cingulate': [5, 35, 20],
    'Left Caudal Anterior Cingulate': [-5, 10, 30],
    'Right Caudal Anterior Cingulate': [5, 10, 30],
    'Left Superior Temporal': [-55, -25, 10],
    'Right Superior Temporal': [55, -25, 10],
    'Left Precuneus': [-10, -60, 40],
    'Right Precuneus': [10, -60, 40],
    'Left Caudal Middle Frontal': [-35, 10, 40],
    'Right Caudal Middle Frontal': [35, 10, 40],
}

def load_data():
    """Load all necessary data"""
    print("Loading data...")

    # Concordance pairs
    far1_conc = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR1.csv")
    far3_conc = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR3.csv")
    far4_conc = pd.read_csv(f"{OUTPUT_DIR}/concordance_pairs_FAR4.csv")

    # FA/MD quality
    fa_md = pd.read_csv(f"{OUTPUT_DIR}/fa_md_concordance_details.csv")

    # DTI data for magnitude
    dti = pd.read_excel(f"{BASE_DIR}/FAR_Organized/MRI_Results_Comprehensive.xlsx",
                        sheet_name='DTI White Matter', skiprows=1)

    return {
        'concordance': {'FAR1': far1_conc, 'FAR3': far3_conc, 'FAR4': far4_conc},
        'fa_md': fa_md,
        'dti': dti
    }

# ==================== SET 1: CONCORDANCE GLASS BRAINS ====================

def generate_concordance_glass_brain(participant, data, view='ortho',
                                    filter_type='all', output_name='test.png'):
    """
    Generate glass brain showing tract-cortex concordant connections

    Args:
        participant: 'FAR1', 'FAR3', or 'FAR4'
        data: concordance dataframe
        view: 'ortho', 'lateral', 'sagittal', 'axial'
        filter_type: 'all', 'concordant_only', 'discordant_only'
        output_name: filename to save
    """
    print(f"  Generating: {output_name}")

    # Prepare connection matrix and coordinates
    connections = []
    node_coords = []
    node_colors = []
    edge_colors = []
    edge_widths = []

    # Get unique nodes
    unique_nodes = {}
    node_idx = 0

    for _, row in data.iterrows():
        tract = row['Tract']
        cortex = row['Cortex']
        concordant = row['Concordant']

        # Filter based on type
        if filter_type == 'concordant_only' and not concordant:
            continue
        if filter_type == 'discordant_only' and concordant:
            continue

        # Check if nodes exist in our coordinate dictionaries
        if tract not in TRACT_COORDS or cortex not in CORTEX_COORDS:
            continue

        # Add nodes if not already added
        if tract not in unique_nodes:
            unique_nodes[tract] = node_idx
            node_coords.append(TRACT_COORDS[tract])
            node_colors.append('#bdc3c7')  # Gray for tracts
            node_idx += 1

        if cortex not in unique_nodes:
            unique_nodes[cortex] = node_idx
            node_coords.append(CORTEX_COORDS[cortex])
            node_colors.append('#95a5a6')  # Gray for cortex
            node_idx += 1

        # Add connection
        connections.append([unique_nodes[tract], unique_nodes[cortex]])

        # Color and width based on concordance
        if concordant:
            edge_colors.append('#27ae60')  # Green
            edge_widths.append(4.0)
        else:
            edge_colors.append('#95a5a6')  # Gray
            edge_widths.append(1.0)

    if len(connections) == 0:
        print(f"    WARNING: No connections found for {output_name}")
        return

    # Convert to numpy arrays
    node_coords = np.array(node_coords)
    adjacency_matrix = np.zeros((len(node_coords), len(node_coords)))

    for idx, (i, j) in enumerate(connections):
        adjacency_matrix[i, j] = edge_widths[idx]

    # Create glass brain plot
    fig = plt.figure(figsize=(12, 8))

    # Determine display mode based on view
    if view == 'ortho':
        display_mode = 'ortho'
    elif view == 'lateral':
        display_mode = 'x'
    elif view == 'sagittal':
        display_mode = 'x'
    elif view == 'axial':
        display_mode = 'z'
    else:
        display_mode = 'ortho'

    # Plot
    plotting.plot_connectome(
        adjacency_matrix,
        node_coords,
        node_color=node_colors,
        node_size=30,
        edge_cmap='RdYlGn',  # Red-Yellow-Green colormap
        edge_vmin=0,
        edge_vmax=5,
        display_mode=display_mode,
        figure=fig,
        title=f"{participant} - Tract-Cortex Concordance ({view.capitalize()} View)"
    )

    # Save
    output_path = f"{GALLERY_DIR}/set_01_concordance/{output_name}"
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()

    print(f"    Saved: {output_path}")

# ==================== MAIN GENERATION FUNCTION ====================

def generate_set_01_concordance(data):
    """Generate Set 1: 12 concordance variations"""
    print("\n" + "="*70)
    print("GENERATING SET 1: CONCORDANCE GLASS BRAINS (12 variations)")
    print("="*70)

    concordance_data = data['concordance']

    # 1. FAR1 - lateral view
    generate_concordance_glass_brain(
        'FAR1', concordance_data['FAR1'], view='lateral', filter_type='all',
        output_name='var_01_FAR1_lateral_all.png'
    )

    # 2. FAR1 - sagittal view
    generate_concordance_glass_brain(
        'FAR1', concordance_data['FAR1'], view='sagittal', filter_type='all',
        output_name='var_02_FAR1_sagittal_all.png'
    )

    # 3. FAR1 - axial view
    generate_concordance_glass_brain(
        'FAR1', concordance_data['FAR1'], view='axial', filter_type='all',
        output_name='var_03_FAR1_axial_all.png'
    )

    # 4. FAR1 - ortho view
    generate_concordance_glass_brain(
        'FAR1', concordance_data['FAR1'], view='ortho', filter_type='all',
        output_name='var_04_FAR1_ortho_all.png'
    )

    # 5. FAR3 - ortho view
    generate_concordance_glass_brain(
        'FAR3', concordance_data['FAR3'], view='ortho', filter_type='all',
        output_name='var_05_FAR3_ortho_all.png'
    )

    # 6. FAR4 - ortho view
    generate_concordance_glass_brain(
        'FAR4', concordance_data['FAR4'], view='ortho', filter_type='all',
        output_name='var_06_FAR4_ortho_all.png'
    )

    # 7-8. FAR1 - concordant/discordant only
    generate_concordance_glass_brain(
        'FAR1', concordance_data['FAR1'], view='ortho', filter_type='concordant_only',
        output_name='var_07_FAR1_ortho_concordant_only.png'
    )

    generate_concordance_glass_brain(
        'FAR1', concordance_data['FAR1'], view='lateral', filter_type='concordant_only',
        output_name='var_08_FAR1_lateral_concordant_only.png'
    )

    # 9-10. FAR3 and FAR4 lateral views
    generate_concordance_glass_brain(
        'FAR3', concordance_data['FAR3'], view='lateral', filter_type='all',
        output_name='var_09_FAR3_lateral_all.png'
    )

    generate_concordance_glass_brain(
        'FAR4', concordance_data['FAR4'], view='lateral', filter_type='all',
        output_name='var_10_FAR4_lateral_all.png'
    )

    # 11-12. Different perspectives
    generate_concordance_glass_brain(
        'FAR1', concordance_data['FAR1'], view='lateral', filter_type='discordant_only',
        output_name='var_11_FAR1_lateral_discordant_only.png'
    )

    generate_concordance_glass_brain(
        'FAR4', concordance_data['FAR4'], view='ortho', filter_type='discordant_only',
        output_name='var_12_FAR4_ortho_discordant_only.png'
    )

    print("\n✓ Set 1 complete: 12 concordance glass brains generated")

# ==================== SET 2: FA/MD QUALITY GLASS BRAINS ====================

def generate_quality_glass_brain(participant, fa_md_data, dti_data, view='ortho',
                                 filter_type='all', output_name='test.png'):
    """
    Generate glass brain showing white matter tracts colored by FA/MD quality

    Quality colors:
    - Dark green: True improvement (FA↑ MD↓)
    - Light green: Mixed positive (FA↑ MD↑)
    - Orange: Mixed negative (FA↓ MD↓)
    - Red: True worsening (FA↓ MD↑)
    """
    print(f"  Generating: {output_name}")

    # Filter FA/MD data for participant
    p_fa_md = fa_md_data[fa_md_data['Participant'] == participant]

    # Quality color mapping
    quality_colors = {
        'True Improvement': '#27ae60',    # Dark green
        'Mixed Positive': '#7dcea0',      # Light green
        'Mixed Negative': '#e67e22',      # Orange
        'True Worsening': '#c0392b',      # Red
    }

    # Get tract coordinates and colors
    node_coords = []
    node_colors = []
    node_sizes = []

    for _, row in p_fa_md.iterrows():
        tract = row['Tract']
        category = row['Category']

        # Filter if needed
        if filter_type == 'true_improvement_only' and category != 'True Improvement':
            continue
        if filter_type == 'true_worsening_only' and category != 'True Worsening':
            continue

        if tract in TRACT_COORDS:
            node_coords.append(TRACT_COORDS[tract])
            node_colors.append(quality_colors.get(category, '#95a5a6'))
            # Size by magnitude (abs FA change)
            size = abs(row['FA_Change_%']) * 20  # Scale for visibility
            node_sizes.append(max(50, size))  # Minimum size 50

    if len(node_coords) == 0:
        print(f"    WARNING: No tracts found for {output_name}")
        return

    # Convert to numpy
    node_coords = np.array(node_coords)

    # Create empty adjacency (just showing nodes, no connections)
    adjacency_matrix = np.zeros((len(node_coords), len(node_coords)))

    # Determine display mode
    if view == 'ortho':
        display_mode = 'ortho'
    elif view == 'lateral':
        display_mode = 'x'
    elif view == 'axial':
        display_mode = 'z'
    else:
        display_mode = 'ortho'

    # Plot
    fig = plt.figure(figsize=(12, 8))

    plotting.plot_connectome(
        adjacency_matrix,
        node_coords,
        node_color=node_colors,
        node_size=node_sizes,
        display_mode=display_mode,
        figure=fig,
        title=f"{participant} - FA/MD Quality ({view.capitalize()} View)",
        colorbar=False  # No colorbar for node-only displays
    )

    # Save
    output_path = f"{GALLERY_DIR}/set_02_fa_md_quality/{output_name}"
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()

    print(f"    Saved: {output_path}")

def generate_set_02_fa_md_quality(data):
    """Generate Set 2: 12 FA/MD quality variations"""
    print("\n" + "="*70)
    print("GENERATING SET 2: FA/MD QUALITY GLASS BRAINS (12 variations)")
    print("="*70)

    fa_md = data['fa_md']
    dti = data['dti']

    # 1-3. FAR1 different views
    for idx, view in enumerate(['ortho', 'lateral', 'axial'], start=1):
        generate_quality_glass_brain(
            'FAR1', fa_md, dti, view=view, filter_type='all',
            output_name=f'var_{idx:02d}_FAR1_{view}_all.png'
        )

    # 4-6. FAR3 and FAR4 ortho views
    generate_quality_glass_brain(
        'FAR3', fa_md, dti, view='ortho', filter_type='all',
        output_name='var_04_FAR3_ortho_all.png'
    )

    generate_quality_glass_brain(
        'FAR4', fa_md, dti, view='ortho', filter_type='all',
        output_name='var_05_FAR4_ortho_all.png'
    )

    generate_quality_glass_brain(
        'FAR4', fa_md, dti, view='lateral', filter_type='all',
        output_name='var_06_FAR4_lateral_all.png'
    )

    # 7-9. Lateral views for all
    for idx, participant in enumerate(['FAR1', 'FAR3', 'FAR4'], start=7):
        generate_quality_glass_brain(
            participant, fa_md, dti, view='lateral', filter_type='all',
            output_name=f'var_{idx:02d}_{participant}_lateral_quality.png'
        )

    # 10. FAR1 - true improvement only
    generate_quality_glass_brain(
        'FAR1', fa_md, dti, view='ortho', filter_type='true_improvement_only',
        output_name='var_10_FAR1_ortho_true_improvement_only.png'
    )

    # 11. FAR4 - true worsening only (dramatic!)
    generate_quality_glass_brain(
        'FAR4', fa_md, dti, view='ortho', filter_type='true_worsening_only',
        output_name='var_11_FAR4_ortho_true_worsening_only.png'
    )

    # 12. FAR3 mixed
    generate_quality_glass_brain(
        'FAR3', fa_md, dti, view='lateral', filter_type='all',
        output_name='var_12_FAR3_lateral_quality_mixed.png'
    )

    print("\n✓ Set 2 complete: 12 FA/MD quality glass brains generated")

# ==================== SET 3: MAGNITUDE GLASS BRAINS ====================

def generate_magnitude_glass_brain(participant, dti_data, view='ortho',
                                   top_n=None, output_name='test.png'):
    """
    Generate glass brain with tract size by magnitude of FA change
    """
    print(f"  Generating: {output_name}")

    # Filter for participant
    p_dti = dti_data[dti_data['Participant'] == participant].copy()

    # Sort by absolute FA change if top_n specified
    if top_n:
        p_dti['abs_fa_change'] = p_dti['FA Change (%)'].abs()
        p_dti = p_dti.nlargest(top_n, 'abs_fa_change')

    node_coords = []
    node_colors = []
    node_sizes = []

    for _, row in p_dti.iterrows():
        tract = row['White Matter Tract']
        fa_change = row['FA Change (%)']

        if tract in TRACT_COORDS:
            node_coords.append(TRACT_COORDS[tract])

            # Color by direction
            if fa_change > 0:
                node_colors.append('#27ae60')  # Green for increase
            else:
                node_colors.append('#c0392b')  # Red for decrease

            # Size by magnitude
            size = abs(fa_change) * 25  # Scale factor
            node_sizes.append(max(100, size))  # Minimum 100

    if len(node_coords) == 0:
        print(f"    WARNING: No tracts found for {output_name}")
        return

    node_coords = np.array(node_coords)
    adjacency_matrix = np.zeros((len(node_coords), len(node_coords)))

    # Determine display mode
    display_mode = 'ortho' if view == 'ortho' else 'x'

    # Plot
    fig = plt.figure(figsize=(12, 8))

    top_str = f" (Top {top_n})" if top_n else ""
    plotting.plot_connectome(
        adjacency_matrix,
        node_coords,
        node_color=node_colors,
        node_size=node_sizes,
        display_mode=display_mode,
        figure=fig,
        title=f"{participant} - FA Magnitude{top_str} ({view.capitalize()} View)",
        colorbar=False
    )

    # Save
    output_path = f"{GALLERY_DIR}/set_03_magnitude/{output_name}"
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()

    print(f"    Saved: {output_path}")

def generate_set_03_magnitude(data):
    """Generate Set 3: 10 magnitude variations"""
    print("\n" + "="*70)
    print("GENERATING SET 3: MAGNITUDE GLASS BRAINS (10 variations)")
    print("="*70)

    dti = data['dti']

    # 1-3. All participants ortho view, all tracts
    for idx, participant in enumerate(['FAR1', 'FAR3', 'FAR4'], start=1):
        generate_magnitude_glass_brain(
            participant, dti, view='ortho', top_n=None,
            output_name=f'var_{idx:02d}_{participant}_ortho_all.png'
        )

    # 4-6. Lateral views
    for idx, participant in enumerate(['FAR1', 'FAR3', 'FAR4'], start=4):
        generate_magnitude_glass_brain(
            participant, dti, view='lateral', top_n=None,
            output_name=f'var_{idx:02d}_{participant}_lateral_all.png'
        )

    # 7-9. Top 3 tracts only
    for idx, participant in enumerate(['FAR1', 'FAR3', 'FAR4'], start=7):
        generate_magnitude_glass_brain(
            participant, dti, view='ortho', top_n=3,
            output_name=f'var_{idx:02d}_{participant}_ortho_top3.png'
        )

    # 10. FAR1 top 5
    generate_magnitude_glass_brain(
        'FAR1', dti, view='lateral', top_n=5,
        output_name='var_10_FAR1_lateral_top5.png'
    )

    print("\n✓ Set 3 complete: 10 magnitude glass brains generated")

# ==================== SET 4: TRACT-SPECIFIC COMPARISONS ====================

def generate_tract_specific_glass_brain(tract_filter, data, output_name='test.png'):
    """
    Generate glass brain showing specific tracts across all participants
    """
    print(f"  Generating: {output_name}")

    dti = data['dti']

    # Filter for specific tracts
    if tract_filter == 'motor':
        tract_names = ['Left Corticospinal Tract (Motor)', 'Right Corticospinal Tract (Motor)']
        title = "Motor Pathways (Corticospinal Tracts)"
    elif tract_filter == 'limbic':
        tract_names = ['Left Uncinate Fasciculus (Limbic)', 'Right Uncinate Fasciculus (Limbic)']
        title = "Limbic Pathways (Uncinate Fasciculus)"
    elif tract_filter == 'corpus':
        tract_names = ['Corpus Callosum Body']
        title = "Interhemispheric Connection (Corpus Callosum)"
    else:
        return

    # Get data for these tracts
    filtered_dti = dti[dti['White Matter Tract'].isin(tract_names)]

    node_coords = []
    node_colors = []
    node_sizes = []

    for _, row in filtered_dti.iterrows():
        tract = row['White Matter Tract']
        participant = row['Participant']
        fa_change = row['FA Change (%)']

        if tract in TRACT_COORDS:
            node_coords.append(TRACT_COORDS[tract])
            node_colors.append(PARTICIPANT_COLORS[participant])

            # Size by magnitude
            size = abs(fa_change) * 25
            node_sizes.append(max(100, size))

    if len(node_coords) == 0:
        return

    node_coords = np.array(node_coords)
    adjacency_matrix = np.zeros((len(node_coords), len(node_coords)))

    # Plot
    fig = plt.figure(figsize=(12, 8))

    plotting.plot_connectome(
        adjacency_matrix,
        node_coords,
        node_color=node_colors,
        node_size=node_sizes,
        display_mode='ortho',
        figure=fig,
        title=title,
        colorbar=False
    )

    # Save
    output_path = f"{GALLERY_DIR}/set_04_tract_specific/{output_name}"
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()

    print(f"    Saved: {output_path}")

def generate_set_04_tract_specific(data):
    """Generate Set 4: 6 tract-specific comparisons"""
    print("\n" + "="*70)
    print("GENERATING SET 4: TRACT-SPECIFIC COMPARISONS (6 variations)")
    print("="*70)

    # 1-2. Motor pathways
    generate_tract_specific_glass_brain(
        'motor', data, output_name='var_01_motor_pathways_comparison.png'
    )

    # 3-4. Limbic pathways
    generate_tract_specific_glass_brain(
        'limbic', data, output_name='var_02_limbic_pathways_comparison.png'
    )

    # 5-6. Corpus callosum
    generate_tract_specific_glass_brain(
        'corpus', data, output_name='var_03_corpus_callosum_comparison.png'
    )

    # Add more individual participant tract views
    dti = data['dti']

    # 4. FAR1 motor only
    far1_motor = dti[(dti['Participant'] == 'FAR1') &
                     (dti['White Matter Tract'].str.contains('Corticospinal'))]
    if len(far1_motor) > 0:
        generate_magnitude_glass_brain(
            'FAR1', far1_motor, view='lateral', top_n=None,
            output_name='var_04_FAR1_motor_only.png'
        )

    # 5. FAR3 right hemisphere focus
    far3_right = dti[(dti['Participant'] == 'FAR3') &
                     (dti['White Matter Tract'].str.contains('Right'))]
    if len(far3_right) > 0:
        generate_magnitude_glass_brain(
            'FAR3', far3_right, view='lateral', top_n=None,
            output_name='var_05_FAR3_right_hemisphere.png'
        )

    # 6. FAR4 all decreases
    generate_magnitude_glass_brain(
        'FAR4', dti[dti['Participant'] == 'FAR4'], view='ortho', top_n=None,
        output_name='var_06_FAR4_all_decreases.png'
    )

    print("\n✓ Set 4 complete: 6 tract-specific glass brains generated")

# ==================== MAIN ====================

def main():
    print("="*70)
    print("GLASS BRAIN GALLERY GENERATOR")
    print("="*70)
    print(f"\nOutput directory: {GALLERY_DIR}")
    print("\nGenerating 40 glass brain visualizations...")
    print("This will take approximately 5-10 minutes.\n")

    # Load data
    data = load_data()

    # Generate all sets
    generate_set_01_concordance(data)
    generate_set_02_fa_md_quality(data)
    generate_set_03_magnitude(data)
    generate_set_04_tract_specific(data)

    print("\n" + "="*70)
    print("GALLERY GENERATION COMPLETE!")
    print("="*70)
    print(f"\nTotal images generated: 40")
    print(f"  Set 1 (Concordance): 12 images")
    print(f"  Set 2 (FA/MD Quality): 12 images")
    print(f"  Set 3 (Magnitude): 10 images")
    print(f"  Set 4 (Tract-Specific): 6 images")
    print(f"\nGenerated images saved to: {GALLERY_DIR}")
    print("\nNext: Browse the gallery and pick your favorites!")

if __name__ == "__main__":
    main()
