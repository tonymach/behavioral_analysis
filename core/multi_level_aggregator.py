"""
Multi-Level Data Aggregator - Hierarchical data aggregation system

Supports aggregation at multiple temporal scales:
- Participant: Clinical, neuroimaging, learning trajectories
- Session: Performance, efficiency, error rates
- Sequence: Task configurations, sequence-level performance
- Task: Individual placements with corrections
- Event: Microsecond-level HMD/controller/eye data

This module provides drill-down capability across temporal scales.
"""
from enum import Enum
from typing import List, Dict, Optional, Callable, Any
import pandas as pd
import numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import multiprocessing

from .unified_loader import UnifiedDataLoader
from .analysis_runner import AnalysisRunner, AnalysisMode
from utils.session_sorting import sort_sessions_numerically
import config

# Use up to 12 threads for parallel processing
MAX_WORKERS = min(12, multiprocessing.cpu_count())


class AggregationLevel(Enum):
    """Hierarchical aggregation levels"""
    PARTICIPANT = "participant"        # Across all sessions for each participant
    SESSION = "session"                # Individual session metrics
    SEQUENCE = "sequence"              # Sequence-level (Type 10 configs)
    TASK = "task"                      # Individual task/placement level
    EVENT = "event"                    # Microsecond event-level data


