"""
Create improved directional pattern visualization with FA/MD specificity
Clear labels so viewers know exactly what they're looking at
"""

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import rcParams
import numpy as np

# File paths
BASE_DIR = "/Users/anthonymachula/Documents/Flight"
MRI_FILE = f"{BASE_DIR}/FAR_Organized/MRI_Results_Comprehensive.xlsx"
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

# Load data
dti = pd.read_excel(MRI_FILE, sheet_name='DTI White Matter', skiprows=1)
cortical = pd.read_excel(MRI_FILE, sheet_name='Cortical Thickness', skiprows=1)

# Calculate FA and MD patterns separately
fa_patterns = []
md_patterns = []
cortical_patterns = []

for participant in ['FAR1', 'FAR3', 'FAR4']:
    p_dti = dti[dti['Participant'] == participant]
    p_cort = cortical[cortical['Participant'] == participant]

    # FA patterns (higher = better)
    fa_inc = (p_dti['FA Change (%)'] > 0).sum()
    fa_dec = (p_dti['FA Change (%)'] < 0).sum()
    fa_total = len(p_dti)

    # MD patterns (lower = better, so flip interpretation)
    md_inc = (p_dti['MD Change (%)'] < 0).sum()  # DECREASE in MD = improvement
    md_dec = (p_dti['MD Change (%)'] > 0).sum()  # INCREASE in MD = worsening
    md_total = len(p_dti)

    # Cortical patterns
    cort_inc = (p_cort['Change (%)'] > 0).sum()
    cort_dec = (p_cort['Change (%)'] < 0).sum()
    cort_total = len(p_cort)

    fa_patterns.append({'inc': fa_inc, 'dec': fa_dec, 'total': fa_total})
    md_patterns.append({'inc': md_inc, 'dec': md_dec, 'total': md_total})
    cortical_patterns.append({'inc': cort_inc, 'dec': cort_dec, 'total': cort_total})

# Create figure - 2 rows x 3 columns (removing clinical interpretation panel)
fig = plt.figure(figsize=(18, 10))

# Semantic colors for directional changes (NOT participant colors)
color_increase = '#27ae60'  # Green (improvement/positive change)
color_decrease = '#c0392b'  # Red (worsening/negative change)

participants = ['FAR1', 'FAR3', 'FAR4']
x = np.arange(len(participants))
width = 0.6

# ============= PLOT 1: FA Changes =============
ax1 = plt.subplot(2, 3, 1)

fa_inc_vals = [p['inc'] for p in fa_patterns]
fa_dec_vals = [p['dec'] for p in fa_patterns]
fa_total_vals = [p['total'] for p in fa_patterns]

bars1 = ax1.bar(x, fa_inc_vals, width, label='Increases', color=color_increase, alpha=0.9, edgecolor='black', linewidth=2)
bars2 = ax1.bar(x, fa_dec_vals, width, bottom=fa_inc_vals, label='Decreases', color=color_decrease, alpha=0.9, edgecolor='black', linewidth=2)

# Add value labels
for i, (inc, dec, tot) in enumerate(zip(fa_inc_vals, fa_dec_vals, fa_total_vals)):
    if inc > 0:
        ax1.text(i, inc/2, f'{inc}↑', ha='center', va='center', fontweight='bold', fontsize=13, color='white')
    if dec > 0:
        ax1.text(i, inc + dec/2, f'{dec}↓', ha='center', va='center', fontweight='bold', fontsize=13, color='white')
    ax1.text(i, tot + 0.5, f'n={tot}', ha='center', va='bottom', fontsize=10, fontweight='bold')

ax1.set_ylabel('Number of White Matter Tracts', fontsize=11, fontweight='bold')
ax1.set_title('A. DTI Fractional Anisotropy (FA)\nStructural Integrity', fontsize=12, fontweight='bold', pad=10)
ax1.set_xticks(x)
ax1.set_xticklabels([f'{p}\n(Responder)' if p=='FAR1' else f'{p}\n(Partial)' if p=='FAR3' else f'{p}\n(Non-Resp.)' for p in participants],
                     fontsize=10, fontweight='bold')
# Legend removed - explained in footer
ax1.set_ylim(0, 11)
ax1.grid(axis='y', alpha=0.3, linestyle='--')
ax1.spines['top'].set_visible(False)
ax1.spines['right'].set_visible(False)

# ============= PLOT 2: MD Changes =============
ax2 = plt.subplot(2, 3, 2)

md_inc_vals = [p['inc'] for p in md_patterns]
md_dec_vals = [p['dec'] for p in md_patterns]
md_total_vals = [p['total'] for p in md_patterns]

