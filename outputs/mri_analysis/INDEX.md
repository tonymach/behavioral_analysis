# MRI ANALYSIS OUTPUT INDEX

**Generated:** October 29, 2025
**Study:** FAR134 - AR-Based Neurorehabilitation for PPCS
**Participants:** FAR1, FAR3, FAR4
**Location:** `/behavioral_analysis/outputs/mri_analysis/`

---

## 📋 START HERE

### **COMPLETE_MRI_RESULTS_SUMMARY.md** ⭐
**The comprehensive summary document with all findings, tables, and interpretations.**
- All key findings
- Statistical results
- Manuscript text sections
- Interpretation guide

### **quick_reference_table.csv**
**One-page summary comparing all three participants across key metrics.**

---

## 📊 DATA TABLES (CSV)

### Timeline & Quality
- **table1_scan_timeline.csv** - Scan dates, timeline intervals, re-injury events

### Comprehensive Data
- **table2_all_pre_post_measures.csv** - ALL pre-post measurements (99 rows: 33 per participant)
  - DTI FA values
  - Cortical thickness values
  - Pre, post, change %, absolute change

### Top Changes
- **table3_top10_changes.csv** - Largest changes per participant (30 rows: 10 per participant)
  - Ranked by absolute magnitude
  - Region, measure type, pre/post values

### Concordance Results
- **table4_concordance_summary.csv** - Statistical concordance summary
  - Concordance rates
  - p-values (binomial test)
  - Cohen's h effect sizes
  - Significance markers

---

## 📈 ANALYSIS RESULTS (CSV)

### Directional Patterns
- **directional_patterns.csv** - Increases vs decreases per participant
  - DTI: # increases, # decreases
  - Cortical: # increases, # decreases
  - Overall: total patterns, % increase bias

### MDC Analysis
- **mdc_exceeding.csv** - Regions exceeding minimum detectable change
  - Thresholds: FA ±3%, Thickness ±0.15mm
  - % exceeding per modality

### Magnitude Comparison
- **magnitude_comparison.csv** - Mean absolute change magnitudes
  - FA mean absolute change
  - Thickness mean absolute change
  - Combined average

### Anatomical Specificity
- **anatomical_specificity_test.csv** - Anatomical vs random pair comparison
  - Anatomical pairs concordance %
  - Random pairs concordance %
  - Difference (percentage points)

---

## 🔗 CONCORDANCE PAIR DATA (CSV)

Detailed tract-cortex pair analyses:

- **concordance_pairs_FAR1.csv** - All 32 FAR1 pairs
- **concordance_pairs_FAR3.csv** - All 32 FAR3 pairs
- **concordance_pairs_FAR4.csv** - All 32 FAR4 pairs

Each file contains:
- Tract name
- Cortex name
- FA change %
- Thickness change %
- Concordant (TRUE/FALSE)
- Status symbol (✓/✗)

---

## 🎨 FIGURES (PNG & PDF)

### Figure 2: Directional Patterns
- **figure2_directional_patterns.png** (421 KB)
- **figure2_directional_patterns.pdf** (38 KB)

4-panel visualization:
1. DTI tract patterns (increases vs decreases)
2. Cortical region patterns
3. Combined patterns
4. Overall directional bias (horizontal bars)

**Key Finding:** FAR1 shows 75.8% increase bias, FAR3/FAR4 near-random (54.5%, 51.5%)

---

### Figure 3: Brain Concordance Visualization
- **figure3_brain_concordance_visualization.png** (881 KB) ⭐⭐⭐
- **figure3_brain_concordance_visualization.pdf** (34 KB)

3D brain plots showing tract-cortex connections:
- Green lines = concordant pairs (same direction)
- Red lines = discordant pairs (opposite directions)
- Side-by-side comparison: FAR1 (71.9%) vs FAR3 (34.4%) vs FAR4 (31.2%)

**Key Finding:** Visual demonstration of coordinated (FAR1) vs fragmented (FAR3/4) structural changes

---

### Figure 3 Alternative: Network Diagram
- **figure3_network_diagram.png** (1.1 MB)

2D circular network layout (easier to interpret):
- Tracts on left semicircle (red triangles)
- Cortex on right semicircle (blue circles)
- Connection lines colored by concordance

---

### Concordance Summary Figures
- **figure_concordance_summary.png** (278 KB)
- **figure_concordance_summary.pdf** (30 KB)

2-panel statistical summary:
1. Concordance rates with significance markers
2. Cohen's h effect sizes

**Key Finding:** Only FAR1 shows significant above-chance concordance (p=0.020)

---

### Concordance Pie Charts
- **figure_concordance_pie_charts.png** (260 KB)

Simple pie chart comparison showing concordant vs discordant proportions per participant.

---

## 📝 MANUSCRIPT TEXT (TXT)

