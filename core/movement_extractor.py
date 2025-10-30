"""
Movement Metrics Extractor

Extracts head movement metrics from intervention sessions to control for
movement-related hemodynamic confounds in fNIRS analysis.

Movement volume (distance traveled, velocity magnitude) can drive scalp
blood flow changes that appear as fNIRS activation but reflect systemic
hemodynamics rather than brain activity.

Author: Claude (Anthropic)
Date: 2025-10-08
"""

from pathlib import Path
from typing import Dict, Optional
import numpy as np
import pyxdf


class MovementExtractor:
    """
    Extract movement metrics from XDF intervention sessions
    """

    def __init__(self, base_path: str = '/Users/anthonymachula/Documents/Flight/FAR_Organized'):
        """
        Initialize extractor

        Args:
            base_path: Path to FAR_Organized directory
        """
        self.base_path = Path(base_path)

    def extract_movement_metrics(self, participant: str, session: str) -> Optional[Dict]:
        """
        Extract comprehensive movement metrics from intervention session

        Args:
            participant: Participant ID (e.g., 'FAR1')
            session: 'intervention_01' or 'intervention_final'

        Returns:
            Dictionary with movement metrics:
                - total_distance: Total head translation (meters)
                - mean_velocity: Average head velocity (m/s)
                - std_velocity: Variability in head velocity
                - max_velocity: Peak head velocity
                - total_rotation: Total head rotation (degrees)
                - mean_angular_velocity: Average angular velocity (deg/s)
                - position_variance: Spatial variance (postural sway proxy)
                - movement_volume: Combined translation + rotation metric
                - duration: Session duration (seconds)
        """
        xdf_path = self.base_path / participant / f"{session}.xdf"

        if not xdf_path.exists():
            return None

        try:
            data, _ = pyxdf.load_xdf(str(xdf_path), verbose=False)

            # Find Unity Continuous stream (contains HMD position/velocity)
            continuous_stream = None
            for stream in data:
                if 'Continuous' in stream['info']['name'][0] and 'Unity' in stream['info']['name'][0]:
                    continuous_stream = stream
                    break

            if not continuous_stream:
                return None

            # Extract HMD position and calculate velocity
            timestamps = continuous_stream['time_stamps']
            time_series = continuous_stream['time_series']

            # HMD position is typically first 3 columns
            if time_series.shape[1] < 3:
                return None

            hmd_positions = time_series[:, :3]  # x, y, z
            dt = np.diff(timestamps)

            # Calculate instantaneous velocity
            position_diff = np.diff(hmd_positions, axis=0)
            velocities = position_diff / dt[:, np.newaxis]  # m/s per axis
            velocity_magnitudes = np.linalg.norm(velocities, axis=1)  # scalar speed

            # Calculate total distance traveled
            segment_distances = np.linalg.norm(position_diff, axis=1)
            total_distance = np.sum(segment_distances)

            # Calculate rotation metrics (if rotation data available)
            # Columns 3-6 are typically HMD rotation quaternion
            total_rotation = 0.0
            mean_angular_velocity = 0.0

            if time_series.shape[1] >= 7:  # Has rotation data
                hmd_rotations = time_series[:, 3:7]  # quaternions (x, y, z, w)

                # Calculate angular distance between consecutive quaternions
                angular_distances = []
                for i in range(len(hmd_rotations) - 1):
                    q1 = hmd_rotations[i]
                    q2 = hmd_rotations[i + 1]

                    # Quaternion angular distance: 2 * arccos(|dot(q1, q2)|)
                    dot_product = np.abs(np.dot(q1, q2))
                    dot_product = np.clip(dot_product, -1.0, 1.0)  # Numerical stability
                    angular_dist = 2 * np.arccos(dot_product)  # radians
                    angular_distances.append(angular_dist)

                angular_distances = np.array(angular_distances)
                total_rotation = np.sum(angular_distances) * (180 / np.pi)  # degrees

                # Angular velocity
                angular_velocities = angular_distances / dt  # rad/s
                mean_angular_velocity = np.mean(angular_velocities) * (180 / np.pi)  # deg/s

            # Position variance (proxy for postural sway)
            position_variance = np.var(hmd_positions, axis=0)  # variance per axis
            total_position_variance = np.sum(position_variance)

            # Session duration
            duration = timestamps[-1] - timestamps[0]

            # Combined movement volume metric
            # Normalize rotation to similar scale as translation (arbitrary weighting)
            movement_volume = total_distance + (total_rotation / 360.0)  # meters + rotations

            return {
                'participant': participant,
                'session': session,
                'total_distance': float(total_distance),
                'mean_velocity': float(np.mean(velocity_magnitudes)),
                'std_velocity': float(np.std(velocity_magnitudes)),
                'max_velocity': float(np.max(velocity_magnitudes)),
                'median_velocity': float(np.median(velocity_magnitudes)),
                'total_rotation': float(total_rotation),
                'mean_angular_velocity': float(mean_angular_velocity),
                'position_variance': float(total_position_variance),
                'position_variance_x': float(position_variance[0]),
                'position_variance_y': float(position_variance[1]),
                'position_variance_z': float(position_variance[2]),
                'movement_volume': float(movement_volume),
                'duration': float(duration),
                'n_samples': len(timestamps),
                'error': None
            }

        except Exception as e:
            return {
                'participant': participant,
                'session': session,
                'error': str(e)
            }

    def compare_pre_post_movement(self, participant: str) -> Dict:
        """
        Compare movement between intervention_01 (PRE) and intervention_final (POST)

        Args:
            participant: Participant ID

        Returns:
            Dictionary with PRE/POST movement comparison
        """
        pre = self.extract_movement_metrics(participant, 'intervention_01')
        post = self.extract_movement_metrics(participant, 'intervention_final')

        if pre is None or post is None:
            return {
                'participant': participant,
                'error': 'Missing PRE or POST movement data',
                'pre': pre,
                'post': post
            }

        if pre.get('error') or post.get('error'):
            return {
                'participant': participant,
                'error': f"PRE error: {pre.get('error')}, POST error: {post.get('error')}",
                'pre': pre,
                'post': post
            }

        # Calculate changes (POST - PRE)
        changes = {
            'total_distance_change': post['total_distance'] - pre['total_distance'],
            'mean_velocity_change': post['mean_velocity'] - pre['mean_velocity'],
            'max_velocity_change': post['max_velocity'] - pre['max_velocity'],
            'total_rotation_change': post['total_rotation'] - pre['total_rotation'],
            'movement_volume_change': post['movement_volume'] - pre['movement_volume'],
            'position_variance_change': post['position_variance'] - pre['position_variance'],
        }

        return {
            'participant': participant,
            'pre': pre,
            'post': post,
            'changes': changes,
            'error': None
        }
