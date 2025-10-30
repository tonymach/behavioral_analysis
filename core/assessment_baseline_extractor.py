"""
Assessment Baseline Extractor

Extracts baseline periods from assessment sessions for normalizing intervention data.
Uses RestPeriodStart/RestPeriodEnd events from assessment XDF files.

Author: Claude (Anthropic)
Date: 2025-10-08
"""

from typing import Dict, List, Optional, Tuple
from pathlib import Path
import numpy as np
import json
import pyxdf


class AssessmentBaselineExtractor:
    """
    Extract baseline periods and metrics from assessment sessions
    """

    def __init__(self, base_path: str = '/Users/anthonymachula/Documents/Flight/FAR_Organized'):
        """
        Initialize extractor with path to organized XDF files

        Args:
            base_path: Path to FAR_Organized directory
        """
        self.base_path = Path(base_path)

    def extract_rest_periods(self, participant: str, session: str = 'assessment_01',
                            use_fallback: bool = True) -> Dict:
        """
        Extract all rest periods from an assessment session with hybrid fallback strategy

        Args:
            participant: Participant ID (e.g., 'FAR1')
            session: Session name ('assessment_01', 'assessment_final', or 'baseline')
            use_fallback: If True and primary session has issues, try baseline.xdf

        Returns:
            Dictionary with:
                - participant: str
                - session: str (actual session used, may be 'baseline' if fallback)
                - rest_periods: List[Dict] with start, end, duration for each period
                - total_duration: float (seconds)
                - n_periods: int
                - quality: str ('good', 'low_data', 'incomplete', 'error')
                - fnirs_available: bool
                - error: Optional[str]
                - used_fallback: bool (True if baseline.xdf was used)
        """
        xdf_path = self.base_path / participant / f"{session}.xdf"
        used_fallback = False

        if not xdf_path.exists():
            if use_fallback and session != 'baseline':
                # Try baseline.xdf as fallback
                fallback_path = self.base_path / participant / 'baseline.xdf'
                if fallback_path.exists():
                    xdf_path = fallback_path
                    used_fallback = True
                else:
                    return {
                        'participant': participant,
                        'session': session,
                        'rest_periods': [],
                        'total_duration': 0.0,
                        'n_periods': 0,
                        'quality': 'error',
                        'fnirs_available': False,
                        'error': f'File not found: {xdf_path}',
                        'used_fallback': False
                    }
            else:
                return {
                    'participant': participant,
                    'session': session,
                    'rest_periods': [],
                    'total_duration': 0.0,
                    'n_periods': 0,
                    'quality': 'error',
                    'fnirs_available': False,
                    'error': f'File not found: {xdf_path}',
                    'used_fallback': False
                }

        try:
            # Load XDF file
            data, header = pyxdf.load_xdf(str(xdf_path), verbose=False)

            # Find Unity GameEvents stream
            unity_stream = None
            fnirs_stream = None

            for stream in data:
                stream_name = stream['info']['name'][0]
                stream_type = stream['info']['type'][0]

                if 'GameEvents' in stream_name:
                    unity_stream = stream
                elif 'NIRS' in stream_type:
                    fnirs_stream = stream

            if unity_stream is None:
                return {
                    'participant': participant,
                    'session': session,
                    'rest_periods': [],
                    'total_duration': 0.0,
                    'n_periods': 0,
                    'quality': 'error',
                    'fnirs_available': False,
                    'error': 'Unity GameEvents stream not found'
                }

            # Extract RestPeriodStart and RestPeriodEnd events
            rest_starts = []
            rest_ends = []

            for i in range(len(unity_stream['time_series'])):
                try:
                    event_json = json.loads(unity_stream['time_series'][i][0])
                    event_type = event_json.get('eventType', '')
                    timestamp = unity_stream['time_stamps'][i]

                    if event_type == 'RestPeriodStart':
                        rest_starts.append(timestamp)
                    elif event_type == 'RestPeriodEnd':
                        rest_ends.append(timestamp)
                except (json.JSONDecodeError, IndexError):
                    continue

            # Validate matching start/end pairs
            if len(rest_starts) != len(rest_ends):
                # Try fallback if enabled and quality is bad
                if use_fallback and not used_fallback and session != 'baseline':
                    fallback_path = self.base_path / participant / 'baseline.xdf'
                    if fallback_path.exists():
                        return self.extract_rest_periods(participant, 'baseline', use_fallback=False)

                return {
                    'participant': participant,
                    'session': session,
                    'rest_periods': [],
                    'total_duration': 0.0,
                    'n_periods': 0,
                    'quality': 'error',
                    'fnirs_available': fnirs_stream is not None,
                    'error': f'Mismatch: {len(rest_starts)} starts, {len(rest_ends)} ends',
                    'used_fallback': used_fallback
                }

            # Calculate rest period details
            rest_periods = []
            total_duration = 0.0

            for i in range(len(rest_starts)):
                start = rest_starts[i]
                end = rest_ends[i]
                duration = end - start

                rest_periods.append({
                    'period_num': i + 1,
                    'start': start,
                    'end': end,
                    'duration': duration
                })
                total_duration += duration

            # Assess quality
            n_periods = len(rest_periods)
            if n_periods >= 20:
                quality = 'good'
            elif n_periods >= 10:
                quality = 'incomplete'
            elif n_periods >= 1:
                quality = 'low_data'
            else:
                quality = 'error'

            return {
                'participant': participant,
                'session': 'baseline' if used_fallback else session,
                'rest_periods': rest_periods,
                'total_duration': total_duration,
                'n_periods': n_periods,
                'quality': quality,
                'fnirs_available': fnirs_stream is not None,
                'error': None,
                'used_fallback': used_fallback
            }

        except Exception as e:
            return {
                'participant': participant,
                'session': session,
                'rest_periods': [],
                'total_duration': 0.0,
                'n_periods': 0,
                'quality': 'error',
                'fnirs_available': False,
                'error': f'Exception: {str(e)}',
                'used_fallback': used_fallback
            }

    def extract_baseline_metrics(self, participant: str, session: str = 'assessment_01',
                                 use_fallback: bool = True) -> Dict:
        """
        Extract behavioral/physiological metrics during baseline rest periods

        Args:
            participant: Participant ID (e.g., 'FAR1')
            session: Session name ('assessment_01' or 'assessment_final')
            use_fallback: If True, try baseline.xdf if primary session has issues

        Returns:
            Dictionary with aggregated baseline statistics:
                - movement: HMD and controller metrics
                - fnirs: Channel-wise HbO2/HHb baseline (if available)
                - pupil: Pupil diameter baseline (if available)
                - quality_flags: Data quality indicators
        """
        # First get rest periods (with fallback)
        rest_info = self.extract_rest_periods(participant, session, use_fallback=use_fallback)

        if rest_info['quality'] == 'error' or rest_info['n_periods'] == 0:
            return {
                'participant': participant,
                'session': session,
                'rest_info': rest_info,
                'movement': None,
                'fnirs': None,
                'pupil': None,
                'error': rest_info.get('error', 'No rest periods found')
            }

        # Use the actual session that was loaded (might be 'baseline' if fallback was used)
        actual_session = rest_info['session']
        xdf_path = self.base_path / participant / f"{actual_session}.xdf"

        try:
            data, _ = pyxdf.load_xdf(str(xdf_path), verbose=False)

            # Find streams
            device_stream = None
            fnirs_stream = None
            eye_stream = None

            for stream in data:
                stream_name = stream['info']['name'][0]
                stream_type = stream['info']['type'][0]

                if 'Continuous' in stream_name and 'Unity' in stream_name:
                    device_stream = stream
                elif 'NIRS' in stream_type:
                    fnirs_stream = stream
                elif 'EyeTracking' in stream_name:
                    eye_stream = stream

            # Extract movement baseline
            movement_baseline = self._extract_movement_baseline(
                device_stream, rest_info['rest_periods']
            ) if device_stream else None

            # Extract fNIRS baseline
            fnirs_baseline = self._extract_fnirs_baseline(
                fnirs_stream, rest_info['rest_periods']
            ) if fnirs_stream else None

            # Extract pupil baseline
            pupil_baseline = self._extract_pupil_baseline(
                eye_stream, rest_info['rest_periods']
            ) if eye_stream else None

            return {
                'participant': participant,
                'session': session,
                'rest_info': rest_info,
                'movement': movement_baseline,
                'fnirs': fnirs_baseline,
                'pupil': pupil_baseline,
                'error': None
            }

        except Exception as e:
            return {
                'participant': participant,
                'session': session,
                'rest_info': rest_info,
                'movement': None,
                'fnirs': None,
                'pupil': None,
                'error': f'Exception extracting metrics: {str(e)}'
            }

    def _extract_movement_baseline(self, device_stream: Dict, rest_periods: List[Dict]) -> Dict:
        """
        Extract movement metrics during rest periods

        Returns:
            Dictionary with HMD and controller baseline statistics
        """
        if device_stream is None:
            return None

        timestamps = device_stream['time_stamps']
        time_series = device_stream['time_series']

        # Collect data during rest periods
        rest_data = []

        for period in rest_periods:
            # Find samples in this rest period
            mask = (timestamps >= period['start']) & (timestamps <= period['end'])
            period_data = time_series[mask]

            if len(period_data) > 0:
                rest_data.append(period_data)

        if len(rest_data) == 0:
            return None

        # Concatenate all rest data
        all_rest_data = np.vstack(rest_data)

        # HMD position is typically first 3 columns
        # This is a simplified extraction - actual column mapping may vary
        # TODO: Verify column mapping from XDF stream info

        hmd_data = all_rest_data[:, :3] if all_rest_data.shape[1] >= 3 else None

        if hmd_data is not None:
            hmd_velocity = np.diff(hmd_data, axis=0)
            hmd_speed = np.linalg.norm(hmd_velocity, axis=1)

            return {
                'hmd_position_mean': np.mean(hmd_data, axis=0).tolist(),
                'hmd_position_std': np.std(hmd_data, axis=0).tolist(),
                'hmd_velocity_mean': float(np.mean(hmd_speed)),
                'hmd_velocity_std': float(np.std(hmd_speed)),
                'n_samples': len(all_rest_data)
            }

        return None

    def _extract_fnirs_baseline(self, fnirs_stream: Dict, rest_periods: List[Dict]) -> Dict:
        """
        Extract fNIRS baseline (HbO2/HHb) during rest periods

        Returns:
            Dictionary with channel-wise baseline statistics
        """
        if fnirs_stream is None:
            return None

        timestamps = fnirs_stream['time_stamps']
        time_series = fnirs_stream['time_series']

        # Collect data during rest periods
        rest_data = []

        for period in rest_periods:
            mask = (timestamps >= period['start']) & (timestamps <= period['end'])
            period_data = time_series[mask]

            if len(period_data) > 0:
                rest_data.append(period_data)

        if len(rest_data) == 0:
            return None

        # Concatenate all rest data
        all_rest_data = np.vstack(rest_data)

        # fNIRS typically has alternating HbO2/HHb channels
        n_channels = all_rest_data.shape[1]

        channel_stats = {}
        for ch in range(n_channels):
            channel_data = all_rest_data[:, ch]
            channel_stats[f'ch_{ch}'] = {
                'mean': float(np.mean(channel_data)),
                'std': float(np.std(channel_data)),
                'median': float(np.median(channel_data))
            }

        return {
            'n_channels': n_channels,
            'n_samples': len(all_rest_data),
            'channels': channel_stats,
            'fnirs_timeseries': all_rest_data  # Add full time series for GLM
        }

    def _extract_pupil_baseline(self, eye_stream: Dict, rest_periods: List[Dict]) -> Dict:
        """
        Extract pupil diameter baseline during rest periods

        Returns:
            Dictionary with pupil baseline statistics
        """
        # Pupil extraction from eye tracking stream
        # Implementation depends on eye tracking data format
        # Placeholder for now
        return None

    def validate_all_participants(self) -> Dict:
        """
        Validate baseline availability across all participants

        Returns:
            Dictionary with validation results for all participants/sessions
        """
        participants = [f'FAR{i}' for i in range(1, 9)]
        sessions = ['assessment_01', 'assessment_final']

        results = {}

        for participant in participants:
            results[participant] = {}
            for session in sessions:
                rest_info = self.extract_rest_periods(participant, session)
                results[participant][session] = {
                    'n_periods': rest_info['n_periods'],
                    'total_duration': rest_info['total_duration'],
                    'quality': rest_info['quality'],
                    'fnirs_available': rest_info['fnirs_available'],
                    'error': rest_info['error']
                }

        return results
