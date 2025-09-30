"""
Synthetic Data Generator for Testing
Creates test data with known patterns to validate test suite
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any
import random
import json
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.event_types import EventType


class SyntheticDataGenerator:
    """Generate synthetic test data with known patterns"""

    def __init__(self):
        self.base_time = datetime.now()
        self.events = []

    def create_perfect_sequence(self) -> List[Dict]:
        """Create a perfect sequence (no checks, all correct, max score)"""
        events = []
        time_offset = 0

        # Red button press
        events.append(self._create_event(
            EventType.RED_BUTTON_PRESS,
            {},
            time_offset
        ))
        time_offset += 1

        # Task update with 6 digits
        digits = [3, 1, 5, 2, 6, 4]
        events.append(self._create_event(
            EventType.TASK_UPDATE,
            {'sequence': digits},
            time_offset
        ))
        time_offset += 8  # Sequence shown for 8 seconds

        # Complete all 6 stations perfectly
        current_score = 0
        for i, digit in enumerate(digits):
            multiplier = i + 1  # 1, 2, 3, 4, 5, 6

            # Bird spawn
            events.append(self._create_event(
                EventType.BIRD_SPAWN,
                {
                    'station_id': digit,
                    'bath_shape': 'circle',
                    'bird_count': 1,
                    'bird_colors': ['red']
                },
                time_offset
            ))
            time_offset += 0.5

            # Object move start
            events.append(self._create_event(
                EventType.OBJECT_MOVE_START,
                {'object': 'red_bird'},
                time_offset
            ))
            time_offset += 2

            # Object move end
            events.append(self._create_event(
                EventType.OBJECT_MOVE_END,
                {'object': 'red_bird'},
                time_offset
            ))
            time_offset += 0.5

            # Correct placement
            events.append(self._create_event(
                EventType.CORRECT_PLACEMENT,
                {'station_id': digit},
                time_offset
            ))
            time_offset += 0.1

            # Score change
            current_score += multiplier
            events.append(self._create_event(
                EventType.SCORE_CHANGE,
                {'NewScore': current_score, 'Increment': multiplier},
                time_offset
            ))

            # Multiplier change (if not last)
            if i < 5:
                events.append(self._create_event(
                    EventType.MULTIPLIER_CHANGE,
                    {'value': multiplier + 1},
                    time_offset + 0.1
                ))

            time_offset += 3  # Move to next station

        return events

    def create_sequence_with_checks(self) -> List[Dict]:
        """Create sequence with strategic checking"""
        events = []
        time_offset = 0

        # Red button and task update
        digits = [2, 4, 1, 6, 3, 5]
        events.extend([
            self._create_event(EventType.RED_BUTTON_PRESS, {}, time_offset),
            self._create_event(EventType.TASK_UPDATE, {'sequence': digits}, time_offset + 1)
        ])
        time_offset += 9

        current_score = 0

        # Complete first 3 stations
        for i in range(3):
            multiplier = i + 1
            events.extend(self._create_station_completion(
                digits[i], multiplier, True, time_offset
            ))
            current_score += multiplier
            events.append(self._create_event(
                EventType.SCORE_CHANGE,
                {'NewScore': current_score},
                time_offset + 3
            ))
            time_offset += 4

        # Check sequence (resets multiplier)
        events.append(self._create_event(
            EventType.SEQUENCE_CHECK,
            {'position': 4},
            time_offset
        ))
        time_offset += 2

        # Complete remaining stations with reset multiplier
        for i in range(3, 6):
            multiplier = i - 2  # Reset to 1, 2, 3
            events.extend(self._create_station_completion(
                digits[i], multiplier, True, time_offset
            ))
            current_score += multiplier
            events.append(self._create_event(
                EventType.SCORE_CHANGE,
                {'NewScore': current_score},
                time_offset + 3
            ))
            time_offset += 4

        return events

    def create_sequence_with_errors(self) -> List[Dict]:
        """Create sequence with some errors"""
        events = []
        time_offset = 0

        digits = [5, 3, 2, 4, 1, 6]
        events.extend([
            self._create_event(EventType.RED_BUTTON_PRESS, {}, time_offset),
            self._create_event(EventType.TASK_UPDATE, {'sequence': digits}, time_offset + 1)
        ])
        time_offset += 9

        current_score = 0
        multiplier = 1

        for i, digit in enumerate(digits):
            # Make some stations fail
            success = i not in [1, 3]  # Fail at positions 2 and 4

            if i == 1:  # First error
                # Wrong placement
                events.extend(self._create_station_completion(
                    digit, multiplier, False, time_offset
                ))
                events.append(self._create_event(
                    EventType.INCORRECT_PLACEMENT,
                    {'station_id': digit},
                    time_offset + 3
                ))
                # Score doesn't change, multiplier might reset
            else:
                events.extend(self._create_station_completion(
                    digit, multiplier, success, time_offset
                ))
                if success:
                    current_score += multiplier
                    multiplier = min(multiplier + 1, 6)
                    events.append(self._create_event(
                        EventType.SCORE_CHANGE,
                        {'NewScore': current_score},
                        time_offset + 3
                    ))

            time_offset += 4

        return events

    def create_inverted_control_sequence(self) -> List[Dict]:
        """Create sequence with mixed control types"""
        events = []
        time_offset = 0

        digits = [1, 2, 3, 4, 5, 6]
        events.extend([
            self._create_event(EventType.RED_BUTTON_PRESS, {}, time_offset),
            self._create_event(EventType.TASK_UPDATE, {'sequence': digits}, time_offset + 1)
        ])
        time_offset += 9

        current_score = 0

        for i, digit in enumerate(digits):
            # Alternate between direct and inverted
            bath_shape = 'circle' if i % 2 == 0 else 'square'
            control_type = 'direct' if bath_shape == 'circle' else 'inverted'

            # Bird spawn with control type
            events.append(self._create_event(
                EventType.BIRD_SPAWN,
                {
                    'station_id': digit,
                    'bath_shape': bath_shape,
                    'control_type': control_type,
                    'bird_count': random.choice([1, 2, 3]),
                    'bird_colors': ['red', 'blue', 'green'][:random.randint(1, 3)]
                },
                time_offset
            ))

            # Inverted controls take longer
            completion_time = 3 if control_type == 'direct' else 4
            events.extend(self._create_station_completion(
                digit, i + 1, True, time_offset, completion_time
            ))

            current_score += i + 1
            events.append(self._create_event(
                EventType.SCORE_CHANGE,
                {'NewScore': current_score},
                time_offset + completion_time
            ))

            time_offset += completion_time + 1

        return events

    def create_invalid_score_sequence(self) -> List[Dict]:
        """Create sequence with invalid score progression (for testing)"""
        events = []
        time_offset = 0

        digits = [1, 2, 3, 4, 5, 6]
        events.extend([
            self._create_event(EventType.RED_BUTTON_PRESS, {}, time_offset),
            self._create_event(EventType.TASK_UPDATE, {'sequence': digits}, time_offset + 1)
        ])
        time_offset += 9

        # Invalid: score decreases
        scores = [3, 6, 5, 8, 11, 10]  # Decrease at positions 3 and 6

        for i, (digit, score) in enumerate(zip(digits, scores)):
            events.extend(self._create_station_completion(
                digit, 1, True, time_offset
            ))
            events.append(self._create_event(
                EventType.SCORE_CHANGE,
                {'NewScore': score},
                time_offset + 3
            ))
            time_offset += 4

        return events

    def _create_event(self, event_type: EventType, data: Dict, time_offset: float) -> Dict:
        """Create a single event"""
        timestamp = self.base_time + timedelta(seconds=time_offset)
        return {
            'Timestamp': timestamp.isoformat(),
            'Type': event_type,
            'Data': data,
            'RelativeTime': time_offset
        }

    def _create_station_completion(self, station_id: int, multiplier: int,
                                  success: bool, time_offset: float,
                                  duration: float = 3) -> List[Dict]:
        """Create events for a station completion"""
        events = []

        # Object move start
        events.append(self._create_event(
            EventType.OBJECT_MOVE_START,
            {'station_id': station_id},
            time_offset + 0.5
        ))

        # Object move end
        events.append(self._create_event(
            EventType.OBJECT_MOVE_END,
            {'station_id': station_id},
            time_offset + duration - 0.5
        ))

        # Placement result
        if success:
            events.append(self._create_event(
                EventType.CORRECT_PLACEMENT,
                {'station_id': station_id},
                time_offset + duration
            ))
        else:
            events.append(self._create_event(
                EventType.INCORRECT_PLACEMENT,
                {'station_id': station_id},
                time_offset + duration
            ))

        return events

    def generate_full_session(self, num_sequences: int = 5) -> List[Dict]:
        """Generate a full session with multiple sequences"""
        all_events = []

        generators = [
            self.create_perfect_sequence,
            self.create_sequence_with_checks,
            self.create_sequence_with_errors,
            self.create_inverted_control_sequence,
        ]

        for i in range(num_sequences):
            # Pick a generator
            generator = random.choice(generators)

            # Update base time for this sequence
            if all_events:
                last_time = all_events[-1]['RelativeTime']
                self.base_time = self.base_time + timedelta(seconds=last_time + 10)

            # Generate sequence events
            sequence_events = generator()

            # Adjust relative times
            if all_events:
                for event in sequence_events:
                    event['RelativeTime'] += last_time + 10

            all_events.extend(sequence_events)

        return all_events

    def save_to_file(self, events: List[Dict], filename: str):
        """Save events to JSONL file"""
        output_path = Path("test_data") / filename
        output_path.parent.mkdir(exist_ok=True)

        with open(output_path, 'w') as f:
            for event in events:
                # Convert to JSONL format
                json.dump(event, f)
                f.write('\n')

        print(f"Saved {len(events)} events to {output_path}")
        return output_path


def create_test_scenarios():
    """Create various test scenarios"""
    generator = SyntheticDataGenerator()

    scenarios = {
        'perfect': generator.create_perfect_sequence(),
        'with_checks': generator.create_sequence_with_checks(),
        'with_errors': generator.create_sequence_with_errors(),
        'mixed_controls': generator.create_inverted_control_sequence(),
        'invalid_scores': generator.create_invalid_score_sequence(),
        'full_session': generator.generate_full_session(10)
    }

    return scenarios


if __name__ == "__main__":
    # Generate test data
    generator = SyntheticDataGenerator()

    print("Generating synthetic test data...")

    # Create different test scenarios
    scenarios = create_test_scenarios()

    # Save each scenario
    for name, events in scenarios.items():
        filename = f"synthetic_{name}.jsonl"
        generator.save_to_file(events, filename)
        print(f"Created {name}: {len(events)} events")

    print("\nTest data generation complete!")