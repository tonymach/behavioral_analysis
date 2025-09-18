# Magic Leap Behavioral Analysis Pipeline

## 🧠 Cognitive Behavioral Analysis for AR Intervention Data

A modular Python framework for analyzing multi-modal behavioral data from Magic Leap AR sessions, focusing on working memory capacity, uncertainty detection, and motor performance.

## 📁 Project Structure

```
behavioral_analysis/
├── config/                 # Configuration and constants
│   ├── constants.py       # Global settings and thresholds
│   └── event_types.py     # Event type definitions
├── core/                  # Core data processing
│   ├── data_loader.py     # JSONL parsing and caching
│   └── event_processor.py # Event sequence extraction
├── metrics/               # Analysis modules
│   ├── working_memory.py  # Memory span & forgetting patterns
│   ├── uncertainty.py     # Multi-modal uncertainty detection
│   └── path_efficiency.py # Movement optimization metrics
├── visualization/         # Plotting utilities (Phase 2)
├── models/               # ML models (Phase 3)
└── main_pipeline.py      # Main analysis entry point
```

## 🚀 Quick Start

```python
from main_pipeline import BehavioralAnalysisPipeline

# Initialize pipeline
pipeline = BehavioralAnalysisPipeline()

# Analyze single session
results = pipeline.analyze_participant_session('FAR6', 'I1')

# Analyze all sessions for participant
longitudinal = pipeline.analyze_participant_longitudinal('FAR6')

# Save results
pipeline.save_results(results)
```

## 📊 Core Metrics Implemented

### Phase 1 (Complete) ✅
- **Working Memory Capacity**: Memory span between menu checks, sequence position effects
- **Uncertainty Detection**: Path degradation, gaze entropy, position variance cascades
- **Path Efficiency**: Movement optimization, trajectory classification, learning curves

### Phase 2 (In Progress) 🚧
- Station-specific performance analysis
- Composite behavioral signatures
- Phenotype classification

### Phase 3 (Planned) 📋
- Predictive modeling for clinical outcomes
- Real-time processing capabilities
- Automated report generation

## 🔧 Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Run analysis
python main_pipeline.py
```

## 📈 Key Features

- **Modular Architecture**: Reusable components for different analyses
- **Automatic Caching**: Fast reprocessing of large datasets
- **Multi-Scale Analysis**: From millisecond tremor to session-wide trends
- **Clinical Integration**: Metrics designed for intervention assessment

## 🔬 Analysis Capabilities

### Working Memory
- Tracks memory span growth as neuroplasticity indicator
- Identifies serial position effects (primacy/recency)
- Detects chunking strategies (2-2-2 vs 3-3 patterns)

### Uncertainty Detection
- Multi-modal cascade: path wobble → gaze wander → position shift
- Confidence scoring from combined behavioral indicators
- Trigger identification (errors, complexity, fatigue)

### Path Efficiency
- Real-time trajectory optimization calculation
- Movement strategy classification (direct, curved, exploratory)
- Learning curve extraction across sessions

## 📝 Data Format

Expects JSONL event files in structure:
```
Flight/
└── FAR*/
    └── Intervention/
        └── I*/
            └── data_*.txt (JSONL format)
```

## 🤝 Contributing

This is an active research project. Key areas for contribution:
- Eye tracking data integration
- Real-time processing optimization
- Additional phenotype classifiers
- Clinical outcome predictors

## 📚 Documentation

- [Technical Documentation](magic_leap_analysis_technical_doc.md)
- [Implementation Plan](comprehensive_implementation_plan.md)
- [Analysis Capabilities](capabilities_summary.md)

## 🏥 Clinical Applications

Designed for:
- Cognitive rehabilitation assessment
- Working memory training evaluation
- Motor learning progression tracking
- Intervention efficacy measurement

## 📊 Sample Output

```json
{
  "working_memory": {
    "average_span": 3.4,
    "max_span": 5,
    "chunking_pattern": "2-2-2",
    "serial_position_effect": "classic_u_shape"
  },
  "uncertainty": {
    "episodes": 12,
    "average_confidence": 0.72,
    "primary_trigger": "after_error"
  },
  "path_efficiency": {
    "global_efficiency": 0.68,
    "dominant_strategy": "curved_paths",
    "learning_rate": 0.023
  }
}
```

## 🏗️ Status

- ✅ Phase 1: Core metrics (Working Memory, Uncertainty, Path Efficiency)
- 🚧 Phase 2: Advanced analytics (Behavioral signatures, Phenotypes)
- 📋 Phase 3: Clinical integration (Predictive models, Reporting)

## 📧 Contact

For questions about this analysis pipeline, please refer to the technical documentation or submit an issue.

---
*Built for analyzing Magic Leap AR intervention data in cognitive rehabilitation research*