"""
Task Configuration Tests
Tests for verifying control types and bird spawn extraction
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import TestCase
from config.event_types import EventType


class TaskConfigurationTests(TestCase):
    """Test task configuration extraction (control types, birds)"""

    def __init__(self):
        super().__init__("Task Configuration")

    def run(self):
        """Run all task configuration tests"""
        self.test_control_type_detection()
        self.test_bath_shape_mapping()
        self.test_bird_configuration()
        self.test_bird_count_distribution()
        self.test_control_switching()
        self.test_station_task_mapping()
        return self.results

    def test_control_type_detection(self):
        """Verify control type extracted for each completion"""
        test_name = "Control Type Detection"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        missing_control = 0
        invalid_control = 0
        total_completions = 0

        for sequence in self.sequences:
            for completion in sequence.completions:
                total_completions += 1

                if not completion.bird_spawn:
                    missing_control += 1
                    continue

                control = completion.bird_spawn.control_type
                if control not in ['direct', 'inverted']:
                    invalid_control += 1

        if missing_control > 0:
            self.results.add_fail(
                test_name,
                f"{missing_control}/{total_completions} completions missing bird spawn data",
                {
                    'missing': missing_control,
                    'invalid': invalid_control,
                    'total': total_completions
                }
            )
        elif invalid_control > 0:
            self.results.add_fail(
                test_name,
                f"{invalid_control} completions with invalid control type",
                {'invalid': invalid_control}
            )
        else:
            self.results.add_pass(
                test_name,
                f"All {total_completions} completions have valid control types"
            )

    def test_bath_shape_mapping(self):
        """Verify bath shape correctly maps to control type"""
        test_name = "Bath Shape → Control Mapping"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        mapping_errors = []
        mappings_verified = 0

        for seq_idx, sequence in enumerate(self.sequences):
            for comp_idx, completion in enumerate(sequence.completions):
                if not completion.bird_spawn:
                    continue

                spawn = completion.bird_spawn
                expected_control = 'direct' if spawn.bath_shape == 'circle' else 'inverted'

                if spawn.control_type != expected_control:
                    mapping_errors.append({
                        'sequence': seq_idx,
                        'completion': comp_idx,
                        'bath_shape': spawn.bath_shape,
                        'expected': expected_control,
                        'actual': spawn.control_type
                    })
                else:
                    mappings_verified += 1

        if mapping_errors:
            self.results.add_fail(
                test_name,
                f"{len(mapping_errors)} mapping errors",
                {'errors': mapping_errors[:3]}
            )
        elif mappings_verified > 0:
            self.results.add_pass(
                test_name,
                f"Verified {mappings_verified} bath shape mappings"
            )
        else:
            self.results.add_skip(test_name, "No bird spawn data to verify")

    def test_bird_configuration(self):
        """Verify bird configuration data completeness"""
        test_name = "Bird Configuration Data"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        config_issues = []
        valid_configs = 0

        for seq_idx, sequence in enumerate(self.sequences):
            for comp_idx, completion in enumerate(sequence.completions):
                if not completion.bird_spawn:
                    continue

                spawn = completion.bird_spawn
                issues = []

                # Check bird count
                if spawn.bird_count < 1 or spawn.bird_count > 3:
                    issues.append(f"Invalid count: {spawn.bird_count}")

                # Check bird colors
                if not spawn.bird_colors:
                    issues.append("Missing bird colors")
                elif len(spawn.bird_colors) != spawn.bird_count:
                    issues.append(f"Color count mismatch: {len(spawn.bird_colors)} colors, {spawn.bird_count} birds")

                # Multi-bird scenarios need bath color
                if spawn.bird_count > 1 and not spawn.bath_color:
                    issues.append("Multi-bird missing bath color")

                if issues:
                    config_issues.append({
                        'sequence': seq_idx,
                        'completion': comp_idx,
                        'issues': issues
                    })
                else:
                    valid_configs += 1

        if config_issues:
            self.results.add_warning(
                test_name,
                f"{len(config_issues)} configuration issues",
                {'issues': config_issues[:3]}
            )
        elif valid_configs > 0:
            self.results.add_pass(
                test_name,
                f"All {valid_configs} configurations valid"
            )
        else:
            self.results.add_skip(test_name, "No bird configurations found")

    def test_bird_count_distribution(self):
        """Analyze distribution of bird counts (1, 2, or 3)"""
        test_name = "Bird Count Distribution"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        bird_counts = {1: 0, 2: 0, 3: 0}
        invalid_counts = []

        for sequence in self.sequences:
            for completion in sequence.completions:
                if completion.bird_spawn:
                    count = completion.bird_spawn.bird_count
                    if count in bird_counts:
                        bird_counts[count] += 1
                    else:
                        invalid_counts.append(count)

        total = sum(bird_counts.values())
        if total == 0:
            self.results.add_skip(test_name, "No bird count data")
            return

        if invalid_counts:
            self.results.add_fail(
                test_name,
                f"Invalid bird counts found: {set(invalid_counts)}",
                {'invalid': invalid_counts}
            )
        else:
            self.results.add_pass(
                test_name,
                f"Bird distribution: 1={bird_counts[1]}, 2={bird_counts[2]}, 3={bird_counts[3]}",
                {
                    'distribution': bird_counts,
                    'percentages': {
                        k: f"{v/total*100:.1f}%" for k, v in bird_counts.items()
                    }
                }
            )

    def test_control_switching(self):
        """Test control type switching patterns"""
        test_name = "Control Type Switching"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        switch_count = 0
        no_switch_count = 0
        switch_patterns = []

        for sequence in self.sequences:
            prev_control = None
            sequence_switches = []

            for completion in sequence.completions:
                if completion.bird_spawn:
                    current_control = completion.bird_spawn.control_type

                    if prev_control:
                        if current_control != prev_control:
                            switch_count += 1
                            sequence_switches.append({
                                'from': prev_control,
                                'to': current_control,
                                'position': completion.sequence_position
                            })
                        else:
                            no_switch_count += 1

                    prev_control = current_control

            if sequence_switches:
                switch_patterns.append({
                    'sequence': sequence.sequence_id,
                    'switches': len(sequence_switches)
                })

        total_transitions = switch_count + no_switch_count
        if total_transitions > 0:
            switch_rate = switch_count / total_transitions
            self.results.add_pass(
                test_name,
                f"Control switch rate: {switch_rate:.2%}",
                {
                    'switches': switch_count,
                    'no_switches': no_switch_count,
                    'rate': switch_rate,
                    'patterns': switch_patterns[:3]
                }
            )
        else:
            self.results.add_skip(test_name, "No control transitions found")

    def test_station_task_mapping(self):
        """Verify station IDs map correctly to sequence positions"""
        test_name = "Station-Task Mapping"

        if not self.sequences:
            self.results.add_skip(test_name, "No sequences available")
            return

        mapping_issues = []
        mappings_verified = 0

        for seq_idx, sequence in enumerate(self.sequences):
            for completion in sequence.completions:
                # Expected: station_id should match digit at sequence_position
                if completion.sequence_position > 0 and completion.sequence_position <= 6:
                    expected_station = sequence.digits[completion.sequence_position - 1]

                    if completion.station_id != expected_station:
                        mapping_issues.append({
                            'sequence': seq_idx,
                            'position': completion.sequence_position,
                            'expected_station': expected_station,
                            'actual_station': completion.station_id
                        })
                    else:
                        mappings_verified += 1

        if mapping_issues:
            self.results.add_fail(
                test_name,
                f"{len(mapping_issues)} station mapping errors",
                {'issues': mapping_issues[:3]}
            )
        elif mappings_verified > 0:
            self.results.add_pass(
                test_name,
                f"Verified {mappings_verified} station mappings"
            )
        else:
            self.results.add_skip(test_name, "No mappings to verify")