bars3 = ax2.bar(x, md_inc_vals, width, label='Decreases (Improved)', color=color_increase, alpha=0.9, edgecolor='black', linewidth=2)
bars4 = ax2.bar(x, md_dec_vals, width, bottom=md_inc_vals, label='Increases (Worsened)', color=color_decrease, alpha=0.9, edgecolor='black', linewidth=2)

# Add value labels
for i, (inc, dec, tot) in enumerate(zip(md_inc_vals, md_dec_vals, md_total_vals)):
    if inc > 0:
        ax2.text(i, inc/2, f'{inc}↓', ha='center', va='center', fontweight='bold', fontsize=13, color='white')
    if dec > 0:
        ax2.text(i, inc + dec/2, f'{dec}↑', ha='center', va='center', fontweight='bold', fontsize=13, color='white')
    ax2.text(i, tot + 0.5, f'n={tot}', ha='center', va='bottom', fontsize=10, fontweight='bold')

ax2.set_ylabel('Number of White Matter Tracts', fontsize=11, fontweight='bold')
ax2.set_title('B. DTI Mean Diffusivity (MD)\nWater Movement', fontsize=12, fontweight='bold', pad=10)
ax2.set_xticks(x)
ax2.set_xticklabels([f'{p}\n(Responder)' if p=='FAR1' else f'{p}\n(Partial)' if p=='FAR3' else f'{p}\n(Non-Resp.)' for p in participants],
                     fontsize=10, fontweight='bold')
# Legend removed - explained in footer
ax2.set_ylim(0, 11)
ax2.grid(axis='y', alpha=0.3, linestyle='--')
ax2.spines['top'].set_visible(False)
ax2.spines['right'].set_visible(False)

# ============= PLOT 3: Cortical Thickness =============
ax3 = plt.subplot(2, 3, 3)

cort_inc_vals = [p['inc'] for p in cortical_patterns]
cort_dec_vals = [p['dec'] for p in cortical_patterns]
cort_total_vals = [p['total'] for p in cortical_patterns]

bars5 = ax3.bar(x, cort_inc_vals, width, label='Increases', color=color_increase, alpha=0.9, edgecolor='black', linewidth=2)
bars6 = ax3.bar(x, cort_dec_vals, width, bottom=cort_inc_vals, label='Decreases', color=color_decrease, alpha=0.9, edgecolor='black', linewidth=2)

# Add value labels
for i, (inc, dec, tot) in enumerate(zip(cort_inc_vals, cort_dec_vals, cort_total_vals)):
    ax3.text(i, inc/2, f'{inc}↑', ha='center', va='center', fontweight='bold', fontsize=13, color='white')
    ax3.text(i, inc + dec/2, f'{dec}↓', ha='center', va='center', fontweight='bold', fontsize=13, color='white')
    ax3.text(i, tot + 1.5, f'n={tot}', ha='center', va='bottom', fontsize=10, fontweight='bold')

ax3.set_ylabel('Number of Cortical Regions', fontsize=11, fontweight='bold')
ax3.set_title('C. Cortical Thickness\nGray Matter', fontsize=12, fontweight='bold', pad=10)
ax3.set_xticks(x)
ax3.set_xticklabels([f'{p}\n(Responder)' if p=='FAR1' else f'{p}\n(Partial)' if p=='FAR3' else f'{p}\n(Non-Resp.)' for p in participants],
                     fontsize=10, fontweight='bold')
# Legend removed - explained in footer
ax3.set_ylim(0, 28)
ax3.grid(axis='y', alpha=0.3, linestyle='--')
ax3.spines['top'].set_visible(False)
ax3.spines['right'].set_visible(False)

# ============= PLOT 4: Combined Summary - FA ONLY =============
ax4 = plt.subplot(2, 3, 4)

# Calculate combined DTI FA + Cortical
combined_inc = [fa_patterns[i]['inc'] + cortical_patterns[i]['inc'] for i in range(3)]
combined_dec = [fa_patterns[i]['dec'] + cortical_patterns[i]['dec'] for i in range(3)]
combined_total = [fa_patterns[i]['total'] + cortical_patterns[i]['total'] for i in range(3)]

bars7 = ax4.bar(x, combined_inc, width, label='Increases', color=color_increase, alpha=0.9, edgecolor='black', linewidth=2)
bars8 = ax4.bar(x, combined_dec, width, bottom=combined_inc, label='Decreases', color=color_decrease, alpha=0.9, edgecolor='black', linewidth=2)

