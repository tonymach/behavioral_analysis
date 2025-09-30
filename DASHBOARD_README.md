# 🧠 AR Memory Game Analysis Dashboard

Interactive web-based dashboard for exploring behavioral data from 7 participants across multiple AR memory game sessions.

## 🚀 Quick Start

### Start the Dashboard

```bash
cd /Users/anthonymachula/Documents/Flight/behavioral_analysis
streamlit run dashboard.py
```

The dashboard will open automatically in your browser at: `http://localhost:8501`

---

## 📊 Dashboard Features

### 1. **Overview Page** 📊
- **Cross-participant comparison table**
- Initial vs Final efficiency scatter plots
- Score progression visualizations
- Learning pattern classification (Strong Learner, Learner, Stable, Decliner)
- Efficiency change bar charts

**Use for:** Quick comparison of all 7 participants at a glance

---

### 2. **Participant Deep Dive** 👤
- **Select individual participants** (FAR1-8)
- Session-by-session progression charts:
  - Score over time
  - Efficiency trends
  - Multiplier progression
  - Sequence checks per session
- **Detailed sequence analysis**:
  - View individual 6-digit sequences
  - Check timing intervals
  - Score progression
- **Session comparison tool**:
  - Select multiple sessions to compare side-by-side
- **Data export**: Download CSV for external analysis

**Use for:** Deep diving into individual participant behavior patterns

---

### 3. **Reading Time Explorer** ⏱️
- **HMD movement-based reading time detection**
- **Adjustable movement threshold slider** (0.05m - 0.50m)
- Reading time progression across sessions
- Early vs Late session comparison
- Distribution analysis with error bars
- **Threshold sensitivity testing**:
  - See how different thresholds affect detection

**How it works:** Tracks when headset moves significantly after seeing a sequence, indicating memorization is complete

**Use for:** Understanding memorization strategies and learning efficiency

---

### 4. **Statistical Comparison** 🔬
- **Side-by-side comparison** of 2-3 participants
- **Multi-metric overlay plots**:
  - Score, Efficiency, Multiplier, Sequences
- Distribution comparison (box plots)
- **Correlation analysis**:
  - X-Y scatter plots for any metric pair
- **Normalized comparison** (0-1 scale)

**Use for:** Identifying patterns, correlations, and differences between participants

---

## 📁 Data Formats Supported

The dashboard automatically detects and loads:

| Format | Participants | Files |
|--------|-------------|-------|
| **XDF** | FAR1, FAR2, FAR3 | `*.xdf` |
| **LSL JSON** | FAR4 | `lsl_game_event_*.json` |
| **JSONL** | FAR6, FAR7, FAR8 | `data_*.txt` |

---

## 🎯 Key Metrics Explained

### Scoring Efficiency
- **Formula**: `(Actual Score / Max Possible Score) × 100`
- **Max Possible**: Number of sequences × 21 points (6 tasks × max multiplier of 6)
- **Interpretation**: Higher is better, shows optimization of multiplier usage

### Average Multiplier
- **Range**: 1.0 to 6.0
- **Interpretation**: Higher values indicate willingness to take risks for more sequences before checking

### Sequence Checks
- **Type 18 Events** with `CurrentTasks` data
- Represents when participant opens menu to check current task assignments

### Learning Patterns
- **Strong Learner**: +20% efficiency gain or more
- **Learner**: +5% to +20% efficiency gain
- **Stable/Expert**: -5% to +5% change
- **Decliner**: -5% or lower

---

## 🔧 Customization Tips

### Change Default Port
```bash
streamlit run dashboard.py --server.port=8502
```

### Run on Network (Access from other devices)
```bash
streamlit run dashboard.py --server.address=0.0.0.0
```

### Disable File Watcher (if using large datasets)
```bash
streamlit run dashboard.py --server.fileWatcherType=none
```

---

## 💾 Exporting Data

### From Dashboard:
- Navigate to **Participant Deep Dive**
- Select participant
- Click **"Download {Participant} Data as CSV"** at bottom

### Programmatically:
```python
from pages.data_utils import load_participant_progression

df = load_participant_progression('FAR1')
df.to_csv('FAR1_data.csv', index=False)
```

---

## 🐛 Troubleshooting

### Dashboard won't start:
```bash
# Check if port is already in use
lsof -i :8501

# Kill existing process
kill -9 <PID>

# Restart
streamlit run dashboard.py
```

### Data not loading:
- Verify data files exist in `/Users/anthonymachula/Documents/Flight/FAR{X}/Intervention/`
- Check unified loader: `python -c "from core.unified_loader import UnifiedDataLoader; loader = UnifiedDataLoader(); print(loader.get_participants())"`

### Slow performance:
- The first load caches data (may take 10-30 seconds)
- Subsequent interactions are instant due to caching
- Clear cache: Click hamburger menu → "Clear cache"

---

## 📚 Technical Details

### Architecture:
```
dashboard.py              # Main entry point
pages/
  ├── __init__.py
  ├── data_utils.py       # Data loading utilities
  ├── overview.py         # Overview page
  ├── participant_detail.py  # Deep dive page
  ├── reading_time.py     # Reading time explorer
  └── statistical_comparison.py  # Comparison page
core/
  └── unified_loader.py   # Multi-format data loader
```

### Dependencies:
- `streamlit` - Web framework
- `plotly` - Interactive visualizations
- `pandas` - Data manipulation
- `numpy` - Numerical operations (via pyxdf)

---

## 🎨 Customizing Visuals

Colors, themes, and styling can be customized in:
- `dashboard.py` - Custom CSS at top
- Individual page files - Plotly figure configurations

---

## 📖 Related Files

- `analyze_modular.py` - Command-line session analysis
- `analyze_all_participants.py` - Batch comparison script
- `analyze_reading_time_hmd.py` - Reading time CLI tool

---

## 🤝 Contributing

To add a new page:

1. Create new file in `pages/` directory
2. Implement `show()` function
3. Add navigation option in `dashboard.py`

Example:
```python
# pages/my_new_page.py
import streamlit as st

def show():
    st.title("My New Page")
    # Your code here
```

---

**Built with:** Streamlit, Plotly, and ❤️

**Data Pipeline:** Supports XDF, LSL JSON, and JSONL formats via UnifiedDataLoader
