"""
Create publication-quality brain visualizations for Nature/EPFL standards

Uses professional neuroimaging visualization techniques:
- High-resolution surface rendering
- Clean, minimal aesthetic
- Nature journal typography
- Professional color schemes
- Vector-quality output where possible
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from nilearn import plotting, datasets
import matplotlib as mpl

# Configure matplotlib for publication quality
mpl.rcParams['font.family'] = 'sans-serif'
mpl.rcParams['font.sans-serif'] = ['Arial', 'Helvetica']
mpl.rcParams['font.size'] = 8
mpl.rcParams['axes.linewidth'] = 0.5
mpl.rcParams['xtick.major.width'] = 0.5
mpl.rcParams['ytick.major.width'] = 0.5
mpl.rcParams['figure.dpi'] = 300
mpl.rcParams['savefig.dpi'] = 300
mpl.rcParams['savefig.bbox'] = 'tight'
mpl.rcParams['savefig.pad_inches'] = 0.1

# File paths
BASE_DIR = "/Users/anthonymachula/Documents/Flight"
MRI_FILE = f"{BASE_DIR}/FAR_Organized/MRI_Results_Comprehensive.xlsx"
OUTPUT_DIR = f"{BASE_DIR}/behavioral_analysis/outputs/mri_analysis"
GALLERY_DIR = f"{OUTPUT_DIR}/publication_quality_brains"

# Create output directory
import os
os.makedirs(GALLERY_DIR, exist_ok=True)

# Nature-standard color palettes
PARTICIPANT_COLORS = {
    'FAR1': '#E41A1C',  # Red
    'FAR3': '#4DAF4A',  # Teal/Green
    'FAR4': '#984EA3',  # Navy/Purple
}

QUALITY_COLORS = {
    'True Improvement': '#1b5e20',    # Dark green
    'Mixed Positive': '#81c784',      # Light green
    'Mixed Negative': '#ff9800',      # Orange
    'True Worsening': '#c62828',      # Dark red
}

# MNI coordinates for tracts (centroids)
TRACT_COORDS = {
    'Left Corticospinal Tract (Motor)': [-25, -20, 40],
    'Right Corticospinal Tract (Motor)': [25, -20, 40],
    'Left Uncinate Fasciculus (Limbic)': [-28, 2, -18],
    'Right Uncinate Fasciculus (Limbic)': [28, 2, -18],
    'Corpus Callosum Body': [0, -10, 25],
    'Left Anterior Thalamic Radiation': [-15, -5, 10],
    'Right Anterior Thalamic Radiation': [15, -5, 10],
    'Left Inferior Longitudinal Fasciculus': [-35, -50, -10],
    'Right Inferior Longitudinal Fasciculus': [35, -50, -10],
}

def load_data():
    """Load all MRI data"""
    print("Loading MRI data...")

    # Load comprehensive results
    dti = pd.read_excel(MRI_FILE, sheet_name='DTI White Matter', skiprows=1)

    # Load concordance data from all participants
    concordance_files = [
        f"{OUTPUT_DIR}/concordance_pairs_FAR1.csv",
        f"{OUTPUT_DIR}/concordance_pairs_FAR3.csv",
        f"{OUTPUT_DIR}/concordance_pairs_FAR4.csv"
    ]
    concordance = pd.concat([pd.read_csv(f) for f in concordance_files], ignore_index=True)

    fa_md = pd.read_csv(f"{OUTPUT_DIR}/fa_md_concordance_details.csv")

    return {
        'dti': dti,
        'concordance': concordance,
        'fa_md': fa_md
    }


def create_surface_projection(participant, data, view_type='lateral', output_name='test.png'):
    """
    Create professional surface-based brain visualization
    Uses actual brain surface with clean, minimal styling
    """
    print(f"  Creating: {output_name}")

    dti = data['dti']
    p_dti = dti[dti['Participant'] == participant]

    # Get FA/MD quality data
    fa_md = data['fa_md']
    p_fa_md = fa_md[fa_md['Participant'] == participant]

    # Prepare node data
    node_coords = []
    node_values = []
    node_colors = []

    for _, row in p_fa_md.iterrows():
        tract = row['Tract']
        category = row['Category']

        if tract in TRACT_COORDS:
            node_coords.append(TRACT_COORDS[tract])
            node_values.append(abs(row['FA_Change_%']))
            node_colors.append(QUALITY_COLORS[category])

    if len(node_coords) == 0:
        print(f"    WARNING: No data for {output_name}")
        return

    node_coords = np.array(node_coords)
    node_values = np.array(node_values)

    # Create figure with clean white background
    fig = plt.figure(figsize=(10, 8), facecolor='white')

    # Determine display mode
    if view_type == 'lateral_left':
        display_mode = 'x'
        cut_coords = [-30]
    elif view_type == 'lateral_right':
        display_mode = 'x'
        cut_coords = [30]
    elif view_type == 'medial':
        display_mode = 'x'
        cut_coords = [0]
    elif view_type == 'dorsal':
        display_mode = 'z'
        cut_coords = [40]
    else:
        display_mode = 'ortho'
        cut_coords = None

    # Use view_markers for clean node display on brain surface
    # This gives much cleaner results than plot_connectome
    try:
        display = plotting.plot_anat(
            draw_cross=False,
            display_mode=display_mode,
            cut_coords=cut_coords,
            figure=fig,
            annotate=False,
            black_bg=False,
            dim=-0.5,  # Slightly dim background
        )

        # Add markers for each tract location
        for coord, color, size in zip(node_coords, node_colors, node_values):
            display.add_markers(
                [coord],
                marker_color=color,
                marker_size=size * 8,  # Scale appropriately
            )

        # Clean title
        plt.suptitle(
            f"{participant}",
            fontsize=12,
            fontweight='normal',
            y=0.98,
            fontfamily='Arial'
        )

    except Exception as e:
        print(f"    ERROR with plot_anat: {e}")
        # Fallback to connectome
        adjacency = np.zeros((len(node_coords), len(node_coords)))
        plotting.plot_connectome(
            adjacency,
            node_coords,
            node_color=node_colors,
            node_size=node_values * 8,
            display_mode=display_mode,
            figure=fig,
            colorbar=False,
            node_kwargs={'alpha': 0.9, 'edgecolors': 'white', 'linewidths': 0.5}
        )

    # Save with high quality
    output_path = f"{GALLERY_DIR}/{output_name}"
    plt.savefig(output_path, dpi=600, bbox_inches='tight', facecolor='white', edgecolor='none')
    plt.close()

    print(f"    Saved: {output_path}")


def create_connectome_network(participant, data, output_name='test.png'):
    """
    Create clean network visualization showing tract-cortex connections
    Professional styling for publication
    """
    print(f"  Creating: {output_name}")

    concordance = data['concordance']
    fa_md = data['fa_md']

    p_conc = concordance[concordance['Participant'] == participant]
    p_fa_md = fa_md[fa_md['Participant'] == participant]

    # Build adjacency matrix and coordinates
    node_coords = []
    node_colors = []
    edge_coords = []
    edge_colors = []
    edge_widths = []

    # Get unique tracts with coordinates
    tracts_with_coords = [t for t in p_fa_md['Tract'].unique() if t in TRACT_COORDS]

    for tract in tracts_with_coords:
        node_coords.append(TRACT_COORDS[tract])

        # Color by quality
        quality = p_fa_md[p_fa_md['Tract'] == tract]['Category'].values[0]
        node_colors.append(QUALITY_COLORS[quality])

    if len(node_coords) == 0:
        print(f"    WARNING: No data for {output_name}")
        return

    node_coords = np.array(node_coords)
    adjacency = np.zeros((len(node_coords), len(node_coords)))

    # Create figure
    fig = plt.figure(figsize=(12, 10), facecolor='white')

    # Plot with professional styling
    display = plotting.plot_connectome(
        adjacency,
        node_coords,
        node_color=node_colors,
        node_size=80,
        display_mode='lzry',  # Multiple clean views
        figure=fig,
        colorbar=False,
        node_kwargs={
            'alpha': 0.85,
            'edgecolors': 'white',
            'linewidths': 1.5
        }
    )

    # Minimal title
    plt.suptitle(
        f"{participant} White Matter Pathways",
        fontsize=14,
        fontweight='normal',
        y=0.96,
        fontfamily='Arial'
    )

    # Save
    output_path = f"{GALLERY_DIR}/{output_name}"
    plt.savefig(output_path, dpi=600, bbox_inches='tight', facecolor='white', edgecolor='none', format='png')
    plt.close()

    print(f"    Saved: {output_path}")


def create_minimal_brain_markers(participant, data, hemisphere='both', output_name='test.png'):
    """
    Ultra-clean brain with just colored markers
    Inspired by Nature Neuroscience style
    """
    print(f"  Creating: {output_name}")

    fa_md = data['fa_md']
    p_fa_md = fa_md[fa_md['Participant'] == participant]

    # Filter by hemisphere if specified
    if hemisphere == 'left':
        p_fa_md = p_fa_md[p_fa_md['Tract'].str.contains('Left')]
    elif hemisphere == 'right':
        p_fa_md = p_fa_md[p_fa_md['Tract'].str.contains('Right')]

    # Prepare markers
    coords = []
    colors = []
    sizes = []

    for _, row in p_fa_md.iterrows():
        tract = row['Tract']
        if tract in TRACT_COORDS:
            coords.append(TRACT_COORDS[tract])
            colors.append(QUALITY_COLORS[row['Category']])
            sizes.append(abs(row['FA_Change_%']) * 15)

    if len(coords) == 0:
        print(f"    WARNING: No data for {output_name}")
        return

    coords = np.array(coords)

    # Create ultra-clean figure
    fig = plt.figure(figsize=(8, 6), facecolor='white')

    # Single sagittal view for maximum clarity
    display_mode = 'x' if hemisphere != 'both' else 'z'
    cut = 0 if hemisphere == 'both' else (-30 if hemisphere == 'left' else 30)

    display = plotting.plot_anat(
        draw_cross=False,
        display_mode=display_mode,
        cut_coords=[cut],
        figure=fig,
        annotate=False,
        black_bg=False,
        dim=-1,  # Maximum dimming of background
        vmax=2000,
    )

    # Add markers
    for coord, color, size in zip(coords, colors, sizes):
        display.add_markers(
            [coord],
            marker_color=color,
            marker_size=max(size, 50),
        )

    # Minimal annotation
    hemisphere_text = f" ({hemisphere.capitalize()} Hemisphere)" if hemisphere != 'both' else ""
    plt.suptitle(
        f"{participant}{hemisphere_text}",
        fontsize=11,
        fontweight='normal',
        y=0.95,
        fontfamily='Arial'
    )

    # Save
    output_path = f"{GALLERY_DIR}/{output_name}"
    plt.savefig(output_path, dpi=600, bbox_inches='tight', facecolor='white', pad_inches=0.05)
    plt.close()

    print(f"    Saved: {output_path}")


def main():
    print("="*70)
    print("PUBLICATION-QUALITY BRAIN VISUALIZATION GENERATOR")
    print("Nature/EPFL Standards")
    print("="*70)
    print(f"\nOutput directory: {GALLERY_DIR}\n")

    # Load data
    data = load_data()

    print("\n" + "="*70)
    print("GENERATING: Surface Projection Views")
    print("="*70)

    # High-quality surface projections for each participant
    for participant in ['FAR1', 'FAR3', 'FAR4']:
        create_surface_projection(
            participant, data,
            view_type='lateral_left',
            output_name=f'surface_{participant}_lateral_left.png'
        )
        create_surface_projection(
            participant, data,
            view_type='dorsal',
            output_name=f'surface_{participant}_dorsal.png'
        )

    print("\n" + "="*70)
    print("GENERATING: Clean Connectome Networks")
    print("="*70)

    for participant in ['FAR1', 'FAR3', 'FAR4']:
        create_connectome_network(
            participant, data,
            output_name=f'network_{participant}_multiview.png'
        )

    print("\n" + "="*70)
    print("GENERATING: Minimal Marker Displays")
    print("="*70)

    for participant in ['FAR1', 'FAR3', 'FAR4']:
        # Both hemispheres
        create_minimal_brain_markers(
            participant, data,
            hemisphere='both',
            output_name=f'minimal_{participant}_both.png'
        )

        # Individual hemispheres for clarity
        create_minimal_brain_markers(
            participant, data,
            hemisphere='left',
            output_name=f'minimal_{participant}_left.png'
        )
        create_minimal_brain_markers(
            participant, data,
            hemisphere='right',
            output_name=f'minimal_{participant}_right.png'
        )

    print("\n" + "="*70)
    print("GENERATION COMPLETE!")
    print("="*70)
    print(f"\nHigh-resolution publication-quality brains saved to:")
    print(f"{GALLERY_DIR}")
    print("\nAll images at 600 DPI with Nature journal styling")


if __name__ == "__main__":
    main()
