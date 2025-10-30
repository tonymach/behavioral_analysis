"""
Unified data loader that handles multiple file formats.
Supports:
- data_*.txt (JSONL) - FAR6, FAR7, FAR8
- lsl_game_event_*.json - FAR4
- *.xdf - FAR1, FAR2, FAR3 (if pyxdf available)
"""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Union
from abc import ABC, abstractmethod


class DataFormat(ABC):
    """Abstract base class for data format handlers."""

    @abstractmethod
    def can_handle(self, session_path: Path) -> bool:
        """Check if this format handler can process the given path."""
        pass

    @abstractmethod
    def load_events(self, session_path: Path) -> List[Dict]:
        """Load events from the session path."""
        pass

    @abstractmethod
    def normalize_event(self, event: Dict) -> Dict:
        """Normalize event to standard format."""
        pass


class JSONLFormat(DataFormat):
    """Handler for data_*.txt JSONL format (FAR6, FAR7, FAR8)."""

    def can_handle(self, session_path: Path) -> bool:
        """Check for data_*.txt files."""
        return len(list(session_path.glob("data_*.txt"))) > 0

    def load_events(self, session_path: Path) -> List[Dict]:
        """Load events from data_*.txt files."""
        events = []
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

        # Sort by timestamp
        events.sort(key=lambda x: x.get('Timestamp', ''))

        # Calculate relative time
        if events:
            session_start = datetime.fromisoformat(events[0]['Timestamp'])
            for event in events:
                event_time = datetime.fromisoformat(event['Timestamp'])
                event['RelativeTime'] = (event_time - session_start).total_seconds()

        return events

    def normalize_event(self, event: Dict) -> Dict:
        """Events are already in standard format."""
        return event


