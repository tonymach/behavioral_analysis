"""
Unified Analysis Runner - Handle all analysis modes in one place

Supports:
- Single session analysis
- Within-participant longitudinal
- Cross-participant single session
- Cross-participant longitudinal
- Aggregated longitudinal (average across participants)
"""
import pandas as pd
import streamlit as st
from pathlib import Path
from typing import Callable, List, Dict, Any, Optional
from enum import Enum

from .unified_loader import UnifiedDataLoader
from utils.session_sorting import sort_sessions_numerically


class AnalysisMode(Enum):
    """Analysis execution modes"""
    SINGLE_SESSION = "single_session"                    # 1 participant, 1 session
    WITHIN_PARTICIPANT = "within_participant"             # 1 participant, multiple sessions
    CROSS_PARTICIPANT_SINGLE = "cross_participant_single" # Multiple participants, 1 session each
    CROSS_PARTICIPANT_LONGITUDINAL = "cross_participant_longitudinal"  # Multiple participants, all sessions
    AGGREGATED_LONGITUDINAL = "aggregated_longitudinal"   # Average by session across participants


class AnalysisRunner:
    """
    Unified runner for all analysis patterns

    Usage:
        runner = AnalysisRunner()

        # Define your analysis function
        def analyze_session(participant, session):
            # Your analysis code here
            return {'metric': value, ...}

        # Run in any mode
        results = runner.run(
            analysis_func=analyze_session,
            mode=AnalysisMode.WITHIN_PARTICIPANT,
            participants=['FAR001'],
            sessions=None  # Will auto-detect all sessions
        )
    """

    def __init__(self):
        self.loader = UnifiedDataLoader()
        self.data_path = Path('/Users/anthonymachula/Documents/Flight')

    def get_all_participants(self) -> List[str]:
        """Get all available participants"""
        return sorted([p.name for p in self.data_path.iterdir()
                      if p.is_dir() and p.name.startswith('FAR')])

    def get_participant_sessions(self, participant: str) -> List[str]:
        """Get all sessions for a participant, sorted numerically"""
        sessions = self.loader.get_sessions(participant)
        return sort_sessions_numerically(sessions)

    def run(
        self,
        analysis_func: Callable[[str, str], Dict[str, Any]],
        mode: AnalysisMode,
        participants: Optional[List[str]] = None,
        sessions: Optional[List[str]] = None,
        show_progress: bool = True
    ) -> pd.DataFrame:
        """
        Run analysis in specified mode

        Args:
            analysis_func: Function that takes (participant, session) and returns dict of metrics
            mode: AnalysisMode enum specifying how to aggregate
            participants: List of participants (None = all participants for cross-participant modes)
            sessions: List of sessions (None = all sessions for longitudinal modes)
            show_progress: Show streamlit progress bar

        Returns:
            DataFrame with results structured according to mode
        """

        if mode == AnalysisMode.SINGLE_SESSION:
            return self._run_single_session(analysis_func, participants[0], sessions[0])

        elif mode == AnalysisMode.WITHIN_PARTICIPANT:
            return self._run_within_participant(analysis_func, participants[0], sessions, show_progress)

        elif mode == AnalysisMode.CROSS_PARTICIPANT_SINGLE:
            return self._run_cross_participant_single(analysis_func, participants, sessions[0], show_progress)

        elif mode == AnalysisMode.CROSS_PARTICIPANT_LONGITUDINAL:
            return self._run_cross_participant_longitudinal(analysis_func, participants, sessions, show_progress)

        elif mode == AnalysisMode.AGGREGATED_LONGITUDINAL:
            return self._run_aggregated_longitudinal(analysis_func, participants, sessions, show_progress)

        else:
            raise ValueError(f"Unknown analysis mode: {mode}")

    def _run_single_session(
        self,
        analysis_func: Callable,
        participant: str,
        session: str
    ) -> pd.DataFrame:
        """Run analysis on single session"""
        result = analysis_func(participant, session)
        if result is None:
            return pd.DataFrame()
        return pd.DataFrame([result])

    def _run_within_participant(
        self,
        analysis_func: Callable,
        participant: str,
        sessions: Optional[List[str]],
        show_progress: bool
    ) -> pd.DataFrame:
        """Run analysis across all sessions for one participant"""

        if sessions is None:
            sessions = self.get_participant_sessions(participant)

        results = []

        if show_progress:
            progress_bar = st.progress(0)
            status_text = st.empty()

        for idx, session in enumerate(sessions):
            if show_progress:
                status_text.text(f"Analyzing {participant} - {session} ({idx+1}/{len(sessions)})")
                progress_bar.progress((idx + 1) / len(sessions))

            result = analysis_func(participant, session)
            if result:
                results.append(result)

        if show_progress:
            status_text.text("✅ Analysis complete!")

        return pd.DataFrame(results)

    def _run_cross_participant_single(
        self,
        analysis_func: Callable,
        participants: Optional[List[str]],
        session: str,
        show_progress: bool
    ) -> pd.DataFrame:
        """Run analysis on single session across multiple participants"""

        if participants is None:
            participants = self.get_all_participants()

        results = []

        if show_progress:
            progress_bar = st.progress(0)
            status_text = st.empty()

        for idx, participant in enumerate(participants):
            if show_progress:
                status_text.text(f"Analyzing {participant} - {session} ({idx+1}/{len(participants)})")
                progress_bar.progress((idx + 1) / len(participants))

            # Check if participant has this session
            available_sessions = self.get_participant_sessions(participant)
            if session not in available_sessions:
                continue

            result = analysis_func(participant, session)
            if result:
                results.append(result)

        if show_progress:
            status_text.text("✅ Analysis complete!")

        return pd.DataFrame(results)

    def _run_cross_participant_longitudinal(
        self,
        analysis_func: Callable,
        participants: Optional[List[str]],
        sessions: Optional[List[str]],
        show_progress: bool
    ) -> pd.DataFrame:
        """Run analysis across all sessions for multiple participants"""

        if participants is None:
            participants = self.get_all_participants()

        results = []
        total_work = 0

        # Calculate total work
        for participant in participants:
            p_sessions = self.get_participant_sessions(participant)
            if sessions:
                p_sessions = [s for s in p_sessions if s in sessions]
            total_work += len(p_sessions)

        if show_progress:
            progress_bar = st.progress(0)
            status_text = st.empty()

        completed = 0

        for participant in participants:
            p_sessions = self.get_participant_sessions(participant)
            if sessions:
                p_sessions = [s for s in p_sessions if s in sessions]

            for session in p_sessions:
                if show_progress:
                    status_text.text(f"Analyzing {participant} - {session} ({completed+1}/{total_work})")
                    progress_bar.progress((completed + 1) / total_work)

                result = analysis_func(participant, session)
                if result:
                    results.append(result)

                completed += 1

        if show_progress:
            status_text.text("✅ Analysis complete!")

        return pd.DataFrame(results)

    def _run_aggregated_longitudinal(
        self,
        analysis_func: Callable,
        participants: Optional[List[str]],
        sessions: Optional[List[str]],
        show_progress: bool
    ) -> pd.DataFrame:
        """
        Run analysis and aggregate by session (average across participants)

        Returns one row per session with averaged metrics
        """

        # First get all individual results
        df = self._run_cross_participant_longitudinal(
            analysis_func, participants, sessions, show_progress
        )

        if df.empty:
            return df

        # Group by session and aggregate
        # Identify numeric columns for aggregation
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()

        # Aggregate: mean for numeric, count for participants
        agg_dict = {col: 'mean' for col in numeric_cols}
        agg_dict['participant'] = 'count'  # Count participants per session

        aggregated = df.groupby('session').agg(agg_dict).reset_index()
        aggregated.rename(columns={'participant': 'n_participants'}, inplace=True)

        # Sort sessions numerically
        aggregated['session_num'] = aggregated['session'].str.extract(r'(\d+)').astype(int)
        aggregated = aggregated.sort_values('session_num').drop(columns=['session_num'])

        return aggregated


