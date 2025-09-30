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

        # Sort by timestamp if available
        events.sort(key=lambda x: x.get('Timestamp') or '')

        # Calculate relative time
        if events:
            # Find first timestamp
            first_time = None
            for event in events:
                if event.get('Timestamp'):
                    first_time = datetime.fromisoformat(event['Timestamp'])
                    break

            if first_time:
                for event in events:
                    if event.get('Timestamp'):
                        try:
                            event_time = datetime.fromisoformat(event['Timestamp'])
                            event['RelativeTime'] = (event_time - first_time).total_seconds()
                        except (TypeError, ValueError):
                            # Handle timezone issues or parsing errors
                            event['RelativeTime'] = 0
                    else:
                        event['RelativeTime'] = 0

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
        """Get available sessions for a participant."""
        intervention_path = self.base_path / participant / "Intervention"
        if not intervention_path.exists():
            return []

        sessions = sorted([
            s.name for s in intervention_path.glob("I*")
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
            session: Session ID

        Returns:
            List of normalized event dictionaries
        """
        session_path = self.base_path / participant / "Intervention" / session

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