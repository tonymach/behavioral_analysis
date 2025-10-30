"""
Example usage of AnalysisRunner - showing how simple it makes everything!
"""
import streamlit as st
from core.analysis_runner import AnalysisRunner, AnalysisMode, create_selection_ui


# ============================================================================
# STEP 1: Write your analysis function (same function for ALL modes!)
# ============================================================================

def analyze_session(participant: str, session: str):
    """
    Your analysis function - works exactly the same for all modes
    Just focus on analyzing ONE session, the runner handles the rest!
    """
    from core.unified_loader import UnifiedDataLoader

    loader = UnifiedDataLoader()
    events = loader.load_events(participant, session)

    if not events:
        return None

    # Your analysis logic here
    placements = [e for e in events if e.get('Type') in [11, 12]]
    correct = sum(1 for e in placements if e.get('Type') == 11)
    incorrect = sum(1 for e in placements if e.get('Type') == 12)

    return {
        'participant': participant,
        'session': session,
        'correct_placements': correct,
        'incorrect_placements': incorrect,
        'accuracy': correct / (correct + incorrect) * 100 if (correct + incorrect) > 0 else 0
    }


# ============================================================================
# STEP 2: Use it in your page - ONE UI pattern for EVERYTHING!
# ============================================================================

st.title("Example Analysis Page")

# Choose your analysis mode
mode = st.selectbox(
    "Analysis Mode",
    [
        AnalysisMode.SINGLE_SESSION,
        AnalysisMode.WITHIN_PARTICIPANT,
        AnalysisMode.CROSS_PARTICIPANT_SINGLE,
        AnalysisMode.CROSS_PARTICIPANT_LONGITUDINAL,
        AnalysisMode.AGGREGATED_LONGITUDINAL
    ],
    format_func=lambda x: {
        AnalysisMode.SINGLE_SESSION: "Single Session (1 participant, 1 session)",
        AnalysisMode.WITHIN_PARTICIPANT: "Within-Participant Longitudinal (1 participant, all sessions)",
        AnalysisMode.CROSS_PARTICIPANT_SINGLE: "Cross-Participant Single (multiple participants, 1 session)",
        AnalysisMode.CROSS_PARTICIPANT_LONGITUDINAL: "Cross-Participant Longitudinal (multiple participants, all sessions)",
        AnalysisMode.AGGREGATED_LONGITUDINAL: "Aggregated Longitudinal (average by session across participants)"
    }[x]
)

# Create appropriate selection UI
selection = create_selection_ui(mode)

# Run analysis
if st.button("Run Analysis"):
    runner = AnalysisRunner()

    results_df = runner.run(
        analysis_func=analyze_session,
        mode=mode,
        participants=selection['participants'],
        sessions=selection['sessions'],
        show_progress=True
    )

    if results_df.empty:
        st.error("No results generated")
    else:
        st.success(f"Generated {len(results_df)} rows of results!")
        st.dataframe(results_df)

        # Your visualizations here - df structure adapts to mode automatically!
        if mode == AnalysisMode.AGGREGATED_LONGITUDINAL:
            st.line_chart(results_df.set_index('session')['accuracy'])
        elif mode in [AnalysisMode.WITHIN_PARTICIPANT, AnalysisMode.CROSS_PARTICIPANT_LONGITUDINAL]:
            import plotly.express as px
            fig = px.line(results_df, x='session', y='accuracy', color='participant')
            st.plotly_chart(fig)


# ============================================================================
# BENEFITS:
# ============================================================================
"""
1. Write analysis function ONCE - works for all modes
2. No more repetitive selection UI code
3. Automatic progress bars
4. Consistent data structures
5. Easy to switch between modes
6. Handles session sorting automatically
7. Handles missing data gracefully

BEFORE: 50+ lines of boilerplate per page
AFTER: 10 lines of actual analysis code
"""
