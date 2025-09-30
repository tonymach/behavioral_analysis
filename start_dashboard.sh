#!/bin/bash
# Quick start script for AR Memory Game Dashboard

echo "🧠 Starting AR Memory Game Analysis Dashboard..."
echo ""
echo "Dashboard will open in your browser at: http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop the dashboard"
echo ""

cd "$(dirname "$0")"
streamlit run dashboard.py
