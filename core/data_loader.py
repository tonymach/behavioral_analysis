"""
Data loading module for Magic Leap behavioral data.
Handles JSONL parsing, caching, and basic preprocessing.
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import pickle
import hashlib
from typing import List, Optional, Tuple

import config

# Event type enumeration
class EventType:
    """Event type enumeration"""
    SESSION_START = 2
    SESSION_END = 3
    OBJECT_MOVE_START = 4
    OBJECT_MOVE = 5
    OBJECT_MOVE_END = 6
    DEVICE_STATS = 9
    TASK_UPDATE = 10
    CORRECT_PLACEMENT = 11
    INCORRECT_PLACEMENT = 12
    SCORE_CHANGE = 13
    MULTIPLIER_CHANGE = 14
    BUTTON_PRESS = 18


class DataLoader:
    """Handles loading and caching of Magic Leap data files."""

    def __init__(self, base_path: Optional[Path] = None):
        """
        Initialize DataLoader.

        Args:
            base_path: Base directory containing participant folders
        """
        self.base_path = Path(base_path) if base_path else config.BASE_PATH
        self.cache_enabled = config.CACHE_ENABLED
        self._participants_cache = None

    def get_participants(self) -> List[str]:
        """
        Discover all participant folders.

        Returns:
            List of participant IDs (e.g., ['FAR1', 'FAR2', ...])
        """
        if self._participants_cache is None:
            self._participants_cache = sorted([
                p.name for p in self.base_path.glob("FAR*")
                if p.is_dir()
            ])
        return self._participants_cache

    def get_sessions(self, participant: str) -> List[str]:
        """
        Get available sessions for a participant.

        Args:
            participant: Participant ID (e.g., 'FAR6')

        Returns:
            List of session IDs (e.g., ['I1', 'I2', ...])
        """
        intervention_path = self.base_path / participant / "Intervention"
        if not intervention_path.exists():
            return []

        sessions = sorted([
            s.name for s in intervention_path.glob("I*")
            if s.is_dir()
        ])
        return sessions

    def load_events(self, participant: str, session: str,
                   use_cache: bool = True) -> pd.DataFrame:
        """
        Load event data from JSONL files.

        Args:
            participant: Participant ID
            session: Session ID
            use_cache: Whether to use cached data if available

        Returns:
            DataFrame with columns: Timestamp, Type, Data, RelativeTime
        """
        # Check cache first
        cache_key = f"events_{participant}_{session}"
        if use_cache and self.cache_enabled:
            cached_data = self._load_from_cache(cache_key)
            if cached_data is not None:
                return cached_data

        # Load from files
        session_path = self.base_path / participant / "Intervention" / session
        events = []

        # Load all data_*.txt files
        data_files = sorted(session_path.glob("data_*.txt"))

        for data_file in data_files:
            with open(data_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        event = json.loads(line)
                        events.append(event)
                    except json.JSONDecodeError as e:
                        print(f"Warning: Failed to parse line in {data_file}: {e}")
                        continue

        if not events:
            return pd.DataFrame()

        # Convert to DataFrame
        df = pd.DataFrame(events)

        # Parse timestamps
        df['Timestamp'] = pd.to_datetime(df['Timestamp'])

        # Convert event types
        df['Type'] = df['Type'].apply(self._parse_event_type)

        # Sort by timestamp
        df = df.sort_values('Timestamp').reset_index(drop=True)

        # Calculate relative time from session start
        if len(df) > 0:
            session_start = df['Timestamp'].iloc[0]
            df['RelativeTime'] = (df['Timestamp'] - session_start).dt.total_seconds()
        else:
            df['RelativeTime'] = pd.Series(dtype=float)

        # Cache the result
        if use_cache and self.cache_enabled:
            self._save_to_cache(cache_key, df)

        return df

    def load_continuous(self, events_df: pd.DataFrame) -> pd.DataFrame:
        """
        Extract continuous metrics from device stats events.

        Args:
            events_df: DataFrame of events

        Returns:
            DataFrame with continuous tracking data
        """
        # Filter for device stats events
        device_stats = events_df[events_df['Type'] == EventType.DEVICE_STATS].copy()

        if len(device_stats) == 0:
            return pd.DataFrame()

        # Extract metrics from nested data
        metrics = []

        for _, row in device_stats.iterrows():
            data = row['Data']

            # Basic metrics that should always be present
            metric = {
                'Timestamp': row['Timestamp'],
                'RelativeTime': row['RelativeTime'],
            }

            # Head tracking
            if 'HMDPos' in data:
                metric['HMD_X'] = data['HMDPos'].get('x', np.nan)
                metric['HMD_Y'] = data['HMDPos'].get('y', np.nan)
                metric['HMD_Z'] = data['HMDPos'].get('z', np.nan)

            if 'HMDRot' in data:
                metric['HMD_RotX'] = data['HMDRot'].get('x', np.nan)
                metric['HMD_RotY'] = data['HMDRot'].get('y', np.nan)
                metric['HMD_RotZ'] = data['HMDRot'].get('z', np.nan)
                metric['HMD_RotW'] = data['HMDRot'].get('w', np.nan)

            # Controller tracking
            if 'DevicePos' in data:
                metric['Controller_X'] = data['DevicePos'].get('x', np.nan)
                metric['Controller_Y'] = data['DevicePos'].get('y', np.nan)
                metric['Controller_Z'] = data['DevicePos'].get('z', np.nan)

            if 'DeviceVel' in data:
                metric['Controller_VelX'] = data['DeviceVel'].get('x', np.nan)
                metric['Controller_VelY'] = data['DeviceVel'].get('y', np.nan)
                metric['Controller_VelZ'] = data['DeviceVel'].get('z', np.nan)

            # Button states
            metric['Trigger'] = data.get('Trigger', 0.0)
            metric['GripButton'] = data.get('GripButton', 0.0)
            metric['MenuButton'] = data.get('MenuButton', 0.0)

            # Eye tracking
            if 'EyeTracking' in data and data['EyeTracking']:
                eye_data = data['EyeTracking']
                metric['EyeTracked'] = eye_data.get('IsTracked', False)

                if eye_data.get('GazeDirection'):
                    metric['Gaze_X'] = eye_data['GazeDirection'].get('x', np.nan)
                    metric['Gaze_Y'] = eye_data['GazeDirection'].get('y', np.nan)
                    metric['Gaze_Z'] = eye_data['GazeDirection'].get('z', np.nan)

                # Pupil data
                if eye_data.get('PupilData'):
                    for pupil_info in eye_data['PupilData']:
                        if pupil_info.get('Eye') == 'Left':
                            metric['PupilLeft'] = pupil_info.get('PupilDiameter', np.nan)
                        elif pupil_info.get('Eye') == 'Right':
                            metric['PupilRight'] = pupil_info.get('PupilDiameter', np.nan)

            metrics.append(metric)

        return pd.DataFrame(metrics)

    def load_session_data(self, participant: str, session: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Load both event and continuous data for a session.

        Args:
            participant: Participant ID
            session: Session ID

        Returns:
            Tuple of (events_df, continuous_df)
        """
        events_df = self.load_events(participant, session)
        continuous_df = self.load_continuous(events_df)
        return events_df, continuous_df

    def _parse_event_type(self, event_type):
        """Convert event type to EventType enum if possible."""
        if isinstance(event_type, EventType):
            return event_type
        elif isinstance(event_type, int):
            try:
                return EventType(event_type)
            except ValueError:
                return event_type
        else:
            return event_type

    def _get_cache_path(self, cache_key: str) -> Path:
        """Generate cache file path for a given key."""
        hash_key = hashlib.md5(cache_key.encode()).hexdigest()
        return config.CACHE_PATH / f"{hash_key}.pkl"

    def _load_from_cache(self, cache_key: str) -> Optional[pd.DataFrame]:
        """Load data from cache if available."""
        cache_path = self._get_cache_path(cache_key)

        if not cache_path.exists():
            return None

        try:
            # Check if cache is expired (simplified - could add timestamp checks)
            with open(cache_path, 'rb') as f:
                data = pickle.load(f)
            return data
        except Exception as e:
            print(f"Warning: Failed to load cache {cache_key}: {e}")
            return None

    def _save_to_cache(self, cache_key: str, data: pd.DataFrame) -> None:
        """Save data to cache."""
        cache_path = self._get_cache_path(cache_key)

        try:
            with open(cache_path, 'wb') as f:
                pickle.dump(data, f)
        except Exception as e:
            print(f"Warning: Failed to save cache {cache_key}: {e}")

    def clear_cache(self) -> None:
        """Clear all cached data."""
        if config.CACHE_PATH.exists():
            for cache_file in config.CACHE_PATH.glob("*.pkl"):
                cache_file.unlink()
        print("Cache cleared.")