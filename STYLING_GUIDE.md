# Styling Guide for Behavioral Analysis Figures

This document defines the consistent styling, colors, and formatting used across all figures in the thesis.

## Participant Color Mapping

Each participant has a unique, consistent color used across all visualizations:

| Participant | Color Name | Hex Code | RGB |
|------------|------------|----------|-----|
| FAR1 | Red | `#E41A1C` | (230, 75, 53) |
| FAR2 | Cyan | `#377EB8` | (77, 187, 213) |
| FAR3 | Teal | `#4DAF4A` | (0, 160, 135) |
| FAR4 | Navy Blue | `#984EA3` | (60, 84, 136) |
| FAR6 | Coral | `#FF7F00` | (243, 155, 127) |
| FAR7 | Purple-Gray | `#FFFF33` | (132, 145, 180) |
| FAR8 | Mint Green | `#A65628` | (145, 209, 194) |

**Palette Source:** Nature Publishing Group (NPG) color scheme from `ggsci` package

### Python Implementation

```python
PARTICIPANT_COLORS = {
    'FAR1': '#E41A1C',  # Red
    'FAR2': '#377EB8',  # Cyan
    'FAR3': '#4DAF4A',  # Teal
    'FAR4': '#984EA3',  # Navy blue
    'FAR6': '#FF7F00',  # Coral
    'FAR7': '#FFFF33',  # Purple-gray
    'FAR8': '#A65628',  # Mint green
}
```

## Typography

### Nature Journal Style (Default)

- **Font Family:** Arial / Helvetica (sans-serif)
- **Base Font Size:** 7-8pt
- **Title Size:** 10pt, bold
- **Axis Labels:** 7pt
- **Tick Labels:** 6pt

```python
from matplotlib import rcParams

rcParams['font.family'] = 'sans-serif'
rcParams['font.sans-serif'] = ['Arial', 'Helvetica', 'DejaVu Sans']
rcParams['font.size'] = 7
```

### LaTeX/Academic Style (Tables)

- **Font Family:** Computer Modern Roman / Times New Roman (serif)
- **Base Font Size:** 8-9pt
- **Table Headers:** 8-9pt, bold
- **Footnotes:** 7pt, italic

```python
rcParams['font.family'] = 'serif'
rcParams['font.serif'] = ['Computer Modern Roman', 'Times New Roman', 'DejaVu Serif']
rcParams['font.size'] = 9
rcParams['text.usetex'] = False
```

## Line Styles

### Individual Participant Trajectories
- **Line Width:** 1.5pt
- **Marker Size:** 4pt (circles)
- **Alpha/Transparency:** 0.7

### Mean/Group Trajectories
- **Line Width:** 2pt
- **Marker:** Square, 5pt
- **Color:** Black
- **Error Bars:** SEM with 3pt caps

### Reference Lines (MCID, thresholds)
- **Line Style:** Dashed (`--`)
- **Line Width:** 1.5pt
- **Color:** Gray (#808080)
- **Alpha:** 0.6

## Axes and Spines

### Nature Style
```python
rcParams['axes.linewidth'] = 0.5
rcParams['xtick.major.width'] = 0.5
rcParams['ytick.major.width'] = 0.5

# Remove top and right spines
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
```

### Grid Lines
- **Alpha:** 0.2-0.3
- **Line Width:** 0.5pt
- **Axis:** Y-axis only (typically)

## Statistical Annotations

### Significance Stars
- `***` : p < 0.001
- `**` : p < 0.01
- `*` : p < 0.05
- `ns` : not significant (p ≥ 0.05)

**Placement:** Top right corner of subplot
**Font Size:** 10pt, bold

## Figure Export Settings

### Standard Export
```python
plt.savefig(OUTPUT_PNG, dpi=300, bbox_inches='tight',
           facecolor='white', edgecolor='none')
```

- **DPI:** 300 (print quality)
- **Format:** PNG (preferred for Word/PowerPoint)
- **Background:** White
- **Bounding Box:** Tight (removes excess whitespace)

## Clinical Measure Abbreviations

### Primary Measures
- **SCAT6:** Sport Concussion Assessment Tool 6
- **DHI:** Dizziness Handicap Inventory
- **PSQI:** Pittsburgh Sleep Quality Index
- **PSS:** Perceived Stress Scale
- **STAI:** State-Trait Anxiety Inventory
- **RPQ-3/13:** Rivermead Post-Concussion Questionnaire (3 or 13 item)
- **BRIEF-A:** Behavior Rating Inventory of Executive Function–Adult

### SF-36 Subscales
- **PF:** Physical Functioning
- **RP:** Role Limitations (Physical)
- **RE:** Role Limitations (Emotional)
- **VT:** Vitality (Energy/Fatigue)
- **MH:** Mental Health (Emotional Well-being)
- **SF:** Social Functioning
- **BP:** Bodily Pain
- **GH:** General Health

## Direction Conventions

### "Higher is Better" Measures
SCAT6, SF-36 subscales (all)

### "Lower is Better" Measures
DHI, PSQI, PSS, STAI, RPQ-3, RPQ-13, BRIEF-A

## MCID Reference Values

Minimal Clinically Important Differences from literature:

| Measure | MCID | Population Source |
|---------|------|-------------------|
| SCAT6 | 5.0 | PPCS validated |
| DHI | 18.0 | PPCS population |
| PSQI | 3.0 | General population |
| PSS | 2.5 | General population |
| STAI | 10.0 | Cross-population |
| SF-36 PF | 7.0 | General population |
| SF-36 RP | 5.0 | General estimate |
| SF-36 RE | 5.0 | General estimate |
| SF-36 VT | 6.5 | Literature mean (3-12) |
| SF-36 MH | 4.0 | Literature mean (3-5) |
| SF-36 SF | 5.0 | General estimate |
| SF-36 BP | 10.0 | Literature mean (3-29) |
| SF-36 GH | 5.0 | General estimate |

## Usage in Scripts

To maintain consistency, import the color palette at the top of each visualization script:

```python
# Participant color mapping
PARTICIPANT_COLORS = {
    'FAR1': '#E41A1C',
    'FAR2': '#377EB8',
    'FAR3': '#4DAF4A',
    'FAR4': '#984EA3',
    'FAR6': '#FF7F00',
    'FAR7': '#FFFF33',
    'FAR8': '#A65628',
}

# Use in plots
for participant in participants:
    color = PARTICIPANT_COLORS.get(participant, '#999999')
    ax.plot(x, y, color=color, ...)
```

## Notes

- All colors are colorblind-friendly and print well in grayscale
- Consistent use across all thesis figures ensures professional presentation
- Nature NPG palette chosen for publication-ready quality
- Update this guide if new participants or measures are added

---

**Last Updated:** 2025-01-17
**Version:** 1.0
