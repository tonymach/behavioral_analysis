"""
Generate all-participant symptom trajectory overlay figure

Creates Nature-style publication-ready figure showing:
- All participants' daily symptom scores overlaid
- Normalized to percentage of intervention completion (0-100%)
- Consistent participant colors matching other figures

Output: PNG figure at 300 DPI for manuscript insertion
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
from core.logbook_loader import LogbookLoader

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent

# Set Nature journal style defaults
rcParams['font.family'] = 'sans-serif'
rcParams['font.sans-serif'] = ['Arial', 'Helvetica', 'DejaVu Sans']
rcParams['font.size'] = 8
rcParams['axes.linewidth'] = 0.5
rcParams['xtick.major.width'] = 0.5
rcParams['ytick.major.width'] = 0.5
rcParams['text.usetex'] = False

# File paths
OUTPUT_PNG = PROJECT_ROOT / 'outputs' / 'symptom_analysis' / 'all_participants_symptom_trajectories.png'

# Consistent participant color mapping (high contrast, colorblind-friendly)
PARTICIPANT_COLORS = {
    'FAR1': '#E41A1C',  # Bright red
    'FAR2': '#377EB8',  # Bright blue
    'FAR3': '#4DAF4A',  # Bright green
    'FAR4': '#984EA3',  # Purple
    'FAR6': '#FF7F00',  # Orange
    'FAR7': '#FFFF33',  # Yellow
    'FAR8': '#A65628',  # Brown
}


def generate_symptom_trajectories():
    """Generate overlaid symptom trajectories for all participants"""

    # Load logbook data
    loader = LogbookLoader()
    all_data = loader.load_all_participants()

    if not all_data:
        print("No logbook data found!")
        return

    # Create figure with 4 subplots (Total, Physical, Thinking, Emotional)
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    axes = axes.flatten()

    # Subscale scores are now auto-calculated for all participants
    metrics = [
        ('Sum', 'Total Symptom Score'),
        ('Physical', 'Physical Symptoms'),
        ('Thinking', 'Cognitive Symptoms'),
        ('Emotional', 'Emotional Symptoms')
    ]

    for idx, (metric, title) in enumerate(metrics):
        ax = axes[idx]

        # Collect normalized data for binning
        pct_bins = np.arange(0, 101, 5)  # 5% bins: 0-5, 5-10, ..., 95-100
        bin_values = {i: [] for i in pct_bins[:-1]}  # One list per bin start

        # Plot each participant with percentage normalization
        for participant, df in sorted(all_data.items()):
            if participant not in PARTICIPANT_COLORS:
                continue

            # Get symptom data
            if metric not in df.columns:
                continue

            # Calculate percentage completion for each day
            total_days = len(df)
            pct_complete = (np.arange(total_days) / total_days) * 100
            scores = df[metric].values

            # Plot trajectory
            color = PARTICIPANT_COLORS[participant]
            ax.plot(pct_complete, scores, 'o-', color=color, alpha=0.7,
                   linewidth=1.5, markersize=3, label=participant)

            # Bin data for group statistics
            for day_idx, (pct, score) in enumerate(zip(pct_complete, scores)):
                if pd.notna(score):
                    # Find appropriate bin
                    bin_idx = int(pct // 5) * 5
                    if bin_idx in bin_values:
                        bin_values[bin_idx].append(score)

        # Calculate group mean ± SEM at each percentage bin
        bin_centers = []
        means = []
        sems = []

        for bin_start in sorted(bin_values.keys()):
            values = bin_values[bin_start]
            if len(values) > 0:
                bin_centers.append(bin_start + 2.5)  # Center of bin
                means.append(np.mean(values))
                sems.append(np.std(values) / np.sqrt(len(values)))

        bin_centers = np.array(bin_centers)
        means = np.array(means)
        sems = np.array(sems)

        # Plot mean trajectory
        if len(bin_centers) > 0:
            ax.plot(bin_centers, means, 's-', color='black', linewidth=2.5,
                   markersize=5, label='Group Mean ± SEM', zorder=10)
            ax.fill_between(bin_centers, means - sems, means + sems,
                            color='black', alpha=0.2, zorder=9)

        # Count how many participants have this metric
        n_participants = sum(1 for p, df in all_data.items()
                            if p in PARTICIPANT_COLORS and metric in df.columns)

        # Formatting
        ax.set_xlabel('Intervention Completion (%)', fontsize=8)
        ax.set_ylabel('Score', fontsize=8)
        ax.set_title(f'{title} (n={n_participants})', fontsize=9, fontweight='bold', pad=6)
        ax.set_xlim(-5, 105)
        ax.grid(True, alpha=0.2, linewidth=0.5)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.tick_params(labelsize=7)

        # Add trend line (linear regression)
        if len(bin_centers) > 1:
            z = np.polyfit(bin_centers, means, 1)
            p = np.poly1d(z)
            ax.plot(bin_centers, p(bin_centers), '--', color='gray',
                   linewidth=1.5, alpha=0.7, label=f'Trend (slope={z[0]:.2f}%)')

            # Add text showing overall change
            pct_change = ((means[-1] - means[0]) / means[0]) * 100 if means[0] != 0 else 0
            ax.text(0.98, 0.98, f'{pct_change:+.1f}%',
                   transform=ax.transAxes, ha='right', va='top',
                   fontsize=9, fontweight='bold',
                   bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

    # Overall title
    fig.suptitle('Daily Symptom Trajectories Across Intervention (n=7)',
                fontsize=11, fontweight='bold', y=0.995)

    # Add participant color legend
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=color, label=pid, alpha=0.7)
                      for pid, color in sorted(PARTICIPANT_COLORS.items())]
    # Add mean indicator
    legend_elements.append(plt.Line2D([0], [0], color='black', linewidth=2.5,
                                     marker='s', markersize=5, label='Group Mean ± SEM'))

    fig.legend(handles=legend_elements, loc='lower center', ncol=8,
              bbox_to_anchor=(0.5, -0.02), frameon=False, fontsize=7,
              columnspacing=1.0, handletextpad=0.5)

    # Tight layout
    plt.tight_layout(rect=[0, 0.03, 1, 0.99])

    # Save
    OUTPUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUTPUT_PNG, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')

    print(f"✅ Generated symptom trajectories figure: {OUTPUT_PNG}")
    print(f"\nParticipants plotted: {len(all_data)}")
    for participant, df in sorted(all_data.items()):
        print(f"  {participant}: {len(df)} days")


if __name__ == '__main__':
    generate_symptom_trajectories()
