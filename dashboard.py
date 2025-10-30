#!/usr/bin/env python3
"""
Interactive Dashboard for 6-Digit Sequence AR Memory Game Analysis
Multi-page Streamlit app with visualizations
"""

import streamlit as st
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Page configuration
st.set_page_config(
    page_title="AR Memory Game Analysis",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    </style>
""", unsafe_allow_html=True)

# Sidebar navigation
st.sidebar.title("🧠 AR Memory Game Analysis")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigate to:",
    ["📊 Overview", "👤 Participant Deep Dive", "📋 Daily Symptom Logbook", "⏱️ Reading Time Explorer", "🎮 3D Movement Tracking", "🔬 Statistical Comparison", "🎮 Metrics Playground", "🧠 Neuroimaging Summary"]
)

st.sidebar.markdown("---")
st.sidebar.info("""
    **About this dashboard:**

    Interactive analysis of behavioral data from 7 participants
    (FAR1-4, FAR6-8) across multiple AR memory game sessions.

    **Data formats supported:**
    - XDF (FAR1-3)
    - LSL JSON (FAR4)
    - JSONL (FAR6-8)
""")

# Main content based on page selection
if page == "📊 Overview":
    from pages import overview
    overview.show()
elif page == "👤 Participant Deep Dive":
    from pages import participant_detail
    participant_detail.show()
elif page == "📋 Daily Symptom Logbook":
    from pages import daily_symptoms
    daily_symptoms.show()
elif page == "⏱️ Reading Time Explorer":
    from pages import reading_time
    reading_time.show()
elif page == "🎮 3D Movement Tracking":
    from pages import movement_3d
    movement_3d.show()
elif page == "🔬 Statistical Comparison":
    from pages import statistical_comparison
    statistical_comparison.show()
elif page == "🎮 Metrics Playground":
    from pages import metrics_playground
    metrics_playground.show()
elif page == "🧠 Neuroimaging Summary":
    from pages import neuroimaging_summary
    neuroimaging_summary.show()