def create_selection_ui(mode: AnalysisMode) -> Dict[str, Any]:
    """
    Create appropriate UI for participant/session selection based on mode

    Returns:
        dict with 'participants' and 'sessions' keys
    """
    runner = AnalysisRunner()
    all_participants = runner.get_all_participants()

    selection = {'participants': None, 'sessions': None}

    if mode == AnalysisMode.SINGLE_SESSION:
        # Single participant, single session
        col1, col2 = st.columns(2)
        with col1:
            participant = st.selectbox("Select Participant", all_participants)
        with col2:
            if participant:
                sessions = runner.get_participant_sessions(participant)
                session = st.selectbox("Select Session", sessions)

        selection['participants'] = [participant] if participant else []
        selection['sessions'] = [session] if session else []

    elif mode == AnalysisMode.WITHIN_PARTICIPANT:
        # Single participant, all or multiple sessions
        participant = st.selectbox("Select Participant", all_participants)

        if participant:
            sessions = runner.get_participant_sessions(participant)
            session_selection = st.multiselect(
                "Select Sessions (leave empty for all)",
                sessions,
                default=None
            )

        selection['participants'] = [participant] if participant else []
        selection['sessions'] = session_selection if session_selection else None

    elif mode == AnalysisMode.CROSS_PARTICIPANT_SINGLE:
        # Multiple participants, single session
        col1, col2 = st.columns(2)
        with col1:
            participant_selection = st.multiselect(
                "Select Participants (leave empty for all)",
                all_participants,
                default=None
            )
        with col2:
            # Show common sessions
            if participant_selection:
                all_sessions = set()
                for p in participant_selection:
                    all_sessions.update(runner.get_participant_sessions(p))
                session = st.selectbox("Select Session", sorted(all_sessions))
            else:
                session = st.text_input("Session name (e.g., I1)")

        selection['participants'] = participant_selection if participant_selection else None
        selection['sessions'] = [session] if session else []

    elif mode in [AnalysisMode.CROSS_PARTICIPANT_LONGITUDINAL, AnalysisMode.AGGREGATED_LONGITUDINAL]:
        # Multiple participants, multiple sessions
        st.markdown("### Participant Selection")

        # Quick select buttons
        col1, col2 = st.columns(2)
        with col1:
            select_all = st.button("Select All Participants")
        with col2:
            clear_all = st.button("Clear All")

        # Initialize session state
        if 'selected_participants' not in st.session_state:
            st.session_state['selected_participants'] = []

        if select_all:
            st.session_state['selected_participants'] = all_participants
        if clear_all:
            st.session_state['selected_participants'] = []

        participant_selection = st.multiselect(
            "Select Participants",
            all_participants,
            default=st.session_state['selected_participants']
        )

        st.session_state['selected_participants'] = participant_selection

        st.markdown("### Session Selection")
        session_selection = st.multiselect(
            "Select Sessions (leave empty for all)",
            ["I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8", "I9", "I10", "I11", "I12"],
            default=None
        )

        selection['participants'] = participant_selection if participant_selection else None
        selection['sessions'] = session_selection if session_selection else None

    return selection