### **manuscript_text_sections.txt**
Ready-to-use manuscript text for:
- Section 3.X.1: Data Quality & Timeline
- Section 3.X.2: Descriptive Structural Changes
- Section 3.X.3: Anatomical Concordance

### **concordance_manuscript_text.txt**
Detailed concordance results text with:
- Statistical results
- Anatomical specificity findings
- Interpretation

---

## 🔧 ANALYSIS SCRIPTS

All scripts located in `/behavioral_analysis/scripts/`:

### 1. **comprehensive_mri_analysis.py**
Main analysis script generating:
- Tables 1-3
- Directional patterns
- MDC analysis
- Magnitude comparison
- Manuscript text sections

### 2. **create_directional_pattern_viz.py**
Generates Figure 2 (directional patterns visualization)

### 3. **anatomical_concordance_analysis.py**
Concordance analysis generating:
- Table 4
- Concordance pair files
- Anatomical specificity test
- Statistical tests (binomial, Cohen's h)
- Concordance summary figure

### 4. **create_brain_concordance_viz.py**
Brain visualizations generating:
- Figure 3 (3D brain plots)
- Network diagram
- Pie charts

### 5. **generate_quick_reference.py**
Quick reference card generator

---

## 📖 HOW TO USE THESE OUTPUTS

### For Manuscript Writing:
1. **Start with:** `COMPLETE_MRI_RESULTS_SUMMARY.md`
2. **Copy text from:** `manuscript_text_sections.txt`
3. **Insert figures:** `figure2_*.png`, `figure3_*.png`
4. **Reference tables:** Use CSV files to create formatted tables

### For Presentations:
1. **Use:** `quick_reference_table.csv` for overview slide
2. **Show:** `figure2_directional_patterns.png` for patterns
3. **Highlight:** `figure3_brain_concordance_visualization.png` as main finding
4. **Support with:** `figure_concordance_summary.png` for statistics

### For Further Analysis:
1. **Raw data:** `table2_all_pre_post_measures.csv`
2. **Pair data:** `concordance_pairs_*.csv` files
3. **Modify scripts:** All analysis scripts are documented and modular

---

## 🔑 KEY FILES BY PRIORITY

### Essential (Must Include in Manuscript):
1. `COMPLETE_MRI_RESULTS_SUMMARY.md` - Overview
2. `table1_scan_timeline.csv` - Timeline
3. `table4_concordance_summary.csv` - Main statistical results
4. `figure2_directional_patterns.png` - Directional patterns
5. `figure3_brain_concordance_visualization.png` - Main finding visualization
6. `manuscript_text_sections.txt` - Ready text

### Supporting:
7. `table3_top10_changes.csv` - Descriptive details
8. `anatomical_specificity_test.csv` - Validates anatomical claim
9. `figure_concordance_summary.png` - Statistical visualization
10. `quick_reference_table.csv` - Summary comparison

### Supplementary:
11. `table2_all_pre_post_measures.csv` - Complete dataset
12. `concordance_pairs_*.csv` - Detailed pair data
13. `directional_patterns.csv` - Pattern analysis
14. `mdc_exceeding.csv` - Threshold analysis
15. `magnitude_comparison.csv` - Magnitude control

---

## 📊 QUICK STATS SUMMARY

| Metric | FAR1 | FAR3 | FAR4 |
|--------|------|------|------|
| Increase Bias | **75.8%** | 54.5% | 51.5% |
| Concordance | **71.9%** ⭐ | 34.4% | 31.2% |
| p-value | **0.020** | 0.110 | 0.050 |
| Cohen's h | **+0.45** | -0.32 | -0.38 |
| Anatomical Specificity | **+6.1 pp** | -6.4 pp | +6.2 pp |
| Clinical Outcome | **Improved** | Partial | No change |

**⭐ = Significant at p < 0.05**

---

## 📧 CONTACT

For questions about these analyses:
- Analysis scripts: `/behavioral_analysis/scripts/`
- Data source: `/FAR_Organized/MRI_Results_Comprehensive.xlsx`
- Output location: `/behavioral_analysis/outputs/mri_analysis/`

---

## ✅ COMPLETION CHECKLIST

All TODO items completed:

- ✅ Directional pattern analysis
- ✅ MDC threshold calculations
- ✅ Top 10 changes per participant
- ✅ Comprehensive pre-post tables
- ✅ Anatomical concordance analysis (32 pairs)
- ✅ Anatomical vs random specificity test
- ✅ Statistical testing (binomial, Cohen's h)
- ✅ Magnitude comparison
- ✅ Figure 2: Directional patterns
- ✅ Figure 3: Brain concordance visualization
- ✅ Tables 1-4
- ✅ Manuscript text sections
- ✅ Quick reference card

---

**Last Updated:** October 29, 2025
**Total Files Generated:** 23 files (13 CSV, 8 images, 2 text)
**Total Size:** ~3.0 MB