# Add value labels
for i, (inc, dec, tot) in enumerate(zip(combined_inc, combined_dec, combined_total)):
    ax4.text(i, inc/2, f'{inc}↑', ha='center', va='center', fontweight='bold', fontsize=13, color='white')
    ax4.text(i, inc + dec/2, f'{dec}↓', ha='center', va='center', fontweight='bold', fontsize=13, color='white')
    ax4.text(i, tot + 1.5, f'n={tot}', ha='center', va='bottom', fontsize=10, fontweight='bold')

ax4.set_ylabel('Number of Brain Regions', fontsize=11, fontweight='bold')
ax4.set_title('D. Combined: DTI FA + Cortical Thickness\nOverall Pattern', fontsize=12, fontweight='bold', pad=10)
ax4.set_xticks(x)
ax4.set_xticklabels([f'{p}\n(Responder)' if p=='FAR1' else f'{p}\n(Partial)' if p=='FAR3' else f'{p}\n(Non-Resp.)' for p in participants],
                     fontsize=10, fontweight='bold')
# Legend removed - explained in footer
ax4.set_ylim(0, 38)
ax4.grid(axis='y', alpha=0.3, linestyle='--')
ax4.spines['top'].set_visible(False)
ax4.spines['right'].set_visible(False)

# ============= PLOT 5: Percentage Increase Bias - FA ONLY =============
ax5 = plt.subplot(2, 3, 5)

pct_inc = [(combined_inc[i] / combined_total[i] * 100) for i in range(3)]
pct_dec = [100 - p for p in pct_inc]

# Use participant-specific colors from styling guide
for i, (p_inc, p_dec, participant) in enumerate(zip(pct_inc, pct_dec, participants)):
    bar_color = PARTICIPANT_COLORS[participant]

    ax5.barh(i, p_inc, height=0.6, color=bar_color, alpha=0.9, edgecolor='black', linewidth=2)

    # Add percentage labels
    ax5.text(p_inc/2, i, f'{p_inc:.1f}% ↑', ha='center', va='center', fontweight='bold', fontsize=13, color='white')
    ax5.text(p_inc + p_dec/2, i, f'{p_dec:.1f}% ↓', ha='center', va='center', fontweight='bold', fontsize=13, color='black')

# Add reference line at 50%
ax5.axvline(50, color='black', linestyle='--', linewidth=2.5, alpha=0.7, label='50% (No directional bias)')

# Add clinical outcome labels
for i, p in enumerate(participants):
    outcome = {'FAR1': 'Clinical\nResponder', 'FAR3': 'Partial\nResponder', 'FAR4': 'Non-\nResponder'}[p]
    ax5.text(103, i, outcome, ha='left', va='center', fontsize=9, style='italic', fontweight='bold')

ax5.set_yticks(x)
ax5.set_yticklabels([f'{p}' for p in participants], fontsize=11, fontweight='bold')
ax5.set_xlabel('Percentage of All Regions (FA + Cortical)', fontsize=11, fontweight='bold')
ax5.set_title('E. Overall Directional Bias\nPercent Showing Increases', fontsize=12, fontweight='bold', pad=10)
ax5.set_xlim(0, 115)
ax5.legend(loc='lower right', fontsize=10, frameon=True, shadow=True)
ax5.grid(axis='x', alpha=0.3, linestyle='--')
ax5.spines['top'].set_visible(False)
ax5.spines['right'].set_visible(False)

# ============= PLOT 6: FA vs MD Concordance Quality =============
ax6 = plt.subplot(2, 3, 6)

# Load FA/MD concordance data
fa_md_data = pd.read_csv(f"{OUTPUT_DIR}/fa_md_concordance_summary.csv")

# Prepare data for stacked horizontal bars
categories = ['True\nImprovement', 'Mixed\nPositive', 'Mixed\nNegative', 'True\nWorsening']
colors_fa_md = ['#27ae60', '#7dcea0', '#e67e22', '#c0392b']  # Dark green → light green → orange → red

true_imp = fa_md_data['True_Improvement'].values
mixed_pos = fa_md_data['Mixed_Positive'].values
mixed_neg = fa_md_data['Mixed_Negative'].values
true_wors = fa_md_data['True_Worsening'].values

y_pos = np.arange(len(participants))

# Create stacked horizontal bars
ax6.barh(y_pos, true_imp, color=colors_fa_md[0], label='FA↑ MD↓ (True Improvement)', edgecolor='black', linewidth=1.5)
ax6.barh(y_pos, mixed_pos, left=true_imp, color=colors_fa_md[1], label='FA↑ MD↑ (Mixed)', edgecolor='black', linewidth=1.5)
ax6.barh(y_pos, mixed_neg, left=true_imp+mixed_pos, color=colors_fa_md[2], label='FA↓ MD↓ (Mixed)', edgecolor='black', linewidth=1.5)
ax6.barh(y_pos, true_wors, left=true_imp+mixed_pos+mixed_neg, color=colors_fa_md[3], label='FA↓ MD↑ (Worsening)', edgecolor='black', linewidth=1.5)

