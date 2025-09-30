"""
Simple data loader without pandas dependency.
"""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional


class SimpleDataLoader:
    """Handles loading of Magic Leap data files without pandas."""

    def __init__(self, base_path: Optional[Path] = None):
        """
        Initialize SimpleDataLoader.

        Args:
            base_path: Base directory containing participant folders
        """
        self.base_path = Path(base_path) if base_path else Path("/Users/anthonymachula/Documents/Flight")

    def get_participants(self) -> List[str]:
        """
        Discover all participant folders.

        Returns:
            List of participant IDs (e.g., ['FAR1', 'FAR2', ...])
        """
        return sorted([
            p.name for p in self.base_path.glob("FAR*")
            if p.is_dir()
        ])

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

    def load_events(self, participant: str, session: str) -> List[Dict]:
        """
        Load event data from JSONL files.

        Args:
            participant: Participant ID
            session: Session ID

        Returns:
            List of event dictionaries
        """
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
            return []

        # Sort by timestamp
        events.sort(key=lambda x: x.get('Timestamp', ''))

        # Calculate relative time from session start
        if events:
            session_start = datetime.fromisoformat(events[0]['Timestamp'])
            for event in events:
                event_time = datetime.fromisoformat(event['Timestamp'])
                event['RelativeTime'] = (event_time - session_start).total_seconds()

        return events