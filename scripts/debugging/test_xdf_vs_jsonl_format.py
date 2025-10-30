"""
Unit test to diagnose differences between XDF (FAR1/2/3) and JSONL (FAR7/8) formats
Specifically looking at TaskUpdate events and BirdBathShape field
"""

import unittest
import sys
from pathlib import Path
from core.unified_loader import UnifiedDataLoader


class TestDataFormatDifferences(unittest.TestCase):
    """Test data format parsing differences between participants"""

    @classmethod
    def setUpClass(cls):
        """Load data once for all tests"""
        cls.loader = UnifiedDataLoader()

        # Load XDF format participant (FAR1, session I2)
        cls.far1_events = cls.loader.load_events('FAR1', 'I2')
        cls.far1_type10 = [e for e in cls.far1_events if e.get('Type') == 10]

        # Load JSONL format participant (FAR7, session I2)
        cls.far7_events = cls.loader.load_events('FAR7', 'I2')
        cls.far7_type10 = [e for e in cls.far7_events if e.get('Type') == 10]

    def test_both_formats_have_type10_events(self):
        """Both formats should have TaskUpdate (Type 10) events"""
        self.assertGreater(len(self.far1_type10), 0, "FAR1 should have Type 10 events")
        self.assertGreater(len(self.far7_type10), 0, "FAR7 should have Type 10 events")

    def test_type10_events_have_data_field(self):
        """Type 10 events should have Data field"""
        if self.far1_type10:
            self.assertIn('Data', self.far1_type10[0], "FAR1 Type 10 should have Data field")
        if self.far7_type10:
            self.assertIn('Data', self.far7_type10[0], "FAR7 Type 10 should have Data field")

    def test_type10_events_have_tasks_array(self):
        """Type 10 events should have Tasks array in Data"""
        if self.far1_type10:
            data = self.far1_type10[0].get('Data', {})
            self.assertIn('Tasks', data, f"FAR1 Type 10 Data should have Tasks. Keys: {list(data.keys())}")

        if self.far7_type10:
            data = self.far7_type10[0].get('Data', {})
            self.assertIn('Tasks', data, f"FAR7 Type 10 Data should have Tasks. Keys: {list(data.keys())}")

    def test_tasks_array_is_not_empty(self):
        """Tasks array should contain task objects"""
        if self.far1_type10:
            tasks = self.far1_type10[0].get('Data', {}).get('Tasks', [])
            self.assertGreater(len(tasks), 0, "FAR1 Tasks array should not be empty")

        if self.far7_type10:
            tasks = self.far7_type10[0].get('Data', {}).get('Tasks', [])
            self.assertGreater(len(tasks), 0, "FAR7 Tasks array should not be empty")

    def test_tasks_have_birdbathshape(self):
        """Each task should have BirdBathShape field"""
        if self.far1_type10:
            tasks = self.far1_type10[0].get('Data', {}).get('Tasks', [])
            if tasks:
                task = tasks[0]
                self.assertIn('BirdBathShape', task,
                    f"FAR1 task should have BirdBathShape. Task keys: {list(task.keys())}")

        if self.far7_type10:
            tasks = self.far7_type10[0].get('Data', {}).get('Tasks', [])
            if tasks:
                task = tasks[0]
                self.assertIn('BirdBathShape', task,
                    f"FAR7 task should have BirdBathShape. Task keys: {list(task.keys())}")

    def test_birdbathshape_values_are_valid(self):
        """BirdBathShape should be 0 (inverted) or 1 (direct)"""
        for event in self.far1_type10[:5]:  # Check first 5
            tasks = event.get('Data', {}).get('Tasks', [])
            for i, task in enumerate(tasks):
                if 'BirdBathShape' in task:
                    value = task['BirdBathShape']
                    self.assertIn(value, [0, 1],
                        f"FAR1 BirdBathShape should be 0 or 1, got {value} in task {i}")

        for event in self.far7_type10[:5]:  # Check first 5
            tasks = event.get('Data', {}).get('Tasks', [])
            for i, task in enumerate(tasks):
                if 'BirdBathShape' in task:
                    value = task['BirdBathShape']
                    self.assertIn(value, [0, 1],
                        f"FAR7 BirdBathShape should be 0 or 1, got {value} in task {i}")

    def test_session_has_both_control_types(self):
        """A 20-minute session should have both direct (1) and inverted (0) control types"""
        far1_shapes = set()
        for event in self.far1_type10:
            tasks = event.get('Data', {}).get('Tasks', [])
            for task in tasks:
                if 'BirdBathShape' in task:
                    far1_shapes.add(task['BirdBathShape'])

        far7_shapes = set()
        for event in self.far7_type10:
            tasks = event.get('Data', {}).get('Tasks', [])
            for task in tasks:
                if 'BirdBathShape' in task:
                    far7_shapes.add(task['BirdBathShape'])

        # This is the key test - both should have BOTH control types
        self.assertEqual(far1_shapes, {0, 1},
            f"FAR1 should have both control types. Found: {far1_shapes}")
        self.assertEqual(far7_shapes, {0, 1},
            f"FAR7 should have both control types. Found: {far7_shapes}")

    def test_placement_events_exist(self):
        """Both formats should have placement events (Type 11/12)"""
        far1_placements = [e for e in self.far1_events if e.get('Type') in [11, 12]]
        far7_placements = [e for e in self.far7_events if e.get('Type') in [11, 12]]

        self.assertGreater(len(far1_placements), 0, "FAR1 should have placement events")
        self.assertGreater(len(far7_placements), 0, "FAR7 should have placement events")

        print(f"\nFAR1 placements: {len(far1_placements)}")
        print(f"FAR7 placements: {len(far7_placements)}")

    def test_movement_events_exist(self):
        """Both formats should have movement events (Type 9)"""
        far1_movements = [e for e in self.far1_events if e.get('Type') == 9]
        far7_movements = [e for e in self.far7_events if e.get('Type') == 9]

        self.assertGreater(len(far1_movements), 0, "FAR1 should have movement events")
        self.assertGreater(len(far7_movements), 0, "FAR7 should have movement events")

        print(f"\nFAR1 movements: {len(far1_movements)}")
        print(f"FAR7 movements: {len(far7_movements)}")

    def test_diagnostic_output(self):
        """Print diagnostic information about both formats"""
        print("\n" + "="*80)
        print("DIAGNOSTIC OUTPUT - FAR1 (XDF Format)")
        print("="*80)
        print(f"Total events: {len(self.far1_events)}")
        print(f"Type 10 events: {len(self.far1_type10)}")

        if self.far1_type10:
            import json
            print("\nFirst Type 10 event Data:")
            print(json.dumps(self.far1_type10[0].get('Data', {}), indent=2))

            tasks = self.far1_type10[0].get('Data', {}).get('Tasks', [])
            if tasks:
                print(f"\nFirst task from first Type 10:")
                print(json.dumps(tasks[0], indent=2))

                # Count control types
                shapes_in_first_event = [t.get('BirdBathShape') for t in tasks if 'BirdBathShape' in t]
                print(f"\nBirdBathShape values in first Type 10 event: {shapes_in_first_event}")

        print("\n" + "="*80)
        print("DIAGNOSTIC OUTPUT - FAR7 (JSONL Format)")
        print("="*80)
        print(f"Total events: {len(self.far7_events)}")
        print(f"Type 10 events: {len(self.far7_type10)}")

        if self.far7_type10:
            import json
            print("\nFirst Type 10 event Data:")
            print(json.dumps(self.far7_type10[0].get('Data', {}), indent=2))

            tasks = self.far7_type10[0].get('Data', {}).get('Tasks', [])
            if tasks:
                print(f"\nFirst task from first Type 10:")
                print(json.dumps(tasks[0], indent=2))

                # Count control types
                shapes_in_first_event = [t.get('BirdBathShape') for t in tasks if 'BirdBathShape' in t]
                print(f"\nBirdBathShape values in first Type 10 event: {shapes_in_first_event}")


if __name__ == '__main__':
    # Run with verbose output
    suite = unittest.TestLoader().loadTestsFromTestCase(TestDataFormatDifferences)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Exit with error code if tests failed
    sys.exit(0 if result.wasSuccessful() else 1)
