"""
Create Figure 2: Directional Pattern Visualization
Shows increases vs decreases for DTI and cortical measures per participant
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# File paths
BASE_DIR = "/Users/anthonymachula/Documents/Flight"
OUTPUT_DIR = f"{BASE_DIR}/behavioral_analysis/outputs/mri_analysis"

# Load directional patterns data
df = pd.read_csv(f"{OUTPUT_DIR}/directional_patterns.csv")

# Create figure with subplots
fig = plt.figure(figsize=(14, 10))

# Colors
color_increase = '#2ecc71'  # Green
color_decrease = '#e74c3c'  # Red

# ============= PLOT 1: DTI Patterns =============
ax1 = plt.subplot(2, 2, 1)
participants = df['Participant']
x = np.arange(len(participants))
width = 0.35

dti_inc = df['DTI_Increase']
dti_dec = df['DTI_Decrease']

bars1 = ax1.bar(x, dti_inc, width, label='Increases', color=color_increase, alpha=0.8, edgecolor='black')
bars2 = ax1.bar(x, dti_dec, width, bottom=dti_inc, label='Decreases', color=color_decrease, alpha=0.8, edgecolor='black')

# Add value labels
for i, (inc, dec, tot) in enumerate(zip(dti_inc, dti_dec, df['DTI_Total'])):
    ax1.text(i, inc/2, f'{inc}↑', ha='center', va='center', fontweight='bold', fontsize=11)
    ax1.text(i, inc + dec/2, f'{dec}↓', ha='center', va='center', fontweight='bold', fontsize=11)
    ax1.text(i, tot + 0.5, f'n={tot}', ha='center', va='bottom', fontsize=9)

ax1.set_ylabel('Number of White Matter Tracts', fontsize=12, fontweight='bold')
ax1.set_title('DTI White Matter Tracts (FA Changes)', fontsize=14, fontweight='bold')
ax1.set_xticks(x)
ax1.set_xticklabels(participants, fontsize=11, fontweight='bold')
ax1.legend(loc='upper left', fontsize=10)
ax1.set_ylim(0, 12)
ax1.grid(axis='y', alpha=0.3, linestyle='--')
ax1.spines['top'].set_visible(False)
ax1.spines['right'].set_visible(False)

# ============= PLOT 2: Cortical Patterns =============
ax2 = plt.subplot(2, 2, 2)

cort_inc = df['Cortical_Increase']
cort_dec = df['Cortical_Decrease']

bars3 = ax2.bar(x, cort_inc, width, label='Increases', color=color_increase, alpha=0.8, edgecolor='black')
bars4 = ax2.bar(x, cort_dec, width, bottom=cort_inc, label='Decreases', color=color_decrease, alpha=0.8, edgecolor='black')

# Add value labels
for i, (inc, dec, tot) in enumerate(zip(cort_inc, cort_dec, df['Cortical_Total'])):
    ax2.text(i, inc/2, f'{inc}↑', ha='center', va='center', fontweight='bold', fontsize=11)
    ax2.text(i, inc + dec/2, f'{dec}↓', ha='center', va='center', fontweight='bold', fontsize=11)
    ax2.text(i, tot + 1, f'n={tot}', ha='center', va='bottom', fontsize=9)

ax2.set_ylabel('Number of Cortical Regions', fontsize=12, fontweight='bold')
ax2.set_title('Cortical Thickness Changes', fontsize=14, fontweight='bold')
ax2.set_xticks(x)
ax2.set_xticklabels(participants, fontsize=11, fontweight='bold')
ax2.legend(loc='upper left', fontsize=10)
ax2.set_ylim(0, 28)
ax2.grid(axis='y', alpha=0.3, linestyle='--')
ax2.spines['top'].set_visible(False)
ax2.spines['right'].set_visible(False)

# ============= PLOT 3: Combined Total =============
ax3 = plt.subplot(2, 2, 3)

total_inc = df['Total_Increase']
total_dec = df['Total_Decrease']

bars5 = ax3.bar(x, total_inc, width, label='Increases', color=color_increase, alpha=0.8, edgecolor='black')
bars6 = ax3.bar(x, total_dec, width, bottom=total_inc, label='Decreases', color=color_decrease, alpha=0.8, edgecolor='black')

# Add value labels
for i, (inc, dec, tot) in enumerate(zip(total_inc, total_dec, df['Total_Regions'])):
    ax3.text(i, inc/2, f'{inc}↑', ha='center', va='center', fontweight='bold', fontsize=11)
    ax3.text(i, inc + dec/2, f'{dec}↓', ha='center', va='center', fontweight='bold', fontsize=11)
    ax3.text(i, tot + 1.5, f'n={tot}', ha='center', va='bottom', fontsize=9)

ax3.set_ylabel('Number of Brain Regions', fontsize=12, fontweight='bold')
ax3.set_title('Combined: All Brain Regions', fontsize=14, fontweight='bold')
ax3.set_xticks(x)
ax3.set_xticklabels(participants, fontsize=11, fontweight='bold')
ax3.legend(loc='upper left', fontsize=10)
ax3.set_ylim(0, 38)
ax3.grid(axis='y', alpha=0.3, linestyle='--')
ax3.spines['top'].set_visible(False)
ax3.spines['right'].set_visible(False)

# ============= PLOT 4: Percentage Increase =============
ax4 = plt.subplot(2, 2, 4)

pct_inc = df['Pct_Increase']
pct_dec = 100 - pct_inc

# Horizontal stacked bar
colors_pct = [color_increase, color_increase, color_decrease]  # FAR1 green, FAR3 green, FAR4 red-ish

for i, (p, pct_i, pct_d, participant) in enumerate(zip(participants, pct_inc, pct_dec, df['Participant'])):
    # Determine color based on responder status
    if participant == 'FAR1':
        bar_color = '#27ae60'  # Dark green (responder)
    elif participant == 'FAR3':
        bar_color = '#f39c12'  # Orange (partial)
    else:
        bar_color = '#c0392b'  # Dark red (non-responder)

    ax4.barh(i, pct_i, height=0.6, color=bar_color, alpha=0.8, edgecolor='black', linewidth=2)

    # Add percentage labels
    ax4.text(pct_i/2, i, f'{pct_i:.1f}% ↑', ha='center', va='center', fontweight='bold', fontsize=12, color='white')
    ax4.text(pct_i + pct_d/2, i, f'{pct_d:.1f}% ↓', ha='center', va='center', fontweight='bold', fontsize=12)

# Add reference line at 50%
ax4.axvline(50, color='black', linestyle='--', linewidth=2, alpha=0.5, label='50% (No bias)')

# Add clinical outcome labels
for i, p in enumerate(participants):
    outcome = {'FAR1': 'Responder', 'FAR3': 'Partial', 'FAR4': 'Non-Resp.'}[p]
    ax4.text(102, i, outcome, ha='left', va='center', fontsize=9, style='italic', fontweight='bold')

ax4.set_yticks(x)
ax4.set_yticklabels(participants, fontsize=11, fontweight='bold')
ax4.set_xlabel('Percentage of All Regions', fontsize=12, fontweight='bold')
ax4.set_title('Overall Directional Bias', fontsize=14, fontweight='bold')
ax4.set_xlim(0, 110)
ax4.legend(loc='lower right', fontsize=9)
ax4.grid(axis='x', alpha=0.3, linestyle='--')
ax4.spines['top'].set_visible(False)
ax4.spines['right'].set_visible(False)

# Overall title
fig.suptitle('Figure 2: Directional Patterns of Structural Brain Changes (Pre → Post)',
             fontsize=16, fontweight='bold', y=0.995)

plt.tight_layout()

# Save
output_file = f"{OUTPUT_DIR}/figure2_directional_patterns.png"
plt.savefig(output_file, dpi=300, bbox_inches='tight', facecolor='white')
print(f"Saved: {output_file}")

# Also save as PDF
output_pdf = f"{OUTPUT_DIR}/figure2_directional_patterns.pdf"
plt.savefig(output_pdf, bbox_inches='tight', facecolor='white')
print(f"Saved: {output_pdf}")

plt.close()

print("\n" + "="*60)
print("SUMMARY: Directional Patterns")
print("="*60)
for _, row in df.iterrows():
    print(f"\n{row['Participant']}:")
    print(f"  DTI:      {row['DTI_Increase']}↑ / {row['DTI_Decrease']}↓ (total: {row['DTI_Total']})")
    print(f"  Cortical: {row['Cortical_Increase']}↑ / {row['Cortical_Decrease']}↓ (total: {row['Cortical_Total']})")
    print(f"  Overall:  {row['Total_Increase']}↑ / {row['Total_Decrease']}↓ ({row['Pct_Increase']:.1f}% increase bias)")