class LSLJSONFormat(DataFormat):
    """Handler for lsl_game_event_*.json format (FAR4)."""

    def can_handle(self, session_path: Path) -> bool:
        """Check for lsl_game_event_*.json files."""
        return len(list(session_path.glob("lsl_game_event_*.json"))) > 0

    def load_events(self, session_path: Path) -> List[Dict]:
        """Load events from lsl_game_event_*.json files."""
        events = []
        event_files = sorted(session_path.glob("lsl_game_event_*.json"))

        for event_file in event_files:
            with open(event_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        raw_event = json.loads(line)
                        # Convert to standard format
                        event = self.normalize_event(raw_event)
                        if event:
                            events.append(event)
                    except json.JSONDecodeError:
                        continue

        # Interpolate timestamps for events that don't have them
        # DeviceStats events (Type 9) have timestamps; others need interpolation
        last_known_time = None
        for i, event in enumerate(events):
            if event.get('Timestamp'):
                last_known_time = event['Timestamp']
            elif last_known_time:
                # Use last known timestamp (events between DeviceStats use that timestamp)
                event['Timestamp'] = last_known_time

        # Sort by timestamp if available
        events.sort(key=lambda x: x.get('Timestamp') or '')

        # Calculate relative time
        if events:
            # Helper function to strip timezone from timestamp string
            def strip_timezone(ts_str):
                """Remove timezone info from timestamp string"""
                # Handle formats like: 2025-01-21T11:01:33.795822-05:00 or ...Z
                if ts_str.endswith('Z'):
                    return ts_str[:-1]
                # Find last occurrence of + or - followed by timezone
                if '+' in ts_str:
                    return ts_str.split('+')[0]
                # Handle -05:00 style timezones (be careful not to remove date separator -)
                if 'T' in ts_str:
                    parts = ts_str.split('T')
                    if len(parts) == 2 and ('-' in parts[1] or '+' in parts[1]):
                        # Time part has timezone
                        time_part = parts[1]
                        # Find timezone offset (last - or + that's not in the middle of time)
                        for i in range(len(time_part)-1, -1, -1):
                            if time_part[i] in ['-', '+'] and ':' in time_part[i:]:
                                return parts[0] + 'T' + time_part[:i]
                return ts_str

            # Find first timestamp
            first_time = None
            for event in events:
                if event.get('Timestamp'):
                    try:
                        timestamp_str = strip_timezone(event['Timestamp'])
                        first_time = datetime.fromisoformat(timestamp_str)
                        break
                    except (TypeError, ValueError) as e:
                        print(f"Warning: Failed to parse first timestamp '{event.get('Timestamp')}': {e}")
                        continue

            if first_time:
                for event in events:
                    if event.get('Timestamp'):
                        try:
                            timestamp_str = strip_timezone(event['Timestamp'])
                            event_time = datetime.fromisoformat(timestamp_str)
                            event['RelativeTime'] = (event_time - first_time).total_seconds()
                        except (TypeError, ValueError) as e:
                            # Handle parsing errors
                            print(f"Warning: Failed to parse timestamp '{event.get('Timestamp')}': {e}")
                            event['RelativeTime'] = 0
                    else:
                        event['RelativeTime'] = 0

        # Final sort by RelativeTime to ensure monotonic timestamps
        events.sort(key=lambda x: x.get('RelativeTime', 0))

        return events

    def normalize_event(self, raw_event: Dict) -> Optional[Dict]:
        """Convert LSL format to standard format."""
        event_type = raw_event.get('eventType', '')
        event_data = raw_event.get('eventData', '')

        # Parse event_data if it's a string
        if isinstance(event_data, str):
            try:
                event_data = json.loads(event_data) if event_data else {}
            except json.JSONDecodeError:
                event_data = {}

        # Map event types to numeric codes
        type_mapping = {
            'SessionStart': 0,
            'GameStart': 0,
            'GameEnd': 1,
            'SessionEnd': 3,
            'ObjectMoveStart': 4,
            'ObjectMove': 5,
            'ObjectMoveEnd': 6,
            'DeviceStats': 9,
            'TaskUpdate': 10,
            'CorrectBirdPlacement': 11,
            'IncorrectBirdPlacement': 12,
            'ScoreChange': 13,
            'MultiplierChange': 14,
            'GameStateUpdate': 15,
            'TandemWalkingStart': 16,
            'TandemWalkingEnd': 17,
            'ButtonPress': 18,  # This is our Type 18!
        }

        type_code = type_mapping.get(event_type)
        if type_code is None:
            return None

        # Extract timestamp if available
        timestamp = event_data.get('Timestamp') if isinstance(event_data, dict) else None

        # For ButtonPress events, the Data field already has CurrentTasks
        if event_type == 'ButtonPress' and isinstance(event_data, dict):
            # Data already contains CurrentTasks
            data = event_data
        elif event_type == 'ScoreChange' and isinstance(event_data, dict):
            # Map field names for score changes
            data = {
                'Score': event_data.get('Score', event_data.get('NewScore', 0)),
                'ScoreChange': event_data.get('ScoreChange', event_data.get('Increment', 0)),
                'RecallMultiplier': event_data.get('RecallMultiplier', event_data.get('Multiplier', 1))
            }
            # Add other fields
            data.update({k: v for k, v in event_data.items()
                        if k not in ['Score', 'NewScore', 'ScoreChange', 'Increment', 'RecallMultiplier', 'Multiplier']})
        else:
            data = event_data if isinstance(event_data, dict) else {}

        return {
            'Type': type_code,
            'Timestamp': timestamp,
            'Data': data,
            'OriginalEventType': event_type  # Keep for reference
        }


class XDFFormat(DataFormat):
    """Handler for .xdf format (FAR1, FAR2, FAR3)."""

    def __init__(self):
        """Initialize and check for pyxdf."""
        try:
            import pyxdf
            self.pyxdf = pyxdf
            self.available = True
        except ImportError:
            self.pyxdf = None
            self.available = False

    def can_handle(self, session_path: Path) -> bool:
        """Check for .xdf files and pyxdf availability."""
        has_xdf = len(list(session_path.glob("*.xdf"))) > 0
        if has_xdf and not self.available:
            print("Warning: XDF files found but pyxdf not installed. Run: pip install pyxdf")
        return has_xdf and self.available

    def load_events(self, session_path: Path) -> List[Dict]:
        """Load events from .xdf files."""
        if not self.available:
            return []

        xdf_files = sorted(session_path.glob("*.xdf"))
        if not xdf_files:
            return []

        events = []

        for xdf_file in xdf_files:
            try:
                # Load XDF file
                data, header = self.pyxdf.load_xdf(str(xdf_file))

                # Find game event stream - prioritize UnityDataLogger_GameEvents
                game_stream = None
                for stream in data:
                    stream_info = stream['info']
                    # Handle numpy arrays or lists
                    stream_name = ''
                    if 'name' in stream_info:
                        name_field = stream_info['name']
                        if isinstance(name_field, (list, tuple)) and len(name_field) > 0:
                            stream_name = str(name_field[0])
                        else:
                            stream_name = str(name_field)

                    # Look for the main game events stream
                    if stream_name == 'UnityDataLogger_GameEvents':
                        game_stream = stream
                        break
                    elif 'game' in stream_name.lower() and 'event' in stream_name.lower():
                        game_stream = stream

                if game_stream:
                    time_series = game_stream['time_series']
                    time_stamps = game_stream['time_stamps']
                    start_time = time_stamps[0] if len(time_stamps) > 0 else 0

                    for timestamp, sample in zip(time_stamps, time_series):
                        # Sample is a list with one element containing JSON string
                        if isinstance(sample, (list, tuple)) and len(sample) > 0:
                            sample = sample[0]

                        if isinstance(sample, str):
                            try:
                                # Parse LSL event format
                                lsl_event = json.loads(sample)

                                # Normalize using LSL format handler
                                normalized = self.normalize_event(lsl_event)
                                if normalized:
                                    # Add timestamp info
                                    normalized['Timestamp'] = datetime.fromtimestamp(timestamp).isoformat()
                                    normalized['RelativeTime'] = timestamp - start_time
                                    events.append(normalized)
                            except json.JSONDecodeError:
                                continue

            except Exception as e:
                import traceback
                print(f"Error loading XDF file {xdf_file}: {e}")
                traceback.print_exc()

        # Sort by relative time
        events.sort(key=lambda x: x.get('RelativeTime', 0))

        return events

    def normalize_event(self, lsl_event: Dict) -> Optional[Dict]:
        """
        Normalize XDF events (which are in LSL format) to standard format.
        Reuses LSL normalization logic.
        """
        event_type = lsl_event.get('eventType', '')
        event_data = lsl_event.get('eventData', '')

        # Parse event_data if it's a string
        if isinstance(event_data, str):
            try:
                event_data = json.loads(event_data) if event_data else {}
            except json.JSONDecodeError:
                event_data = {}

        # Map event types to numeric codes (same as LSL)
        type_mapping = {
            'SessionStart': 0,
            'GameStart': 0,
            'GameEnd': 1,
            'SessionEnd': 3,
            'ObjectMoveStart': 4,
            'ObjectMove': 5,
            'ObjectMoveEnd': 6,
            'DeviceStats': 9,
            'TaskUpdate': 10,
            'CorrectBirdPlacement': 11,
            'IncorrectBirdPlacement': 12,
            'ScoreChange': 13,
            'MultiplierChange': 14,
            'GameStateUpdate': 15,
            'TandemWalkingStart': 16,
            'TandemWalkingEnd': 17,
            'ButtonPress': 18,
        }

        type_code = type_mapping.get(event_type)
        if type_code is None:
            return None

        # Extract timestamp if available
        timestamp = event_data.get('Timestamp') if isinstance(event_data, dict) else None

        # For ButtonPress events, the Data field already has CurrentTasks
        if event_type == 'ButtonPress' and isinstance(event_data, dict):
            data = event_data
        elif event_type == 'ScoreChange' and isinstance(event_data, dict):
            # Map field names for score changes
            data = {
                'Score': event_data.get('Score', event_data.get('NewScore', 0)),
                'ScoreChange': event_data.get('ScoreChange', event_data.get('Increment', 0)),
                'RecallMultiplier': event_data.get('RecallMultiplier', event_data.get('Multiplier', 1))
            }
            # Add other fields
            data.update({k: v for k, v in event_data.items()
                        if k not in ['Score', 'NewScore', 'ScoreChange', 'Increment', 'RecallMultiplier', 'Multiplier']})
        else:
            data = event_data if isinstance(event_data, dict) else {}

        return {
            'Type': type_code,
            'Timestamp': timestamp,
            'Data': data,
            'OriginalEventType': event_type
        }


class UnifiedDataLoader:
    """Unified loader that automatically detects and loads different formats."""

    def __init__(self, base_path: Optional[Path] = None):
        """Initialize with format handlers."""
        self.base_path = Path(base_path) if base_path else Path("/Users/anthonymachula/Documents/Flight")

        # Register format handlers in priority order
        self.formats = [
            JSONLFormat(),      # FAR6, FAR7, FAR8
            LSLJSONFormat(),    # FAR4
            XDFFormat(),        # FAR1, FAR2, FAR3
        ]

    def get_participants(self) -> List[str]:
        """Discover all participant folders."""
        return sorted([
            p.name for p in self.base_path.glob("FAR*")
            if p.is_dir()
        ])

    def get_sessions(self, participant: str) -> List[str]:
        """Get available intervention sessions for a participant (I1, I2, etc.)."""
        intervention_path = self.base_path / participant / "Intervention"
        if not intervention_path.exists():
            return []

        sessions = sorted([
            s.name for s in intervention_path.glob("I*")
            if s.is_dir()
        ])
        return sessions

    def get_baseline_sessions(self, participant: str) -> List[str]:
        """Get available baseline sessions for a participant (B1, B2, etc.)."""
        baseline_path = self.base_path / participant / "Baseline"
        if not baseline_path.exists():
            return []

        sessions = sorted([
            s.name for s in baseline_path.glob("B*")
            if s.is_dir()
        ])
        return sessions

    def get_assessment_sessions(self, participant: str) -> List[str]:
        """Get available assessment sessions for a participant (A1, A2, etc.)."""
        assessment_path = self.base_path / participant / "Assessment"
        if not assessment_path.exists():
            return []

        sessions = sorted([
            s.name for s in assessment_path.glob("A*")
            if s.is_dir()
        ])
        return sessions

    def detect_format(self, session_path: Path) -> Optional[DataFormat]:
        """Detect which format handler to use."""
        for format_handler in self.formats:
            if format_handler.can_handle(session_path):
                return format_handler
        return None

    def load_events(self, participant: str, session: str) -> List[Dict]:
        """
        Load events from any supported format.

        Args:
            participant: Participant ID
            session: Session ID (e.g., I1, B1, A1)

        Returns:
            List of normalized event dictionaries
        """
        # Determine folder based on session prefix
        participant_path = self.base_path / participant

        if session.startswith('B'):
            session_path = participant_path / "Baseline" / session
        elif session.startswith('A'):
            session_path = participant_path / "Assessment" / session
        elif session.startswith('I'):
            session_path = participant_path / "Intervention" / session
        else:
            print(f"Unknown session type: {session}")
            return []

        if not session_path.exists():
            print(f"Session path does not exist: {session_path}")
            return []

        # Detect format
        format_handler = self.detect_format(session_path)

        if not format_handler:
            print(f"No supported format found in {session_path}")
            return []

        # Load events using appropriate handler
        print(f"Loading {participant}/{session} using {format_handler.__class__.__name__}")
        events = format_handler.load_events(session_path)

        print(f"Loaded {len(events)} events")
        return events

    def get_participant_info(self, participant: str) -> Dict:
        """Get information about a participant's data format and sessions."""
        sessions = self.get_sessions(participant)

        if not sessions:
            return {
                'participant': participant,
                'sessions': [],
                'format': None,
                'available': False
            }

        # Check first session to determine format
        first_session_path = self.base_path / participant / "Intervention" / sessions[0]
        format_handler = self.detect_format(first_session_path)

        return {
            'participant': participant,
            'sessions': sessions,
            'format': format_handler.__class__.__name__ if format_handler else None,
            'available': format_handler is not None
        }


# Convenience function for backward compatibility
def load_events_unified(participant: str, session: str) -> List[Dict]:
    """Load events using the unified loader."""
    loader = UnifiedDataLoader()
    return loader.load_events(participant, session)