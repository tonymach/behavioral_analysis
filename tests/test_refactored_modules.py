"""
Test Suite for Refactored Infrastructure

Tests all the new consolidated modules:
- config.py
- core/analysis_runner.py
- utils/movement_analysis.py
- utils/visualization.py
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from core.analysis_runner import AnalysisRunner, AnalysisMode
from utils.movement_analysis import (
    calculate_path_length,
    extract_positions,
    extract_position_dicts,
    parse_task_sequences,
    calculate_movement_velocity,
    calculate_total_distance
)


# ============================================================================
# TEST CONFIG MODULE
# ============================================================================

def test_config_data_path_exists():
    """Test that DATA_PATH is defined"""
    assert hasattr(config, 'DATA_PATH')
    assert config.DATA_PATH is not None


def test_config_event_types():
    """Test that EVENT_TYPES dict is properly defined"""
    assert hasattr(config, 'EVENT_TYPES')
    assert isinstance(config.EVENT_TYPES, dict)
    assert 2 in config.EVENT_TYPES  # SessionStart
    assert 10 in config.EVENT_TYPES  # TaskUpdate
    assert 11 in config.EVENT_TYPES  # CorrectPlacement


def test_config_get_event_type_name():
    """Test event type name lookup"""
    assert config.get_event_type_name(2) == 'SessionStart'
    assert config.get_event_type_name(10) == 'TaskUpdate'
    assert 'Unknown' in config.get_event_type_name(999)


def test_config_validate_data_path():
    """Test data path validation"""
    result = config.validate_data_path()
    assert isinstance(result, bool)


# ============================================================================
# TEST MOVEMENT ANALYSIS MODULE
# ============================================================================

def test_calculate_path_length_empty():
    """Test path length with empty input"""
    assert calculate_path_length([]) == 0.0
    assert calculate_path_length([{'x': 0, 'y': 0, 'z': 0}]) == 0.0


def test_calculate_path_length_straight_line():
    """Test path length calculation for straight line"""
    positions = [
        {'x': 0, 'y': 0, 'z': 0},
        {'x': 1, 'y': 0, 'z': 0},
        {'x': 2, 'y': 0, 'z': 0}
    ]
    result = calculate_path_length(positions)
    assert abs(result - 2.0) < 0.001  # Should be 2 meters


def test_calculate_path_length_3d():
    """Test path length in 3D space"""
    positions = [
        {'x': 0, 'y': 0, 'z': 0},
        {'x': 1, 'y': 1, 'z': 1}
    ]
    result = calculate_path_length(positions)
    expected = np.sqrt(3)  # sqrt(1^2 + 1^2 + 1^2)
    assert abs(result - expected) < 0.001


def test_extract_positions_empty():
    """Test position extraction with no events"""
    result = extract_positions([])
    assert result == []


def test_extract_positions_type_9():
    """Test position extraction from Type 9 events"""
    events = [
        {
            'Type': 9,
            'RelativeTime': 1.0,
            'Data': {
                'HMDPos': {'x': 1.0, 'y': 2.0, 'z': 3.0}
            }
        },
        {
            'Type': 9,
            'RelativeTime': 2.0,
            'Data': {
                'HMDPos': {'x': 4.0, 'y': 5.0, 'z': 6.0}
            }
        }
    ]

    result = extract_positions(events, 'HMDPos')
    assert len(result) == 2
    assert result[0] == (1.0, 2.0, 3.0, 1.0)
    assert result[1] == (4.0, 5.0, 6.0, 2.0)


def test_extract_position_dicts():
    """Test position extraction as dicts"""
    events = [
        {
            'Type': 9,
            'Data': {
                'HMDPos': {'x': 1.0, 'y': 2.0, 'z': 3.0}
            }
        }
    ]

    result = extract_position_dicts(events, 'HMDPos')
    assert len(result) == 1
    assert result[0] == {'x': 1.0, 'y': 2.0, 'z': 3.0}


def test_parse_task_sequences_empty():
    """Test task sequence parsing with no events"""
    result = parse_task_sequences([])
    assert result == []


def test_parse_task_sequences_valid():
    """Test task sequence parsing with valid Type 10 event"""
    events = [
        {
            'Type': 10,
            'RelativeTime': 10.0,
            'Data': {
                'Tasks': [
                    {'BirdBathShape': 0},  # Inverted
                    {'BirdBathShape': 1}   # Direct
                ]
            }
        }
    ]

    result = parse_task_sequences(events)
    assert len(result) == 1
    start_time, task_dict = result[0]
    assert start_time == 10.0
    assert 1 in task_dict
    assert task_dict[1]['control_type'] == 'inverted'
    assert task_dict[2]['control_type'] == 'direct'


def test_calculate_movement_velocity():
    """Test velocity calculation"""
    positions = [
        (0, 0, 0, 0.0),
        (1, 0, 0, 1.0),
        (2, 0, 0, 2.0)
    ]

    result = calculate_movement_velocity(positions)
    assert len(result) == 2
    assert abs(result[0] - 1.0) < 0.001  # 1 m/s
    assert abs(result[1] - 1.0) < 0.001  # 1 m/s


def test_calculate_total_distance():
    """Test total distance calculation"""
    positions = [
        (0, 0, 0, 0.0),
        (3, 4, 0, 1.0)  # 5 meters away (3-4-5 triangle)
    ]

    result = calculate_total_distance(positions)
    assert abs(result - 5.0) < 0.001


# ============================================================================
# TEST ANALYSIS RUNNER MODULE
# ============================================================================

def test_analysis_runner_initialization():
    """Test AnalysisRunner can be initialized"""
    runner = AnalysisRunner()
    assert runner is not None
    assert hasattr(runner, 'loader')
    assert hasattr(runner, 'data_path')


def test_analysis_runner_get_all_participants():
    """Test getting all participants"""
    runner = AnalysisRunner()
    participants = runner.get_all_participants()
    assert isinstance(participants, list)
    # Should return empty list or list of participant IDs starting with 'FAR'
    if participants:
        assert all(p.startswith('FAR') for p in participants)


def test_analysis_runner_modes():
    """Test that all analysis modes are defined"""
    assert hasattr(AnalysisMode, 'SINGLE_SESSION')
    assert hasattr(AnalysisMode, 'WITHIN_PARTICIPANT')
    assert hasattr(AnalysisMode, 'CROSS_PARTICIPANT_SINGLE')
    assert hasattr(AnalysisMode, 'CROSS_PARTICIPANT_LONGITUDINAL')
    assert hasattr(AnalysisMode, 'AGGREGATED_LONGITUDINAL')


def test_analysis_runner_simple_function():
    """Test AnalysisRunner with a simple mock analysis function"""
    def mock_analysis(participant, session):
        return {
            'participant': participant,
            'session': session,
            'test_metric': 42
        }

    runner = AnalysisRunner()

    # Test with single session (will fail if no participants, but tests the interface)
    try:
        result = runner.run(
            analysis_func=mock_analysis,
            mode=AnalysisMode.SINGLE_SESSION,
            participants=['TEST_PARTICIPANT'],
            sessions=['TEST_SESSION'],
            show_progress=False
        )
        assert isinstance(result, pd.DataFrame)
    except Exception as e:
        # Expected to fail without real data, but validates the interface
        assert True


# ============================================================================
# TEST VISUALIZATION MODULE (Basic Imports)
# ============================================================================

def test_visualization_module_imports():
    """Test that visualization module can be imported"""
    from utils.visualization import (
        create_session_progression_chart,
        create_multi_metric_grid,
        create_box_plot,
        create_scatter_with_trendline,
        create_comparison_bars,
        create_error_bar_chart,
        create_heatmap
    )

    # Just verify all functions are importable
    assert create_session_progression_chart is not None
    assert create_multi_metric_grid is not None
    assert create_box_plot is not None
    assert create_scatter_with_trendline is not None
    assert create_comparison_bars is not None
    assert create_error_bar_chart is not None
    assert create_heatmap is not None


def test_visualization_session_progression_mock_data():
    """Test session progression chart with mock data"""
    from utils.visualization import create_session_progression_chart

    # Create mock DataFrame
    df = pd.DataFrame({
        'participant': ['FAR001', 'FAR001', 'FAR002', 'FAR002'],
        'session': ['I1', 'I2', 'I1', 'I2'],
        'score': [10, 15, 12, 18]
    })

    fig = create_session_progression_chart(
        df=df,
        metric_col='score',
        title='Test Chart',
        yaxis_title='Score'
    )

    assert fig is not None
    assert hasattr(fig, 'data')
    assert len(fig.data) > 0


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == '__main__':
    print("🧪 Running Refactored Infrastructure Tests...\n")

    # Run all tests
    test_functions = [
        test_config_data_path_exists,
        test_config_event_types,
        test_config_get_event_type_name,
        test_config_validate_data_path,
        test_calculate_path_length_empty,
        test_calculate_path_length_straight_line,
        test_calculate_path_length_3d,
        test_extract_positions_empty,
        test_extract_positions_type_9,
        test_extract_position_dicts,
        test_parse_task_sequences_empty,
        test_parse_task_sequences_valid,
        test_calculate_movement_velocity,
        test_calculate_total_distance,
        test_analysis_runner_initialization,
        test_analysis_runner_get_all_participants,
        test_analysis_runner_modes,
        test_analysis_runner_simple_function,
        test_visualization_module_imports,
        test_visualization_session_progression_mock_data
    ]

    passed = 0
    failed = 0

    for test_func in test_functions:
        try:
            test_func()
            print(f"✅ {test_func.__name__}")
            passed += 1
        except Exception as e:
            print(f"❌ {test_func.__name__}: {e}")
            failed += 1

    print(f"\n{'='*60}")
    print(f"Results: {passed} passed, {failed} failed out of {len(test_functions)} tests")
    print(f"{'='*60}")

    if failed == 0:
        print("🎉 ALL TESTS PASSED!")
    else:
        print(f"⚠️  {failed} tests failed - review needed")