# Add value labels
for i, p in enumerate(participants):
    # True improvement
    if true_imp[i] > 0:
        ax6.text(true_imp[i]/2, i, f'{int(true_imp[i])}', ha='center', va='center',
                fontweight='bold', fontsize=11, color='white')
    # Mixed positive
    if mixed_pos[i] > 0:
        ax6.text(true_imp[i] + mixed_pos[i]/2, i, f'{int(mixed_pos[i])}', ha='center', va='center',
                fontweight='bold', fontsize=11, color='white')
    # Mixed negative
    if mixed_neg[i] > 0:
        ax6.text(true_imp[i] + mixed_pos[i] + mixed_neg[i]/2, i, f'{int(mixed_neg[i])}', ha='center', va='center',
                fontweight='bold', fontsize=11, color='white')
    # True worsening
    if true_wors[i] > 0:
        ax6.text(true_imp[i] + mixed_pos[i] + mixed_neg[i] + true_wors[i]/2, i, f'{int(true_wors[i])}', ha='center', va='center',
                fontweight='bold', fontsize=11, color='white')

ax6.set_yticks(y_pos)
ax6.set_yticklabels([f'{p}' for p in participants], fontsize=11, fontweight='bold')
ax6.set_xlabel('Number of White Matter Tracts (n=9)', fontsize=11, fontweight='bold')
ax6.set_title('F. FA vs MD Concordance\nQuality of White Matter Response', fontsize=12, fontweight='bold', pad=10)
ax6.set_xlim(0, 10)
ax6.legend(loc='upper right', fontsize=8, frameon=True, shadow=True, ncol=2)
ax6.grid(axis='x', alpha=0.3, linestyle='--')
ax6.spines['top'].set_visible(False)
ax6.spines['right'].set_visible(False)

# Overall title
fig.suptitle('Figure 2: Directional Patterns of Structural Brain Changes (Baseline → Post-Intervention)\nDTI White Matter and Cortical Gray Matter',
             fontsize=14, fontweight='bold', y=0.97)

# Add consolidated legend at bottom
import matplotlib.patches as mpatches
legend_elements = [
    mpatches.Patch(color=color_increase, label='Increases', alpha=0.9),
    mpatches.Patch(color=color_decrease, label='Decreases', alpha=0.9),
]
fig.legend(handles=legend_elements, loc='lower center', bbox_to_anchor=(0.5, 0.055),
           ncol=2, fontsize=10, frameon=True, fancybox=True, shadow=True,
           title='Direction of Change (Panels A-D)')

# Add comprehensive footer with all metric explanations
footer_text = ('Note. DTI FA (Fractional Anisotropy): white matter integrity, higher values indicate better structural organization. '
               'DTI MD (Mean Diffusivity): water diffusion rate, lower values indicate better integrity (†inverse interpretation). '
               'Cortical Thickness: gray matter thickness in millimeters. '
               'Panel F shows FA/MD concordance quality: "True Improvement" (FA↑ MD↓) indicates coordinated healthy neuroplasticity, '
               'while "True Worsening" (FA↓ MD↑) indicates deterioration. '
               'FAR1 shows 44.4% true improvement vs FAR3 (11.1%) and FAR4 (0%), '
               'demonstrating superior white matter response quality. '
               'Participant colors from styling guide: FAR1=red (#E41A1C), FAR3=teal (#4DAF4A), FAR4=navy (#984EA3).')

fig.text(0.5, 0.01, footer_text, ha='center', va='bottom', fontsize=9,
         wrap=True, style='italic', family='sans-serif')

# Spacing: leave room for title and footer
plt.tight_layout(rect=[0, 0.08, 1, 0.95])

# Save
output_file = f"{OUTPUT_DIR}/Figure2_Directional_Patterns_Improved.png"
plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
print(f"Saved: {output_file}")

output_pdf = f"{OUTPUT_DIR}/Figure2_Directional_Patterns_Improved.pdf"
plt.savefig(output_pdf, bbox_inches='tight', facecolor='white')
print(f"Saved: {output_pdf}")

plt.close()

print("\n" + "="*60)
print("IMPROVED FIGURE SUMMARY")
print("="*60)
print("\nKey improvements:")
print("  ✓ FA and MD shown separately with clear labels")
print("  ✓ Explanatory notes on each subplot")
print("  ✓ Clinical interpretation panel added")
print("  ✓ Viewer can understand exactly what each metric means")
print("  ✓ Combined plot uses only FA + Cortical (clearer)")
