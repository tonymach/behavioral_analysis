"""
Generate individual participant pre/post trajectories for clinical measures

Creates Nature-style publication-ready figure showing:
- Individual participant lines connecting pre to post scores
- Mean trajectories with confidence intervals
- All clinical measures with clinical significance thresholds

Output: PNG figure at 300 DPI for manuscript insertion
"""
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent

# Set Nature journal style defaults
rcParams['font.family'] = 'sans-serif'
rcParams['font.sans-serif'] = ['Arial', 'Helvetica', 'DejaVu Sans']
rcParams['font.size'] = 7
rcParams['axes.linewidth'] = 0.5
rcParams['xtick.major.width'] = 0.5
rcParams['ytick.major.width'] = 0.5
rcParams['text.usetex'] = False

# File paths
CLINICAL_CSV = PROJECT_ROOT / 'data' / 'clinical' / 'participant_questionnaire_data.csv'
OUTPUT_PNG = PROJECT_ROOT / 'outputs' / 'statistics' / 'individual_clinical_trajectories.png'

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

# All measures to plot
MEASURES = [
    ('SCAT6_score', 'SCAT6', 'higher', 5.0),
    ('DHI', 'DHI', 'lower', 18.0),
    ('PSQI', 'PSQI', 'lower', 3.0),
    ('PSS', 'PSS', 'lower', 2.5),
    ('STAI', 'STAI', 'lower', 10.0),
    ('RPQ3', 'RPQ-3', 'lower', None),
    ('RPQ13', 'RPQ-13', 'lower', None),
    ('Physical_functioning', 'SF-36: PF', 'higher', 7.0),
    ('Role_limitations_physical', 'SF-36: RP', 'higher', 5.0),
    ('Role_limitations_emotional', 'SF-36: RE', 'higher', 5.0),
    ('Energy_fatigue', 'SF-36: VT', 'higher', 6.5),
    ('Emotional_wellbeing', 'SF-36: MH', 'higher', 4.0),
    ('Social_functioning', 'SF-36: SF', 'higher', 5.0),
    ('Pain', 'SF-36: BP', 'higher', 10.0),
    ('General_health', 'SF-36: GH', 'higher', 5.0),
    ('BRIEF_A', 'BRIEF-A', 'lower', None),
]


def generate_trajectories_figure():
    """Generate individual trajectories figure"""

    # Load data
    df = pd.read_csv(CLINICAL_CSV)

    # Pivot to get pre/post pairs
    pre_df = df[df['Session'] == 'PRE'].set_index('Participant')
    post_df = df[df['Session'] == 'POST'].set_index('Participant')

    # Create figure with subplots (4 rows x 4 columns for 16 measures)
    fig, axes = plt.subplots(4, 4, figsize=(10, 12))
    axes = axes.flatten()

    for idx, (col_name, display_name, direction, mcid) in enumerate(MEASURES):
        ax = axes[idx]

        # Get pre/post values
        participants = []
        pre_vals = []
        post_vals = []

        for participant in pre_df.index:
            if participant in post_df.index:
                pre_val = pre_df.loc[participant, col_name]
                post_val = post_df.loc[participant, col_name]

                if pd.notna(pre_val) and pd.notna(post_val):
                    participants.append(participant)
                    pre_vals.append(pre_val)
                    post_vals.append(post_val)

        pre_vals = np.array(pre_vals)
        post_vals = np.array(post_vals)

        # Plot individual trajectories
        for i, (pre, post, pid) in enumerate(zip(pre_vals, post_vals, participants)):
            # Use consistent participant color
            color = PARTICIPANT_COLORS.get(pid, '#999999')

            ax.plot([0, 1], [pre, post], 'o-', color=color, alpha=0.7,
                   linewidth=1.5, markersize=4)

        # Plot mean trajectory with error bars
        pre_mean = np.mean(pre_vals)
        post_mean = np.mean(post_vals)
        pre_sem = np.std(pre_vals) / np.sqrt(len(pre_vals))
        post_sem = np.std(post_vals) / np.sqrt(len(post_vals))

        ax.errorbar([0, 1], [pre_mean, post_mean],
                   yerr=[pre_sem, post_sem],
                   fmt='s-', color='black', linewidth=2, markersize=5,
                   capsize=3, capthick=1, label='Mean ± SEM', zorder=10)

        # Add MCID reference line if available
        if mcid is not None:
            if direction == 'higher':
                ax.axhline(y=pre_mean + mcid, color='gray', linestyle='--',
                          linewidth=1.5, alpha=0.6, label=f'MCID (+{mcid})')
            else:
                ax.axhline(y=pre_mean - mcid, color='gray', linestyle='--',
                          linewidth=1.5, alpha=0.6, label=f'MCID (-{mcid})')

        # Formatting
        ax.set_xticks([0, 1])
        ax.set_xticklabels(['Pre', 'Post'], fontsize=7)
        ax.set_ylabel('Score', fontsize=7)
        ax.set_title(display_name, fontsize=8, fontweight='bold', pad=4)
        ax.grid(True, alpha=0.2, axis='y', linewidth=0.5)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.tick_params(labelsize=6)

        # Add n and significance at title level
        from scipy import stats
        if len(pre_vals) >= 3:
            stat_result = stats.wilcoxon(post_vals, pre_vals,
                                        alternative='greater' if direction == 'higher' else 'less',
                                        method='approx')
            p_val = stat_result.pvalue
            sig_str = '***' if p_val < 0.001 else '**' if p_val < 0.01 else '*' if p_val < 0.05 else 'ns'
            # Position at same height as title, to the right
            ax.text(1.0, 1.05, f'{sig_str}',
                   transform=ax.transAxes, ha='right', va='bottom',
                   fontsize=10, fontweight='bold')

    # Overall title
    fig.suptitle('Pre-Post Clinical Outcome Trajectories (n=7)',
                fontsize=10, fontweight='bold', y=0.995)

    # Add participant color legend
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=color, label=pid, alpha=0.7)
                      for pid, color in PARTICIPANT_COLORS.items()]
    # Add mean indicator
    legend_elements.append(plt.Line2D([0], [0], color='black', linewidth=2,
                                     marker='s', markersize=5, label='Mean ± SEM'))

    fig.legend(handles=legend_elements, loc='lower center', ncol=8,
              bbox_to_anchor=(0.5, -0.01), frameon=False, fontsize=7,
              columnspacing=1.0, handletextpad=0.5)

    # Tight layout
    plt.tight_layout(rect=[0, 0.02, 1, 0.99])

    # Save
    OUTPUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUTPUT_PNG, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')

    print(f"✅ Generated individual trajectories figure: {OUTPUT_PNG}")
    print(f"\nMeasures plotted: {len(MEASURES)}")
    print(f"Participants included: {len(participants)}")


if __name__ == '__main__':
    generate_trajectories_figure()
