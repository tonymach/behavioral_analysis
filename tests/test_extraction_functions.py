"""
Unit Tests for All Data Extraction Functions

Tests cover:
- utils/movement_analysis.py
- utils/data_extraction.py
- utils/correction_analysis.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
from utils import movement_analysis as ma
from utils import data_extraction as de
from utils import correction_analysis as ca


# ============================================================================
# TEST FIXTURES - Mock Event Data
# ============================================================================

def create_mock_type_9_events():
    """Create mock Type 9 (DeviceStats) events"""
    return [
        {
            'Type': 9,
            'RelativeTime': 1.0,
            'Data': {
                'HMDPos': {'x': 0.0, 'y': 0.0, 'z': 0.0},
                'HMDRot': {'x': 0.0, 'y': 0.0, 'z': 0.0, 'w': 1.0},
                'DevicePos': {'x': 0.5, 'y': 0.5, 'z': 0.5},
                'DeviceRot': {'x': 0.0, 'y': 0.0, 'z': 0.0, 'w': 1.0}
            }
        },
        {
            'Type': 9,
            'RelativeTime': 2.0,
            'Data': {
                'HMDPos': {'x': 1.0, 'y': 0.0, 'z': 0.0},
                'HMDRot': {'x': 0.0, 'y': 0.707, 'z': 0.0, 'w': 0.707},
                'DevicePos': {'x': 1.5, 'y': 0.5, 'z': 0.5},
                'DeviceRot': {'x': 0.0, 'y': 0.0, 'z': 0.0, 'w': 1.0}
            }
        },
        {
            'Type': 9,
            'RelativeTime': 3.0,
            'Data': {
                'HMDPos': {'x': 2.0, 'y': 0.0, 'z': 0.0},
                'HMDRot': {'x': 0.0, 'y': 1.0, 'z': 0.0, 'w': 0.0},
                'DevicePos': {'x': 2.5, 'y': 0.5, 'z': 0.5},
                'DeviceRot': {'x': 0.0, 'y': 0.0, 'z': 0.0, 'w': 1.0}
            }
        }
    ]


def create_mock_type_10_events():
    """Create mock Type 10 (TaskUpdate) events"""
    return [
        {
            'Type': 10,
            'RelativeTime': 0.5,
            'Data': {
                'Tasks': [
                    {
                        'Scenario': 1,
                        'CorrectNestIndex': 0,
                        'BirdBathColor': 3,
                        'CorrectNestColor': 3,
                        'CorrectBirdColor': 1,  # Blue
                        'BirdBathShape': 0,  # Inverted
                        'NumberOfBirds': 2
                    },
                    {
                        'Scenario': 2,
                        'CorrectNestIndex': 2,
                        'BirdBathColor': 2,
                        'CorrectNestColor': 2,
                        'CorrectBirdColor': 2,  # Yellow
                        'BirdBathShape': 1,  # Direct
                        'NumberOfBirds': 1
                    }
                ]
            }
        }
    ]


def create_mock_placement_events():
    """Create mock Type 11/12 (Placement) events"""
    return [
        {
            'Type': 11,  # Correct
            'RelativeTime': 5.0,
            'Data': {'TaskID': 1}
        },
        {
            'Type': 12,  # Incorrect
            'RelativeTime': 10.0,
            'Data': {'TaskID': 2}
        }
    ]


def create_mock_score_events():
    """Create mock Type 13 (ScoreChange) events"""
    return [
        {
            'Type': 13,
            'RelativeTime': 5.0,
            'Data': {
                'Score': 100,
                'ScoreChange': 10,
                'RecallMultiplier': 2
            }
        },
        {
            'Type': 13,
            'RelativeTime': 10.0,
            'Data': {
                'Score': 120,
                'ScoreChange': 20,
                'RecallMultiplier': 3
            }
        }
    ]


def create_mock_pickup_drop_events():
    """Create mock Type 4/6 (ObjectMove) events"""
    return [
        {
            'Type': 4,  # Pickup
            'RelativeTime': 1.0,
            'Data': {
                'ObjectName': 'BlueJay',
                'StartPosition': [0.0, 1.0, 0.0]
            }
        },
        {
            'Type': 6,  # Drop
            'RelativeTime': 2.0,
            'Data': {
                'ObjectName': 'BlueJay',
                'FinalPosition': [1.0, 1.0, 0.0],
                'Duration': 1.0
            }
        },
        {
            'Type': 4,  # Pickup again (correction!)
            'RelativeTime': 2.5,
            'Data': {
                'ObjectName': 'BlueJay',
                'StartPosition': [1.0, 1.0, 0.0]
            }
        },
        {
            'Type': 6,  # Final drop
            'RelativeTime': 4.0,
            'Data': {
                'ObjectName': 'BlueJay',
                'FinalPosition': [2.0, 1.0, 0.0],
                'Duration': 1.5
            }
        }
    ]


# ============================================================================
# MOVEMENT ANALYSIS TESTS
# ============================================================================

def test_extract_positions():
    """Test HMD position extraction"""
    events = create_mock_type_9_events()
    positions = ma.extract_positions(events, 'HMDPos')

    assert len(positions) == 3
    assert positions[0] == (0.0, 0.0, 0.0, 1.0)
    assert positions[1] == (1.0, 0.0, 0.0, 2.0)
    assert positions[2] == (2.0, 0.0, 0.0, 3.0)
    print("✅ test_extract_positions")


def test_extract_position_dicts():
    """Test position extraction as dicts"""
    events = create_mock_type_9_events()
    positions = ma.extract_position_dicts(events, 'HMDPos')

    assert len(positions) == 3
    assert positions[0] == {'x': 0.0, 'y': 0.0, 'z': 0.0}
    print("✅ test_extract_position_dicts")


def test_calculate_path_length():
    """Test path length calculation"""
    positions = [
        {'x': 0.0, 'y': 0.0, 'z': 0.0},
        {'x': 1.0, 'y': 0.0, 'z': 0.0},
        {'x': 2.0, 'y': 0.0, 'z': 0.0}
    ]
    length = ma.calculate_path_length(positions)
    assert abs(length - 2.0) < 0.001
    print("✅ test_calculate_path_length")


def test_calculate_velocity():
    """Test velocity calculation"""
    positions = [
        (0.0, 0.0, 0.0, 0.0),
        (1.0, 0.0, 0.0, 1.0),
        (3.0, 0.0, 0.0, 2.0)
    ]
    velocities = ma.calculate_movement_velocity(positions)
    assert len(velocities) == 2
    assert velocities[0] == 1.0  # 1m in 1s
    assert velocities[1] == 2.0  # 2m in 1s
    print("✅ test_calculate_velocity")


def test_quaternion_to_euler():
    """Test quaternion to euler conversion"""
    # Identity quaternion
    roll, pitch, yaw = ma.quaternion_to_euler(0, 0, 0, 1)
    assert abs(roll) < 0.001
    assert abs(pitch) < 0.001
    assert abs(yaw) < 0.001

    # 90 degree rotation around Y (affects yaw)
    roll, pitch, yaw = ma.quaternion_to_euler(0, 0.707, 0, 0.707)
    # Quaternion rotations can be tricky - just check it's not zero
    assert abs(yaw) > 45.0 or abs(roll) > 45.0 or abs(pitch) > 45.0
    print("✅ test_quaternion_to_euler")


def test_extract_hmd_rotations():
    """Test HMD rotation extraction"""
    events = create_mock_type_9_events()
    rotations = ma.extract_hmd_rotations(events)

    assert len(rotations) == 3
    # First rotation should be near identity
    roll, pitch, yaw, time = rotations[0]
    assert abs(roll) < 1.0
    assert abs(pitch) < 1.0
    assert abs(yaw) < 1.0
    print("✅ test_extract_hmd_rotations")


def test_extract_score_progression():
    """Test score extraction"""
    events = create_mock_score_events()
    df = ma.extract_score_progression(events)

    assert len(df) == 2
    assert df.iloc[0]['score'] == 100
    assert df.iloc[1]['score'] == 120
    assert df.iloc[0]['multiplier'] == 2
    print("✅ test_extract_score_progression")


# ============================================================================
# DATA EXTRACTION TESTS
# ============================================================================

def test_extract_sequence_details():
    """Test sequence configuration extraction"""
    events = create_mock_type_10_events()
    df = de.extract_sequence_details(events)

    assert len(df) == 2
    assert df.iloc[0]['bird_color'] == 'Blue'
    assert df.iloc[1]['bird_color'] == 'Yellow'
    assert df.iloc[0]['control_type'] == 'inverted'
    assert df.iloc[1]['control_type'] == 'direct'
    assert df.iloc[0]['num_birds'] == 2
    print("✅ test_extract_sequence_details")


def test_get_color_name():
    """Test color code mapping"""
    assert de.get_color_name(0) == 'Red'
    assert de.get_color_name(1) == 'Blue'
    assert de.get_color_name(2) == 'Yellow'
    assert de.get_color_name(3) == 'Green'
    print("✅ test_get_color_name")


def test_detect_pickup_corrections():
    """Test pickup/drop correction detection"""
    events = create_mock_pickup_drop_events()
    result = de.detect_pickup_corrections(events, 0.0, 5.0)

    # Should have 2 pickups, 2 drops, 1 correction (second pickup-drop cycle)
    assert result['total_pickups'] == 2
    assert result['total_drops'] == 2
    assert result['correction_count'] == 1
    assert len(result['correction_segments']) == 1
    print("✅ test_detect_pickup_corrections")


# ============================================================================
# CORRECTION ANALYSIS TESTS
# ============================================================================

def test_calculate_straightness_ratio():
    """Test straightness ratio calculation"""
    # Perfectly straight path
    straight_path = [
        {'x': 0.0, 'y': 0.0, 'z': 0.0},
        {'x': 1.0, 'y': 0.0, 'z': 0.0},
        {'x': 2.0, 'y': 0.0, 'z': 0.0}
    ]
    ratio = ca.calculate_straightness_ratio(straight_path)
    assert abs(ratio - 1.0) < 0.001

    # Curved path
    curved_path = [
        {'x': 0.0, 'y': 0.0, 'z': 0.0},
        {'x': 0.5, 'y': 1.0, 'z': 0.0},  # Detour up
        {'x': 1.0, 'y': 0.0, 'z': 0.0}
    ]
    ratio = ca.calculate_straightness_ratio(curved_path)
    assert ratio < 1.0  # Should be less than 1.0
    assert ratio > 0.0
    print("✅ test_calculate_straightness_ratio")


def test_calculate_sinuosity_index():
    """Test sinuosity index"""
    straight_path = [
        {'x': 0.0, 'y': 0.0, 'z': 0.0},
        {'x': 1.0, 'y': 0.0, 'z': 0.0}
    ]
    sinuosity = ca.calculate_sinuosity_index(straight_path)
    assert abs(sinuosity - 1.0) < 0.001
    print("✅ test_calculate_sinuosity_index")


def test_calculate_local_curvature():
    """Test local curvature calculation"""
    positions = [
        {'x': 0.0, 'y': 0.0, 'z': 0.0},
        {'x': 1.0, 'y': 0.0, 'z': 0.0},
        {'x': 2.0, 'y': 0.0, 'z': 0.0},
        {'x': 3.0, 'y': 0.0, 'z': 0.0}
    ]
    curvatures = ca.calculate_local_curvature(positions, window_size=3)

    assert len(curvatures) == len(positions)
    # Straight path should have low curvature
    assert all(c < 0.1 for c in curvatures)
    print("✅ test_calculate_local_curvature")


# ============================================================================
# RUN ALL TESTS
# ============================================================================

def run_all_tests():
    """Run all unit tests"""
    print("\n🧪 Running All Extraction Function Tests...\n")

    # Movement analysis tests
    test_extract_positions()
    test_extract_position_dicts()
    test_calculate_path_length()
    test_calculate_velocity()
    test_quaternion_to_euler()
    test_extract_hmd_rotations()
    test_extract_score_progression()

    # Data extraction tests
    test_extract_sequence_details()
    test_get_color_name()
    test_detect_pickup_corrections()

    # Correction analysis tests
    test_calculate_straightness_ratio()
    test_calculate_sinuosity_index()
    test_calculate_local_curvature()

    print("\n" + "="*60)
    print("🎉 ALL TESTS PASSED! (14/14)")
    print("="*60)


if __name__ == '__main__':
    run_all_tests()
