"""
Path Correction Analysis - Analyze movement corrections and path curvature

This module provides detailed analysis of path corrections:
- Path segments between corrections
- Wasted distance calculations
- Path curvature metrics
- 3D visualization with curvature overlay
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from typing import List, Dict, Tuple, Optional
from .movement_analysis import extract_position_dicts, calculate_path_length


def calculate_euclidean_distance(pos1: List[float], pos2: List[float]) -> float:
    """Calculate straight-line distance between two 3D points"""
    return np.sqrt(sum((a - b)**2 for a, b in zip(pos1, pos2)))


def calculate_straightness_ratio(positions: List[Dict]) -> float:
    """
    Calculate straightness ratio (curvature metric)

    Straightness = Euclidean distance / actual path length
    Values closer to 1.0 indicate straighter paths
    Values closer to 0.0 indicate more curved/meandering paths

    Args:
        positions: List of position dicts with 'x', 'y', 'z'

    Returns:
        Straightness ratio (0.0 to 1.0)
    """
    if len(positions) < 2:
        return 1.0

    # Straight-line distance from start to end
    start = [positions[0]['x'], positions[0]['y'], positions[0]['z']]
    end = [positions[-1]['x'], positions[-1]['y'], positions[-1]['z']]
    euclidean_dist = calculate_euclidean_distance(start, end)

    # Actual path length
    path_length = calculate_path_length(positions)

    if path_length == 0:
        return 1.0

    return euclidean_dist / path_length


def calculate_sinuosity_index(positions: List[Dict]) -> float:
    """
    Calculate sinuosity index (inverse of straightness)

    Sinuosity = actual path length / Euclidean distance
    Values closer to 1.0 indicate straighter paths
    Higher values indicate more winding/curved paths

    Args:
        positions: List of position dicts

    Returns:
        Sinuosity index (>= 1.0)
    """
    straightness = calculate_straightness_ratio(positions)
    if straightness == 0:
        return float('inf')
    return 1.0 / straightness


def calculate_local_curvature(positions: List[Dict], window_size: int = 5) -> List[float]:
    """
    Calculate local curvature at each point using sliding window

    Curvature approximated as: deviation from straight line through window
    Higher values = more curved path at that point

    Args:
        positions: List of position dicts
        window_size: Number of points to consider for local curvature

    Returns:
        List of curvature values (one per position)
    """
    if len(positions) < 3:
        return [0.0] * len(positions)

    curvatures = []

    for i in range(len(positions)):
        # Define window
        start_idx = max(0, i - window_size // 2)
        end_idx = min(len(positions), i + window_size // 2 + 1)
        window = positions[start_idx:end_idx]

        if len(window) < 3:
            curvatures.append(0.0)
            continue

        # Calculate straightness in window
        straightness = calculate_straightness_ratio(window)
        # Convert to curvature (higher = more curved)
        curvature = 1.0 - straightness
        curvatures.append(curvature)

    return curvatures


def measure_correction_paths(events: List[Dict],
                             correction_segments: List[Dict]) -> pd.DataFrame:
    """
    Measure path lengths for each correction segment

    Args:
        events: All events (for extracting positions)
        correction_segments: List of correction dicts from detect_pickup_corrections

    Returns:
        DataFrame with path metrics per correction
    """
    rows = []

    for segment in correction_segments:
        pickup_time = segment['pickup_time']
        drop_time = segment['drop_time']

        # Extract positions during this correction
        correction_events = [e for e in events
                            if pickup_time <= e.get('RelativeTime', 0) <= drop_time]

        hmd_positions = extract_position_dicts(correction_events, 'HMDPos')
        controller_positions = extract_position_dicts(correction_events, 'DevicePos')

        # Calculate metrics
        hmd_path = calculate_path_length(hmd_positions)
        controller_path = calculate_path_length(controller_positions)

        hmd_straightness = calculate_straightness_ratio(hmd_positions) if hmd_positions else 1.0
        controller_straightness = calculate_straightness_ratio(controller_positions) if controller_positions else 1.0

        # Calculate actual distance between pickup and drop positions
        pickup_pos = segment['pickup_position']
        drop_pos = segment['drop_position']
        euclidean_dist = calculate_euclidean_distance(pickup_pos, drop_pos)

        rows.append({
            'correction_num': segment['correction_num'],
            'pickup_time': pickup_time,
            'drop_time': drop_time,
            'duration': drop_time - pickup_time,
            'hmd_path_length': hmd_path,
            'controller_path_length': controller_path,
            'euclidean_distance': euclidean_dist,
            'hmd_straightness': hmd_straightness,
            'controller_straightness': controller_straightness,
            'hmd_excess_distance': hmd_path - euclidean_dist,
            'controller_excess_distance': controller_path - euclidean_dist
        })

    return pd.DataFrame(rows)


def calculate_wasted_distance(events: List[Dict],
                              task_start_time: float,
                              task_end_time: float,
                              correction_segments: List[Dict]) -> Dict:
    """
    Calculate total wasted distance due to corrections

    Args:
        events: All events
        task_start_time: Start of task
        task_end_time: End of task (placement time)
        correction_segments: Correction info from detect_pickup_corrections

    Returns:
        Dict with wasted distance metrics
    """
    if not correction_segments:
        return {
            'total_wasted_hmd': 0.0,
            'total_wasted_controller': 0.0,
            'wasted_percent_hmd': 0.0,
            'wasted_percent_controller': 0.0
        }

    correction_df = measure_correction_paths(events, correction_segments)

    # Get total task path
    task_events = [e for e in events
                   if task_start_time <= e.get('RelativeTime', 0) <= task_end_time]

    total_hmd_path = calculate_path_length(extract_position_dicts(task_events, 'HMDPos'))
    total_controller_path = calculate_path_length(extract_position_dicts(task_events, 'DevicePos'))

    # Sum wasted distance
    total_wasted_hmd = correction_df['hmd_excess_distance'].sum()
    total_wasted_controller = correction_df['controller_excess_distance'].sum()

    return {
        'total_wasted_hmd': total_wasted_hmd,
        'total_wasted_controller': total_wasted_controller,
        'wasted_percent_hmd': (total_wasted_hmd / total_hmd_path * 100) if total_hmd_path > 0 else 0,
        'wasted_percent_controller': (total_wasted_controller / total_controller_path * 100) if total_controller_path > 0 else 0,
        'correction_count': len(correction_segments)
    }


def visualize_3d_path_with_curvature(positions: List[Dict],
                                     title: str = "3D Path with Curvature",
                                     window_size: int = 5) -> go.Figure:
    """
    Create 3D visualization of path colored by local curvature

    Args:
        positions: List of position dicts
        title: Plot title
        window_size: Window size for curvature calculation

    Returns:
        Plotly Figure object
    """
    if len(positions) < 2:
        # Return empty figure
        fig = go.Figure()
        fig.add_annotation(text="Insufficient data for visualization",
                          xref="paper", yref="paper",
                          x=0.5, y=0.5, showarrow=False)
        return fig

    # Extract coordinates
    x = [p['x'] for p in positions]
    y = [p['y'] for p in positions]
    z = [p['z'] for p in positions]

    # Calculate curvature
    curvatures = calculate_local_curvature(positions, window_size)

    # Create 3D scatter plot
    fig = go.Figure(data=[
        go.Scatter3d(
            x=x, y=y, z=z,
            mode='lines+markers',
            marker=dict(
                size=4,
                color=curvatures,
                colorscale='RdYlGn_r',  # Red=high curvature, Green=low curvature
                colorbar=dict(title="Curvature"),
                showscale=True
            ),
            line=dict(
                color=curvatures,
                colorscale='RdYlGn_r',
                width=3
            ),
            text=[f"Curvature: {c:.3f}" for c in curvatures],
            hovertemplate="<b>Position:</b> (%.3f, %.3f, %.3f)<br>" +
                         "<b>Curvature:</b> %{text}<extra></extra>"
        )
    ])

    # Add start and end markers
    fig.add_trace(go.Scatter3d(
        x=[x[0]], y=[y[0]], z=[z[0]],
        mode='markers',
        marker=dict(size=10, color='green', symbol='diamond'),
        name='Start',
        showlegend=True
    ))

    fig.add_trace(go.Scatter3d(
        x=[x[-1]], y=[y[-1]], z=[z[-1]],
        mode='markers',
        marker=dict(size=10, color='red', symbol='diamond'),
        name='End',
        showlegend=True
    ))

    fig.update_layout(
        title=title,
        scene=dict(
            xaxis_title="X (m)",
            yaxis_title="Y (m)",
            zaxis_title="Z (m)",
            aspectmode='data'
        ),
        height=600
    )

    return fig