class MultiLevelAggregator:
    """
    Aggregate data at any temporal/organizational level

    Usage:
        aggregator = MultiLevelAggregator()

        # Get participant-level summary
        participant_df = aggregator.aggregate(
            level=AggregationLevel.PARTICIPANT,
            participants=['FAR1', 'FAR3']
        )

        # Drill down to session level
        session_df = aggregator.aggregate(
            level=AggregationLevel.SESSION,
            participants=['FAR1']
        )

        # Drill down to task level for specific session
        task_df = aggregator.aggregate(
            level=AggregationLevel.TASK,
            participants=['FAR1'],
            sessions=['I5']
        )
    """

    def __init__(self):
        self.loader = UnifiedDataLoader()
        self.runner = AnalysisRunner()

    def get_available_participants(self) -> List[str]:
        """Get all available participants"""
        return self.runner.get_all_participants()

    def get_available_sessions(self, participant: str) -> List[str]:
        """Get all sessions for a participant"""
        return self.runner.get_participant_sessions(participant)

    def aggregate(
        self,
        level: AggregationLevel,
        participants: Optional[List[str]] = None,
        sessions: Optional[List[str]] = None,
        include_clinical: bool = True,
        custom_extractors: Optional[Dict[str, Callable]] = None
    ) -> pd.DataFrame:
        """
        Aggregate data at specified level

        Args:
            level: AggregationLevel enum
            participants: List of participants (None = all)
            sessions: List of sessions (None = all for each participant)
            include_clinical: Whether to merge clinical/neuroimaging data
            custom_extractors: Dict of {column_name: extraction_function}

        Returns:
            DataFrame with aggregated data at specified level
        """
        if participants is None:
            participants = self.get_available_participants()

        if level == AggregationLevel.PARTICIPANT:
            return self._aggregate_participant_level(participants, include_clinical)
        elif level == AggregationLevel.SESSION:
            return self._aggregate_session_level(participants, sessions, include_clinical)
        elif level == AggregationLevel.SEQUENCE:
            return self._aggregate_sequence_level(participants, sessions)
        elif level == AggregationLevel.TASK:
            return self._aggregate_task_level(participants, sessions)
        elif level == AggregationLevel.EVENT:
            return self._aggregate_event_level(participants, sessions)
        else:
            raise ValueError(f"Unknown aggregation level: {level}")

    def _aggregate_participant_level(
        self,
        participants: List[str],
        include_clinical: bool
    ) -> pd.DataFrame:
        """
        Aggregate to participant level - one row per participant

        Includes:
        - Session count
        - Total placements, accuracy
        - Average movement efficiency
        - Learning trajectory metrics
        - Clinical data (if include_clinical=True)
        """
        from utils.data_extraction import extract_session_summary

        rows = []

        for participant in participants:
            sessions = self.get_available_sessions(participant)

            # Aggregate across all sessions
            total_correct = 0
            total_incorrect = 0
            total_corrections = 0
            session_count = 0

            for session in sessions:
                try:
                    events = self.loader.load_events(participant, session)
                    if not events:
                        continue

                    summary = extract_session_summary(events)
                    total_correct += summary.get('correct_placements', 0)
                    total_incorrect += summary.get('incorrect_placements', 0)
                    total_corrections += summary.get('total_corrections', 0)
                    session_count += 1
                except Exception as e:
                    print(f"Warning: Error processing {participant}/{session}: {e}")
                    continue

            total_placements = total_correct + total_incorrect

            rows.append({
                'participant': participant,
                'session_count': session_count,
                'total_placements': total_placements,
                'correct_placements': total_correct,
                'incorrect_placements': total_incorrect,
                'accuracy': total_correct / total_placements if total_placements > 0 else 0,
                'total_corrections': total_corrections,
                'avg_corrections_per_task': total_corrections / total_placements if total_placements > 0 else 0
            })

        df = pd.DataFrame(rows)

        # Merge clinical data if requested
        if include_clinical and not df.empty:
            df = config.merge_clinical_data(df)

        return df

    def _process_single_session_parallel(self, participant: str, session: str):
        """Helper function for parallel session processing"""
        from utils.data_extraction import extract_session_summary
        from utils.movement_analysis import process_session_movements

        try:
            events = self.loader.load_events(participant, session)
            if not events:
                return None

            # Extract session summary
            summary = extract_session_summary(events)

            # Extract movement metrics
            movement = process_session_movements(participant, session)

            row = {
                'participant': participant,
                'session': session,
                'total_sequences': summary.get('total_sequences', 0),
                'total_tasks': summary.get('total_tasks', 0),
                'correct_placements': summary.get('correct_placements', 0),
                'incorrect_placements': summary.get('incorrect_placements', 0),
                'accuracy': summary.get('accuracy', 0),
                'total_corrections': summary.get('total_corrections', 0),
                'avg_corrections_per_task': summary.get('avg_corrections_per_task', 0)
            }

            # Add movement metrics if available
            if movement:
                row.update({
                    'hmd_path_direct': movement.get('hmd_path_direct', np.nan),
                    'hmd_path_inverted': movement.get('hmd_path_inverted', np.nan),
                    'controller_path_direct': movement.get('controller_path_direct', np.nan),
                    'controller_path_inverted': movement.get('controller_path_inverted', np.nan),
                    'task_counts_direct': movement.get('task_counts_direct', 0),
                    'task_counts_inverted': movement.get('task_counts_inverted', 0)
                })

            return row

        except Exception as e:
            print(f"Warning: Error processing {participant}/{session}: {e}")
            return None

    def _aggregate_session_level(
        self,
        participants: List[str],
        sessions: Optional[List[str]],
        include_clinical: bool
    ) -> pd.DataFrame:
        """
        Aggregate to session level - one row per session (PARALLEL)

        Includes:
        - Session-level performance metrics
        - Movement efficiency
        - Error rates
        - Task complexity distribution
        """
        # Build list of (participant, session) tuples to process
        tasks = []
        for participant in participants:
            available_sessions = self.get_available_sessions(participant)
            if sessions:
                available_sessions = [s for s in available_sessions if s in sessions]

            for session in available_sessions:
                tasks.append((participant, session))

        # Process in parallel using ThreadPoolExecutor
        rows = []
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            # Submit all tasks
            future_to_session = {
                executor.submit(self._process_single_session_parallel, p, s): (p, s)
                for p, s in tasks
            }

            # Collect results as they complete
            for future in as_completed(future_to_session):
                p, s = future_to_session[future]
                try:
                    result = future.result()
                    if result:
                        rows.append(result)
                except Exception as e:
                    print(f"ERROR: Failed to process {p}/{s}: {e}")
                    import traceback
                    traceback.print_exc()
                    # Continue processing other sessions

        df = pd.DataFrame(rows)

        # Merge clinical data if requested
        if include_clinical and not df.empty:
            df = config.merge_clinical_data(df)

        return df

    def _aggregate_sequence_level(
        self,
        participants: List[str],
        sessions: Optional[List[str]]
    ) -> pd.DataFrame:
        """
        Aggregate to sequence level - one row per sequence

        Includes:
        - Sequence number
        - Task configurations (6 tasks per sequence)
        - Control type distribution
        - Complexity distribution
        """
        from utils.data_extraction import extract_sequence_details

        all_sequences = []

        for participant in participants:
            available_sessions = self.get_available_sessions(participant)

            if sessions:
                available_sessions = [s for s in available_sessions if s in sessions]

            for session in available_sessions:
                try:
                    events = self.loader.load_events(participant, session)
                    if not events:
                        continue

                    seq_df = extract_sequence_details(events)
                    seq_df['participant'] = participant
                    seq_df['session'] = session

                    all_sequences.append(seq_df)

                except Exception as e:
                    print(f"Warning: Error processing {participant}/{session}: {e}")
                    continue

        if not all_sequences:
            return pd.DataFrame()

        # Filter out empty DataFrames before concatenation
        all_sequences = [df for df in all_sequences if not df.empty]

        if not all_sequences:
            return pd.DataFrame()

        return pd.concat(all_sequences, ignore_index=True)

    def _aggregate_task_level(
        self,
        participants: List[str],
        sessions: Optional[List[str]]
    ) -> pd.DataFrame:
        """
        Aggregate to task level - one row per placement

        Includes:
        - Task ID, station, bird color
        - Control type, complexity
        - Correct/incorrect
        - Correction count for this task
        """
        from utils.data_extraction import extract_all_task_corrections

        all_tasks = []

        for participant in participants:
            available_sessions = self.get_available_sessions(participant)

            if sessions:
                available_sessions = [s for s in available_sessions if s in sessions]

            for session in available_sessions:
                try:
                    events = self.loader.load_events(participant, session)
                    if not events:
                        continue

                    task_df = extract_all_task_corrections(events)
                    task_df['participant'] = participant
                    task_df['session'] = session

                    all_tasks.append(task_df)

                except Exception as e:
                    print(f"Warning: Error processing {participant}/{session}: {e}")
                    continue

        if not all_tasks:
            return pd.DataFrame()

        # Filter out empty DataFrames before concatenation
        all_tasks = [df for df in all_tasks if not df.empty]

        if not all_tasks:
            return pd.DataFrame()

        return pd.concat(all_tasks, ignore_index=True)

    def _aggregate_event_level(
        self,
        participants: List[str],
        sessions: Optional[List[str]]
    ) -> pd.DataFrame:
        """
        Aggregate to event level - raw event stream data

        This is the finest granularity - returns Type 9 events with positions

        WARNING: This can be HUGE (50-65Hz sampling = thousands of events per session)
        Only use for single session drill-down
        """
        from utils.movement_analysis import extract_positions, extract_hmd_rotations

        all_events = []

        for participant in participants:
            available_sessions = self.get_available_sessions(participant)

            if sessions:
                available_sessions = [s for s in available_sessions if s in sessions]

            for session in available_sessions:
                try:
                    events = self.loader.load_events(participant, session)
                    if not events:
                        continue

                    # Extract Type 9 events only
                    type_9_events = [e for e in events if e.get('Type') == 9]

                    rows = []
                    for event in type_9_events:
                        data = event.get('Data', {})
                        hmd_pos = data.get('HMDPos', {})
                        controller_pos = data.get('DevicePos', {})

                        rows.append({
                            'participant': participant,
                            'session': session,
                            'time': event.get('RelativeTime', 0),
                            'hmd_x': hmd_pos.get('x', np.nan) if hmd_pos else np.nan,
                            'hmd_y': hmd_pos.get('y', np.nan) if hmd_pos else np.nan,
                            'hmd_z': hmd_pos.get('z', np.nan) if hmd_pos else np.nan,
                            'controller_x': controller_pos.get('x', np.nan) if controller_pos else np.nan,
                            'controller_y': controller_pos.get('y', np.nan) if controller_pos else np.nan,
                            'controller_z': controller_pos.get('z', np.nan) if controller_pos else np.nan
                        })

                    all_events.extend(rows)

                except Exception as e:
                    print(f"Warning: Error processing {participant}/{session}: {e}")
                    continue

        return pd.DataFrame(all_events)

    def drill_down(
        self,
        from_df: pd.DataFrame,
        to_level: AggregationLevel,
        filter_column: str,
        filter_value: Any
    ) -> pd.DataFrame:
        """
        Drill down from current level to finer level with filtering

        Example:
            # Start with participant-level data
            participant_df = aggregator.aggregate(AggregationLevel.PARTICIPANT)

            # Drill down to sessions for FAR1
            session_df = aggregator.drill_down(
                from_df=participant_df,
                to_level=AggregationLevel.SESSION,
                filter_column='participant',
                filter_value='FAR1'
            )

        Args:
            from_df: Current DataFrame
            to_level: Target aggregation level
            filter_column: Column to filter on (e.g., 'participant', 'session')
            filter_value: Value to filter for

        Returns:
            DataFrame at finer aggregation level
        """
        # Extract filter criteria
        if filter_column == 'participant':
            participants = [filter_value]
            sessions = None
        elif filter_column == 'session':
            # Need participant from parent df
            if 'session' not in from_df.columns or 'participant' not in from_df.columns:
                raise ValueError("DataFrame must contain 'session' and 'participant' columns for session drill-down")
            participant_row = from_df[from_df['session'] == filter_value]
            if participant_row.empty:
                return pd.DataFrame()
            participants = [participant_row.iloc[0]['participant']]
            sessions = [filter_value]
        else:
            raise ValueError(f"Unknown filter column: {filter_column}")

        # Aggregate at target level
        return self.aggregate(
            level=to_level,
            participants=participants,
            sessions=sessions,
            include_clinical=False  # Don't re-merge clinical on drill-down
        )
