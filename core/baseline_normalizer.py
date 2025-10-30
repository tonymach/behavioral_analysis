"""
Baseline Normalizer

Normalizes intervention task data using assessment baseline statistics.
Applies z-score normalization: (task_value - baseline_mean) / baseline_std

Matches interventions to assessments:
- intervention_01 → assessment_01 baseline
- intervention_final → assessment_final baseline

Author: Claude (Anthropic)
Date: 2025-10-08
"""

from typing import Dict, List, Optional, Tuple
from pathlib import Path
import numpy as np
import json
import pyxdf
from scipy import signal
from scipy.stats import linregress
from .assessment_baseline_extractor import AssessmentBaselineExtractor


class BaselineNormalizer:
    """
    Normalize intervention task metrics using assessment baselines
    """

    def __init__(self, base_path: str = '/Users/anthonymachula/Documents/Flight/FAR_Organized',
                 preprocessing: bool = True, sampling_rate: float = 50.0, hbo_only: bool = True):
        """
        Initialize normalizer

        Args:
            base_path: Path to FAR_Organized directory
            preprocessing: Apply bandpass filtering and detrending
            sampling_rate: fNIRS sampling rate in Hz
            hbo_only: Extract only HbO (oxygenated) channels (standard practice)
        """
        self.base_path = Path(base_path)
        self.baseline_extractor = AssessmentBaselineExtractor(base_path)
        self._baseline_cache = {}
        self._session_fnirs_cache = {}  # Cache full preprocessed sessions
        self.preprocessing = preprocessing
        self.sampling_rate = sampling_rate
        self.hbo_only = hbo_only

        # HbO channel indices (even channels: 0,2,4,6,8,10,12,14)
        # Ch0=Rx1-Tx1 O2Hb, Ch2=Rx1-Tx2 O2Hb, etc.
        self.hbo_channels = [0, 2, 4, 6, 8, 10, 12, 14] if hbo_only else list(range(16))

    def get_matched_baseline(self, participant: str, intervention_session: str) -> Optional[Dict]:
        """
        Get the appropriate assessment baseline for an intervention session

        Args:
            participant: Participant ID (e.g., 'FAR1')
            intervention_session: 'intervention_01' or 'intervention_final'

        Returns:
            Baseline metrics dictionary, or None if not available
        """
        # Map intervention to assessment
        session_map = {
            'intervention_01': 'assessment_01',
            'intervention_final': 'assessment_final'
        }

        if intervention_session not in session_map:
            return None

        assessment_session = session_map[intervention_session]

        # Check cache
        cache_key = f"{participant}_{assessment_session}"
        if cache_key in self._baseline_cache:
            return self._baseline_cache[cache_key]

        # Extract baseline
        baseline = self.baseline_extractor.extract_baseline_metrics(participant, assessment_session)

        # Validate quality
        if baseline.get('error'):
            return None

        if baseline['rest_info']['quality'] == 'error':
            return None

        # Filter to HbO channels and apply preprocessing if enabled
        if baseline.get('fnirs') and 'fnirs_timeseries' in baseline['fnirs']:
            baseline_ts = baseline['fnirs']['fnirs_timeseries']

            # Filter to HbO only
            if self.hbo_only:
                baseline_ts = baseline_ts[:, self.hbo_channels]

            # Apply preprocessing
            if self.preprocessing:
                baseline_ts = self.preprocess_fnirs(baseline_ts)

            baseline['fnirs']['fnirs_timeseries'] = baseline_ts

            # Recalculate channel statistics (now for HbO channels only)
            # Map new indices (0-7) to original HbO channel numbers
            baseline['fnirs']['channels'] = {}
            for new_idx in range(baseline_ts.shape[1]):
                original_ch = self.hbo_channels[new_idx] if self.hbo_only else new_idx
                ch_name = f'ch_{original_ch}'  # Keep original channel numbering
                baseline['fnirs']['channels'][ch_name] = {
                    'mean': float(np.mean(baseline_ts[:, new_idx])),
                    'std': float(np.std(baseline_ts[:, new_idx])),
                    'median': float(np.median(baseline_ts[:, new_idx]))
                }

        # Cache and return
        self._baseline_cache[cache_key] = baseline
        return baseline

    def normalize_scalar(self, value: float, baseline_mean: float, baseline_std: float) -> float:
        """
        Calculate z-score for a single value

        Args:
            value: Task metric value
            baseline_mean: Baseline mean
            baseline_std: Baseline standard deviation

        Returns:
            Z-score (how many SDs above/below baseline)
        """
        if baseline_std == 0 or np.isnan(baseline_std):
            return 0.0

        z_score = (value - baseline_mean) / baseline_std
        return z_score

    def normalize_array(self, values: np.ndarray, baseline_mean: float, baseline_std: float) -> np.ndarray:
        """
        Calculate z-scores for an array of values

        Args:
            values: Array of task metric values
            baseline_mean: Baseline mean
            baseline_std: Baseline standard deviation

        Returns:
            Array of z-scores
        """
        if baseline_std == 0 or np.isnan(baseline_std):
            return np.zeros_like(values)

        z_scores = (values - baseline_mean) / baseline_std
        return z_scores

    def preprocess_fnirs(self, timeseries: np.ndarray, apply_filter: bool = True,
                        apply_detrend: bool = True) -> np.ndarray:
        """
        Preprocess fNIRS time series data

        Applies literature-recommended preprocessing:
        - Bandpass filter: 0.01-0.1 Hz (removes drift and high-frequency noise)
        - Linear detrending: Removes polynomial drift

        Args:
            timeseries: fNIRS data (samples × channels)
            apply_filter: Apply bandpass filter
            apply_detrend: Apply linear detrending

        Returns:
            Preprocessed time series
        """
        if len(timeseries) == 0:
            return timeseries

        preprocessed = timeseries.copy()

        # Apply detrending first (removes polynomial drift)
        if apply_detrend:
            for ch in range(preprocessed.shape[1]):
                if len(preprocessed[:, ch]) > 1:
                    # Linear detrending using scipy
                    preprocessed[:, ch] = signal.detrend(preprocessed[:, ch], type='linear')

        # Apply bandpass filter (0.01-0.1 Hz for hemodynamic response)
        if apply_filter and len(preprocessed) > 100:  # Need sufficient samples for filter
            try:
                # Design Butterworth bandpass filter
                nyquist = self.sampling_rate / 2
                low_cutoff = 0.01 / nyquist
                high_cutoff = 0.1 / nyquist

                # Ensure cutoff frequencies are valid
                if 0 < low_cutoff < 1 and 0 < high_cutoff < 1:
                    sos = signal.butter(4, [low_cutoff, high_cutoff], btype='band', output='sos')

                    # Apply filter to each channel
                    for ch in range(preprocessed.shape[1]):
                        preprocessed[:, ch] = signal.sosfiltfilt(sos, preprocessed[:, ch])
            except Exception as e:
                # If filter fails, continue without filtering
                pass

        return preprocessed

    def extract_heart_rate(self, timeseries: np.ndarray) -> Dict:
        """
        Extract heart rate from fNIRS cardiac pulsation

        Bandpass filters 0.5-2.5 Hz to isolate cardiac signal,
        then detects peaks to calculate heart rate

        Args:
            timeseries: fNIRS data (samples × channels)

        Returns:
            Dictionary with heart rate metrics per channel
        """
        if len(timeseries) < 100:
            return {}

        heart_rates = {}

        try:
            # Design bandpass filter for cardiac frequency (0.5-2.5 Hz = 30-150 BPM)
            nyquist = self.sampling_rate / 2
            low_cutoff = 0.5 / nyquist
            high_cutoff = 2.5 / nyquist

            if 0 < low_cutoff < 1 and 0 < high_cutoff < 1:
                sos = signal.butter(4, [low_cutoff, high_cutoff], btype='band', output='sos')

                # Extract heart rate from each channel
                for ch in range(timeseries.shape[1]):
                    cardiac_signal = signal.sosfiltfilt(sos, timeseries[:, ch])

                    # Find peaks in cardiac signal
                    # Distance parameter: min time between beats
                    # 0.6s = 100 BPM max, appropriate for VR tasks (expected 60-120 BPM)
                    peaks, _ = signal.find_peaks(cardiac_signal,
                                                distance=int(self.sampling_rate * 0.6),
                                                height=0)  # Only positive peaks

                    if len(peaks) > 1:
                        # Calculate inter-beat intervals
                        ibi = np.diff(peaks) / self.sampling_rate  # In seconds
                        heart_rate = 60.0 / np.mean(ibi)  # Convert to BPM
                        heart_rate_std = 60.0 * np.std(ibi) / (np.mean(ibi)**2)  # HRV

                        heart_rates[f'ch_{ch}'] = {
                            'heart_rate_bpm': float(heart_rate),
                            'heart_rate_std': float(heart_rate_std),
                            'n_beats': len(peaks)
                        }
        except Exception as e:
            pass

        return heart_rates

    def calculate_all_normalizations(self, task_value: float, baseline_mean: float,
                                     baseline_std: float, task_timeseries: np.ndarray = None,
                                     baseline_timeseries: np.ndarray = None) -> Dict:
        """
        Calculate multiple normalization methods for comparison

        Implements four approaches:
        1. Z-score: (task - baseline_mean) / baseline_std
        2. Ratio: task / baseline_mean
        3. Percent change: (task - baseline_mean) / baseline_mean × 100
        4. GLM beta weight: regression coefficient (if time series provided)

        Args:
            task_value: Mean task activation
            baseline_mean: Baseline mean
            baseline_std: Baseline standard deviation
            task_timeseries: Full task time series (for GLM)
            baseline_timeseries: Full baseline time series (for GLM)

        Returns:
            Dictionary with all normalization values
        """
        normalizations = {}

        # 1. Z-score normalization (current approach)
        normalizations['zscore'] = self.normalize_scalar(task_value, baseline_mean, baseline_std)

        # 2. Ratio normalization (ex's paper approach)
        if baseline_mean != 0 and not np.isnan(baseline_mean):
            normalizations['ratio'] = task_value / baseline_mean
        else:
            normalizations['ratio'] = np.nan

        # 3. Percent change
        if baseline_mean != 0 and not np.isnan(baseline_mean):
            normalizations['percent_change'] = ((task_value - baseline_mean) / baseline_mean) * 100
        else:
            normalizations['percent_change'] = np.nan

        # 4. GLM beta weight (if time series provided)
        if task_timeseries is not None and baseline_timeseries is not None:
            try:
                # Create design matrix: baseline period (0) vs task period (1)
                n_baseline = len(baseline_timeseries)
                n_task = len(task_timeseries)

                # Combine time series
                combined = np.concatenate([baseline_timeseries, task_timeseries])

                # Design matrix: 0 for baseline, 1 for task
                design = np.concatenate([np.zeros(n_baseline), np.ones(n_task)])

                # Add intercept
                X = np.column_stack([np.ones(len(combined)), design])

                # Fit GLM using least squares
                beta, residuals, rank, s = np.linalg.lstsq(X, combined, rcond=None)

                # Beta[1] is the task effect (beta weight)
                normalizations['glm_beta'] = float(beta[1])

            except Exception as e:
                normalizations['glm_beta'] = np.nan
        else:
            normalizations['glm_beta'] = np.nan

        return normalizations

    def load_and_preprocess_session(self, participant: str, session: str) -> Optional[Dict]:
        """
        Load full intervention session and preprocess entire fNIRS time series

        This ensures bandpass filtering works correctly on long recordings
        rather than short task segments.

        Args:
            participant: Participant ID
            session: 'intervention_01' or 'intervention_final'

        Returns:
            Dictionary with preprocessed fNIRS data and timestamps
        """
        cache_key = f"{participant}_{session}"
        if cache_key in self._session_fnirs_cache:
            return self._session_fnirs_cache[cache_key]

        xdf_path = self.base_path / participant / f"{session}.xdf"

        if not xdf_path.exists():
            return None

        try:
            data, _ = pyxdf.load_xdf(str(xdf_path), verbose=False)

            # Special handling for FAR6 intervention_01 clock desync
            needs_fnirs_correction = (participant == 'FAR6' and session == 'intervention_01')

            # Find fNIRS stream
            fnirs_stream = None
            for stream in data:
                stream_type = stream['info']['type'][0]
                if 'NIRS' in stream_type:
                    fnirs_stream = stream
                    break

            if not fnirs_stream:
                return None

            timestamps = fnirs_stream['time_stamps']
            time_series = fnirs_stream['time_series']

            # Apply timestamp correction for FAR6 intervention_01
            if needs_fnirs_correction:
                n_samples = len(timestamps)
                sampling_rate = 50.0
                fnirs_duration = n_samples / sampling_rate
                task_midpoint = 2892.95
                fnirs_start = task_midpoint - (fnirs_duration / 2)
                timestamps = fnirs_start + np.arange(n_samples) / sampling_rate

            # Filter to HbO channels only if enabled
            if self.hbo_only:
                time_series = time_series[:, self.hbo_channels]

            # Apply preprocessing to ENTIRE session if enabled
            if self.preprocessing:
                preprocessed_ts = self.preprocess_fnirs(time_series)
            else:
                preprocessed_ts = time_series

            result = {
                'timestamps': timestamps,
                'time_series': preprocessed_ts,
                'n_samples': len(timestamps),
                'n_channels': preprocessed_ts.shape[1],
                'preprocessed': self.preprocessing,
                'hbo_only': self.hbo_only
            }

            # Cache and return
            self._session_fnirs_cache[cache_key] = result
            return result

        except Exception as e:
            print(f"Error loading session {participant}/{session}: {e}")
            return None

    def extract_intervention_tasks(self, participant: str, session: str) -> List[Dict]:
        """
        Extract task periods from intervention session

        Uses Type 10 (TaskUpdate) events to segment the session into tasks

        Args:
            participant: Participant ID
            session: 'intervention_01' or 'intervention_final'

        Returns:
            List of task dictionaries with start/end times and metadata
        """
        xdf_path = self.base_path / participant / f"{session}.xdf"

        if not xdf_path.exists():
            return []

        try:
            data, _ = pyxdf.load_xdf(str(xdf_path), verbose=False)

            # Find Unity GameEvents stream
            unity_stream = None
            for stream in data:
                if 'GameEvents' in stream['info']['name'][0]:
                    unity_stream = stream
                    break

            if not unity_stream:
                return []

            # Extract TaskUpdate events (Type 10)
            task_updates = []

            for i in range(len(unity_stream['time_series'])):
                try:
                    event_json = json.loads(unity_stream['time_series'][i][0])
                    event_type = event_json.get('eventType', '')

                    if event_type == 'TaskUpdate':
                        timestamp = unity_stream['time_stamps'][i]
                        event_data = json.loads(event_json.get('eventData', '{}'))

                        task_updates.append({
                            'time': timestamp,
                            'data': event_data
                        })
                except:
                    continue

            # Create task periods from consecutive TaskUpdate events
            tasks = []
            for i in range(len(task_updates) - 1):
                start_time = task_updates[i]['time']
                end_time = task_updates[i + 1]['time']
                duration = end_time - start_time

                # Extract task metadata from Type 10 event
                task_data = task_updates[i]['data']

                tasks.append({
                    'task_num': i + 1,
                    'start_time': start_time,
                    'end_time': end_time,
                    'duration': duration,
                    'current_step': task_data.get('CurrentStep'),
                    'current_score': task_data.get('CurrentScore'),
                    'current_multiplier': task_data.get('CurrentMultiplier'),
                    'is_tandem_walking': task_data.get('IsTandemWalking', False)
                })

            return tasks

        except Exception as e:
            print(f"Error extracting tasks from {session}: {e}")
            return []

    def extract_task_metrics(self, participant: str, session: str, task: Dict) -> Optional[Dict]:
        """
        Extract raw metrics for a single task period

        Args:
            participant: Participant ID
            session: Intervention session
            task: Task dictionary with start_time and end_time

        Returns:
            Dictionary with raw task metrics (movement, fNIRS, etc.)
        """
        xdf_path = self.base_path / participant / f"{session}.xdf"

        if not xdf_path.exists():
            return None

        try:
            data, _ = pyxdf.load_xdf(str(xdf_path), verbose=False)

            # Special handling for FAR6 intervention_01 clock desync
            needs_fnirs_correction = (participant == 'FAR6' and session == 'intervention_01')

            # Find streams
            device_stream = None
            fnirs_stream = None

            for stream in data:
                stream_name = stream['info']['name'][0]
                stream_type = stream['info']['type'][0]

                if 'Continuous' in stream_name and 'Unity' in stream_name:
                    device_stream = stream
                elif 'NIRS' in stream_type:
                    fnirs_stream = stream

            metrics = {}

            # Extract movement metrics during task
            if device_stream:
                timestamps = device_stream['time_stamps']
                time_series = device_stream['time_series']

                mask = (timestamps >= task['start_time']) & (timestamps <= task['end_time'])
                task_data = time_series[mask]

                if len(task_data) > 0:
                    # HMD position (first 3 columns)
                    hmd_data = task_data[:, :3] if task_data.shape[1] >= 3 else None

                    if hmd_data is not None:
                        hmd_velocity = np.diff(hmd_data, axis=0)
                        hmd_speed = np.linalg.norm(hmd_velocity, axis=1)

                        metrics['hmd_velocity_mean'] = float(np.mean(hmd_speed))
                        metrics['hmd_velocity_std'] = float(np.std(hmd_speed))
                        metrics['hmd_velocity_max'] = float(np.max(hmd_speed))

            # Extract fNIRS metrics during task from preprocessed session
            # Load full session (preprocessed if enabled)
            session_fnirs = self.load_and_preprocess_session(participant, session)

            if session_fnirs:
                timestamps = session_fnirs['timestamps']
                time_series = session_fnirs['time_series']  # Already preprocessed if enabled

                # Extract task period from preprocessed session
                mask = (timestamps >= task['start_time']) & (timestamps <= task['end_time'])
                task_fnirs = time_series[mask]

                if len(task_fnirs) > 0:
                    # Channel-wise mean activation (for normalization)
                    # Map to original HbO channel numbers (0,2,4,6,8,10,12,14)
                    channel_means = {}
                    for new_idx in range(task_fnirs.shape[1]):
                        original_ch = self.hbo_channels[new_idx] if self.hbo_only else new_idx
                        channel_means[f'ch_{original_ch}'] = float(np.mean(task_fnirs[:, new_idx]))

                    metrics['fnirs_channels'] = channel_means

                    # Store time series for GLM normalization later
                    metrics['fnirs_timeseries'] = task_fnirs

                    # Extract heart rate from task period
                    metrics['heart_rate'] = self.extract_heart_rate(task_fnirs)

            return metrics

        except Exception as e:
            print(f"Error extracting metrics for task: {e}")
            return None

    def normalize_task(self, task_metrics: Dict, baseline: Dict) -> Dict:
        """
        Apply baseline normalization to task metrics using multiple methods

        Args:
            task_metrics: Raw task metrics (including time series)
            baseline: Baseline statistics (including time series if available)

        Returns:
            Dictionary with normalized metrics using multiple approaches
        """
        normalized = {}

        # Normalize movement metrics
        if baseline['movement'] and 'hmd_velocity_mean' in task_metrics:
            baseline_mean = baseline['movement']['hmd_velocity_mean']
            baseline_std = baseline['movement']['hmd_velocity_std']

            normalized['hmd_velocity_mean_z'] = self.normalize_scalar(
                task_metrics['hmd_velocity_mean'],
                baseline_mean,
                baseline_std
            )

        # Normalize fNIRS channels using ALL normalization methods
        if baseline['fnirs'] and 'fnirs_channels' in task_metrics:
            # Z-score (backward compatible)
            normalized['fnirs_channels_z'] = {}

            # Multiple normalization methods
            normalized['fnirs_channels_ratio'] = {}
            normalized['fnirs_channels_percent'] = {}
            normalized['fnirs_channels_glm'] = {}

            for ch, task_value in task_metrics['fnirs_channels'].items():
                if ch in baseline['fnirs']['channels']:
                    baseline_ch = baseline['fnirs']['channels'][ch]
                    baseline_mean = baseline_ch['mean']
                    baseline_std = baseline_ch['std']

                    # Get time series for GLM (if available)
                    task_ts = None
                    baseline_ts = None

                    if 'fnirs_timeseries' in task_metrics:
                        original_ch_idx = int(ch.split('_')[1])
                        # Map original channel index to filtered array index
                        if self.hbo_only and original_ch_idx in self.hbo_channels:
                            array_idx = self.hbo_channels.index(original_ch_idx)
                            task_ts = task_metrics['fnirs_timeseries'][:, array_idx]
                        elif not self.hbo_only:
                            task_ts = task_metrics['fnirs_timeseries'][:, original_ch_idx]

                    if 'fnirs_timeseries' in baseline.get('fnirs', {}):
                        original_ch_idx = int(ch.split('_')[1])
                        # Map original channel index to filtered array index
                        if self.hbo_only and original_ch_idx in self.hbo_channels:
                            array_idx = self.hbo_channels.index(original_ch_idx)
                            baseline_ts = baseline['fnirs']['fnirs_timeseries'][:, array_idx]
                        elif not self.hbo_only:
                            baseline_ts = baseline['fnirs']['fnirs_timeseries'][:, original_ch_idx]

                    # Calculate all normalizations
                    all_norms = self.calculate_all_normalizations(
                        task_value,
                        baseline_mean,
                        baseline_std,
                        task_ts,
                        baseline_ts
                    )

                    # Store each normalization type
                    normalized['fnirs_channels_z'][ch] = all_norms['zscore']
                    normalized['fnirs_channels_ratio'][ch] = all_norms['ratio']
                    normalized['fnirs_channels_percent'][ch] = all_norms['percent_change']
                    normalized['fnirs_channels_glm'][ch] = all_norms['glm_beta']

        # Include heart rate metrics
        if 'heart_rate' in task_metrics:
            normalized['heart_rate'] = task_metrics['heart_rate']

        return normalized

    def analyze_session(self, participant: str, intervention_session: str) -> Dict:
        """
        Complete baseline-normalized analysis for an intervention session

        Args:
            participant: Participant ID
            intervention_session: 'intervention_01' or 'intervention_final'

        Returns:
            Dictionary with:
                - participant
                - session
                - baseline_source
                - baseline_quality
                - tasks: List of normalized task metrics
                - summary: Aggregated statistics
        """
        # Get matched baseline
        baseline = self.get_matched_baseline(participant, intervention_session)

        if baseline is None:
            return {
                'participant': participant,
                'session': intervention_session,
                'baseline_source': None,
                'baseline_quality': None,
                'error': 'No baseline available',
                'tasks': []
            }

        # Extract intervention tasks
        tasks = self.extract_intervention_tasks(participant, intervention_session)

        if len(tasks) == 0:
            return {
                'participant': participant,
                'session': intervention_session,
                'baseline_source': baseline['session'],
                'baseline_quality': baseline['rest_info']['quality'],
                'error': 'No tasks found',
                'tasks': []
            }

        # Process each task
        normalized_tasks = []

        for task in tasks:
            # Extract raw metrics
            task_metrics = self.extract_task_metrics(participant, intervention_session, task)

            if task_metrics is None:
                continue

            # Normalize
            normalized = self.normalize_task(task_metrics, baseline)

            # Combine metadata with normalized metrics
            task_result = {
                **task,  # Include task metadata
                'raw_metrics': task_metrics,
                'normalized_metrics': normalized
            }

            normalized_tasks.append(task_result)

        # Calculate summary statistics
        summary = self._calculate_summary(normalized_tasks)

        return {
            'participant': participant,
            'session': intervention_session,
            'baseline_source': baseline['session'],
            'baseline_quality': baseline['rest_info']['quality'],
            'baseline_duration': baseline['rest_info']['total_duration'],
            'n_tasks': len(normalized_tasks),
            'tasks': normalized_tasks,
            'summary': summary,
            'error': None
        }

    def _calculate_summary(self, tasks: List[Dict]) -> Dict:
        """
        Calculate aggregate statistics across tasks for all normalization methods

        Args:
            tasks: List of normalized task dictionaries

        Returns:
            Summary statistics for all normalization approaches
        """
        if len(tasks) == 0:
            return {}

        # Collect metrics across tasks for all normalization types
        hmd_velocity_z = []
        fnirs_z_by_channel = {}
        fnirs_ratio_by_channel = {}
        fnirs_percent_by_channel = {}
        fnirs_glm_by_channel = {}
        heart_rate_by_channel = {}

        for task in tasks:
            normalized = task.get('normalized_metrics', {})

            # Movement
            if 'hmd_velocity_mean_z' in normalized:
                hmd_velocity_z.append(normalized['hmd_velocity_mean_z'])

            # Z-score normalization
            if 'fnirs_channels_z' in normalized:
                for ch, z_score in normalized['fnirs_channels_z'].items():
                    if ch not in fnirs_z_by_channel:
                        fnirs_z_by_channel[ch] = []
                    fnirs_z_by_channel[ch].append(z_score)

            # Ratio normalization
            if 'fnirs_channels_ratio' in normalized:
                for ch, ratio in normalized['fnirs_channels_ratio'].items():
                    if ch not in fnirs_ratio_by_channel:
                        fnirs_ratio_by_channel[ch] = []
                    if not np.isnan(ratio):
                        fnirs_ratio_by_channel[ch].append(ratio)

            # Percent change normalization
            if 'fnirs_channels_percent' in normalized:
                for ch, percent in normalized['fnirs_channels_percent'].items():
                    if ch not in fnirs_percent_by_channel:
                        fnirs_percent_by_channel[ch] = []
                    if not np.isnan(percent):
                        fnirs_percent_by_channel[ch].append(percent)

            # GLM beta normalization
            if 'fnirs_channels_glm' in normalized:
                for ch, beta in normalized['fnirs_channels_glm'].items():
                    if ch not in fnirs_glm_by_channel:
                        fnirs_glm_by_channel[ch] = []
                    if not np.isnan(beta):
                        fnirs_glm_by_channel[ch].append(beta)

            # Heart rate
            if 'heart_rate' in normalized:
                for ch, hr_metrics in normalized['heart_rate'].items():
                    if ch not in heart_rate_by_channel:
                        heart_rate_by_channel[ch] = []
                    heart_rate_by_channel[ch].append(hr_metrics['heart_rate_bpm'])

        summary = {}

        # Movement summary
        if len(hmd_velocity_z) > 0:
            summary['hmd_velocity_z'] = {
                'mean': float(np.mean(hmd_velocity_z)),
                'std': float(np.std(hmd_velocity_z)),
                'median': float(np.median(hmd_velocity_z)),
                'min': float(np.min(hmd_velocity_z)),
                'max': float(np.max(hmd_velocity_z))
            }

        # fNIRS summaries for all normalization types
        if len(fnirs_z_by_channel) > 0:
            summary['fnirs_channels_z'] = {}
            for ch, z_scores in fnirs_z_by_channel.items():
                summary['fnirs_channels_z'][ch] = {
                    'mean': float(np.mean(z_scores)),
                    'std': float(np.std(z_scores)),
                    'median': float(np.median(z_scores))
                }

        if len(fnirs_ratio_by_channel) > 0:
            summary['fnirs_channels_ratio'] = {}
            for ch, ratios in fnirs_ratio_by_channel.items():
                if len(ratios) > 0:
                    summary['fnirs_channels_ratio'][ch] = {
                        'mean': float(np.mean(ratios)),
                        'std': float(np.std(ratios)),
                        'median': float(np.median(ratios))
                    }

        if len(fnirs_percent_by_channel) > 0:
            summary['fnirs_channels_percent'] = {}
            for ch, percents in fnirs_percent_by_channel.items():
                if len(percents) > 0:
                    summary['fnirs_channels_percent'][ch] = {
                        'mean': float(np.mean(percents)),
                        'std': float(np.std(percents)),
                        'median': float(np.median(percents))
                    }

        if len(fnirs_glm_by_channel) > 0:
            summary['fnirs_channels_glm'] = {}
            for ch, betas in fnirs_glm_by_channel.items():
                if len(betas) > 0:
                    summary['fnirs_channels_glm'][ch] = {
                        'mean': float(np.mean(betas)),
                        'std': float(np.std(betas)),
                        'median': float(np.median(betas))
                    }

        # Heart rate summary
        if len(heart_rate_by_channel) > 0:
            summary['heart_rate'] = {}
            for ch, hr_values in heart_rate_by_channel.items():
                if len(hr_values) > 0:
                    summary['heart_rate'][ch] = {
                        'mean': float(np.mean(hr_values)),
                        'std': float(np.std(hr_values))
                    }

        return summary

    def compare_pre_post(self, participant: str) -> Dict:
        """
        Compare intervention_01 vs intervention_final using baseline normalization

        Args:
            participant: Participant ID

        Returns:
            Dictionary with PRE-POST comparison statistics
        """
        # Analyze both sessions
        pre = self.analyze_session(participant, 'intervention_01')
        post = self.analyze_session(participant, 'intervention_final')

        if pre.get('error') or post.get('error'):
            return {
                'participant': participant,
                'error': f"PRE error: {pre.get('error')}, POST error: {post.get('error')}",
                'pre': pre,
                'post': post
            }

        # Calculate effect sizes
        effect_sizes = {}

        # Movement effect size
        if 'hmd_velocity_z' in pre['summary'] and 'hmd_velocity_z' in post['summary']:
            pre_mean = pre['summary']['hmd_velocity_z']['mean']
            post_mean = post['summary']['hmd_velocity_z']['mean']
            pooled_std = np.sqrt(
                (pre['summary']['hmd_velocity_z']['std']**2 +
                 post['summary']['hmd_velocity_z']['std']**2) / 2
            )

            if pooled_std > 0:
                cohen_d = (post_mean - pre_mean) / pooled_std
                effect_sizes['hmd_velocity_cohen_d'] = float(cohen_d)

        return {
            'participant': participant,
            'pre': pre,
            'post': post,
            'effect_sizes': effect_sizes,
            'error': None
        }

    def extract_full_session_stats(self, participant: str, session: str,
                                   include_hbr: bool = True) -> Optional[Dict]:
        """
        Extract full-session statistics for GLM comparison and data quality checks

        Args:
            participant: Participant ID
            session: Session name (intervention_01, intervention_final, assessment_01, assessment_final)
            include_hbr: Include HbR channels for quality checks (anti-correlation)

        Returns:
            Dictionary with:
                - session_mean: Mean across all channels (HbO or HbO+HbR)
                - session_std: Std across all channels
                - channel_means: Per-channel means
                - hbo_hbr_correlation: Correlation between HbO/HbR pairs (if include_hbr=True)
                - heart_rate: Heart rate stats
                - n_samples: Number of samples
        """
        xdf_path = self.base_path / participant / f"{session}.xdf"

        if not xdf_path.exists():
            return None

        try:
            data, _ = pyxdf.load_xdf(str(xdf_path), verbose=False)

            # Special handling for FAR6 intervention_01
            needs_correction = (participant == 'FAR6' and session == 'intervention_01')

            # Find fNIRS stream
            fnirs_stream = None
            for stream in data:
                if 'NIRS' in stream['info']['type'][0]:
                    fnirs_stream = stream
                    break

            if not fnirs_stream:
                return None

            timestamps = fnirs_stream['time_stamps']
            time_series = fnirs_stream['time_series']

            # Apply timestamp correction for FAR6
            if needs_correction:
                n_samples = len(timestamps)
                fnirs_duration = n_samples / self.sampling_rate
                task_midpoint = 2892.95
                fnirs_start = task_midpoint - (fnirs_duration / 2)
                timestamps = fnirs_start + np.arange(n_samples) / self.sampling_rate

            # Preprocess entire session (if enabled)
            if self.preprocessing:
                preprocessed = self.preprocess_fnirs(time_series)
            else:
                preprocessed = time_series

            # Extract HbO channels
            hbo_data = preprocessed[:, self.hbo_channels]

            # Calculate session-wide statistics
            channel_means = {}
            for i, ch_idx in enumerate(self.hbo_channels):
                channel_means[f'ch_{ch_idx}'] = float(np.mean(hbo_data[:, i]))

            session_mean = float(np.mean(hbo_data))
            session_std = float(np.std(hbo_data))

            # HbO/HbR anti-correlation check (if requested)
            hbo_hbr_corr = {}
            if include_hbr:
                # CORRECTED: Use cross-optode pairs (different Rx-Tx combinations)
                # The real anti-correlation happens BETWEEN different optode locations
                # Not within the same optode pair!

                # HbO channels from Rx1 (0,2,4,6) should anti-correlate with HbR from Rx2 (9,11,13,15)
                # HbO channels from Rx2 (8,10,12,14) should anti-correlate with HbR from Rx1 (1,3,5,7)
                cross_pairs = [
                    (0, 9),   # Rx1-Tx1 HbO vs Rx2-Tx5 HbR
                    (0, 13),  # Rx1-Tx1 HbO vs Rx2-Tx7 HbR
                    (2, 9),   # Rx1-Tx2 HbO vs Rx2-Tx5 HbR
                    (2, 13),  # Rx1-Tx2 HbO vs Rx2-Tx7 HbR
                    (4, 9),   # Rx1-Tx3 HbO vs Rx2-Tx5 HbR
                    (4, 13),  # Rx1-Tx3 HbO vs Rx2-Tx7 HbR
                    (6, 9),   # Rx1-Tx4 HbO vs Rx2-Tx5 HbR
                    (6, 13),  # Rx1-Tx4 HbO vs Rx2-Tx7 HbR
                ]

                for hbo_ch, hbr_ch in cross_pairs:
                    hbo_signal = preprocessed[:, hbo_ch]
                    hbr_signal = preprocessed[:, hbr_ch]

                    # Pearson correlation
                    corr = np.corrcoef(hbo_signal, hbr_signal)[0, 1]
                    hbo_hbr_corr[f'ch_{hbo_ch}_ch_{hbr_ch}'] = float(corr)

            # Heart rate extraction (using HbO channels)
            heart_rate_stats = self.extract_heart_rate(hbo_data)

            return {
                'participant': participant,
                'session': session,
                'session_mean': session_mean,
                'session_std': session_std,
                'channel_means': channel_means,
                'hbo_hbr_correlation': hbo_hbr_corr,
                'heart_rate': heart_rate_stats,
                'n_samples': len(timestamps),
                'duration_seconds': float(timestamps[-1] - timestamps[0]),
                'preprocessed': self.preprocessing
            }

        except Exception as e:
            print(f"Error extracting full session stats for {participant}/{session}: {e}")
            return None

    def compare_full_sessions_glm(self, participant: str,
                                  concatenate_before_filter: bool = False) -> Optional[Dict]:
        """
        Compare intervention_01 vs intervention_final using GLM on full sessions

        Args:
            participant: Participant ID
            concatenate_before_filter: If True, concatenate PRE+POST before filtering
                                      (preserves DC offset between sessions)

        Returns:
            Dictionary with:
                - participant
                - pre_stats: Full session stats for intervention_01
                - post_stats: Full session stats for intervention_final
                - glm_betas: GLM beta weights (POST - PRE effect)
                - data_quality: HbO/HbR correlation, heart rate checks
        """
        if concatenate_before_filter and self.preprocessing:
            # Option 1: Concatenate-Filter-Separate
            # This preserves DC offset between sessions while removing noise
            return self._compare_with_concatenated_filter(participant)
        else:
            # Standard approach: filter sessions separately or no filtering
            pre_stats = self.extract_full_session_stats(participant, 'intervention_01', include_hbr=True)
            post_stats = self.extract_full_session_stats(participant, 'intervention_final', include_hbr=True)

            if pre_stats is None or post_stats is None:
                return None

            # Simple GLM: beta = POST_mean - PRE_mean (change in activation)
            glm_betas = {}
            for ch in self.hbo_channels:
                ch_key = f'ch_{ch}'
                if ch_key in pre_stats['channel_means'] and ch_key in post_stats['channel_means']:
                    beta = post_stats['channel_means'][ch_key] - pre_stats['channel_means'][ch_key]
                    glm_betas[ch_key] = float(beta)

            # Data quality checks
            quality_checks = {
                'pre_hbo_hbr_correlations': pre_stats['hbo_hbr_correlation'],
                'post_hbo_hbr_correlations': post_stats['hbo_hbr_correlation'],
                'pre_heart_rate': pre_stats['heart_rate'],
                'post_heart_rate': post_stats['heart_rate']
            }

            # Check if correlations are in expected range (-0.7 to -0.3)
            hbo_hbr_valid = []
            for corr_key, corr_val in pre_stats['hbo_hbr_correlation'].items():
                is_valid = -0.7 <= corr_val <= -0.3
                hbo_hbr_valid.append(is_valid)

            quality_checks['hbo_hbr_valid_fraction'] = sum(hbo_hbr_valid) / len(hbo_hbr_valid) if hbo_hbr_valid else 0.0

            return {
                'participant': participant,
                'pre_stats': pre_stats,
                'post_stats': post_stats,
                'glm_betas': glm_betas,
                'data_quality': quality_checks
            }

    def _compare_with_concatenated_filter(self, participant: str) -> Optional[Dict]:
        """
        Concatenate PRE+POST sessions, filter together, then separate

        This preserves DC offset between sessions while removing noise
        """
        # Load RAW data for both sessions (no filtering yet)
        pre_xdf = self.base_path / participant / 'intervention_01.xdf'
        post_xdf = self.base_path / participant / 'intervention_final.xdf'

        if not pre_xdf.exists() or not post_xdf.exists():
            return None

        try:
            # Load PRE session
            data_pre, _ = pyxdf.load_xdf(str(pre_xdf), verbose=False)
            fnirs_pre = None
            for stream in data_pre:
                if 'NIRS' in stream['info']['type'][0]:
                    fnirs_pre = stream
                    break

            # Load POST session
            data_post, _ = pyxdf.load_xdf(str(post_xdf), verbose=False)
            fnirs_post = None
            for stream in data_post:
                if 'NIRS' in stream['info']['type'][0]:
                    fnirs_post = stream
                    break

            if fnirs_pre is None or fnirs_post is None:
                return None

            # Get raw time series
            pre_raw = fnirs_pre['time_series']
            post_raw = fnirs_post['time_series']

            # Concatenate PRE + POST
            combined_raw = np.concatenate([pre_raw, post_raw], axis=0)

            # Filter the CONCATENATED signal (preserves DC offset!)
            combined_filtered = self.preprocess_fnirs(combined_raw)

            # Separate back into PRE and POST
            n_pre = len(pre_raw)
            pre_filtered = combined_filtered[:n_pre, :]
            post_filtered = combined_filtered[n_pre:, :]

            # Extract HbO channels and calculate stats
            pre_hbo = pre_filtered[:, self.hbo_channels]
            post_hbo = post_filtered[:, self.hbo_channels]

            # Calculate channel means
            pre_channel_means = {}
            post_channel_means = {}
            for i, ch_idx in enumerate(self.hbo_channels):
                pre_channel_means[f'ch_{ch_idx}'] = float(np.mean(pre_hbo[:, i]))
                post_channel_means[f'ch_{ch_idx}'] = float(np.mean(post_hbo[:, i]))

            # Calculate GLM betas
            glm_betas = {}
            for ch_idx in self.hbo_channels:
                ch_key = f'ch_{ch_idx}'
                beta = post_channel_means[ch_key] - pre_channel_means[ch_key]
                glm_betas[ch_key] = float(beta)

            # HbO/HbR anti-correlation (on filtered concatenated data)
            # CORRECTED: Use cross-optode pairs
            hbo_hbr_corr_pre = {}
            hbo_hbr_corr_post = {}
            cross_pairs = [
                (0, 9), (0, 13), (2, 9), (2, 13),
                (4, 9), (4, 13), (6, 9), (6, 13)
            ]

            for hbo_ch, hbr_ch in cross_pairs:
                # PRE session
                hbo_sig = pre_filtered[:, hbo_ch]
                hbr_sig = pre_filtered[:, hbr_ch]
                corr = np.corrcoef(hbo_sig, hbr_sig)[0, 1]
                hbo_hbr_corr_pre[f'ch_{hbo_ch}_ch_{hbr_ch}'] = float(corr)

                # POST session
                hbo_sig = post_filtered[:, hbo_ch]
                hbr_sig = post_filtered[:, hbr_ch]
                corr = np.corrcoef(hbo_sig, hbr_sig)[0, 1]
                hbo_hbr_corr_post[f'ch_{hbo_ch}_ch_{hbr_ch}'] = float(corr)

            # Heart rate
            hr_pre = self.extract_heart_rate(pre_hbo)
            hr_post = self.extract_heart_rate(post_hbo)

            # Quality checks
            hbo_hbr_valid = []
            for corr_val in hbo_hbr_corr_pre.values():
                is_valid = -0.7 <= corr_val <= -0.3
                hbo_hbr_valid.append(is_valid)

            quality_checks = {
                'pre_hbo_hbr_correlations': hbo_hbr_corr_pre,
                'post_hbo_hbr_correlations': hbo_hbr_corr_post,
                'pre_heart_rate': hr_pre,
                'post_heart_rate': hr_post,
                'hbo_hbr_valid_fraction': sum(hbo_hbr_valid) / len(hbo_hbr_valid) if hbo_hbr_valid else 0.0
            }

            # Create stats dictionaries
            pre_stats = {
                'participant': participant,
                'session': 'intervention_01',
                'channel_means': pre_channel_means,
                'n_samples': len(pre_filtered),
                'duration_seconds': len(pre_filtered) / self.sampling_rate,
                'hbo_hbr_correlation': hbo_hbr_corr_pre,
                'heart_rate': hr_pre
            }

            post_stats = {
                'participant': participant,
                'session': 'intervention_final',
                'channel_means': post_channel_means,
                'n_samples': len(post_filtered),
                'duration_seconds': len(post_filtered) / self.sampling_rate,
                'hbo_hbr_correlation': hbo_hbr_corr_post,
                'heart_rate': hr_post
            }

            return {
                'participant': participant,
                'pre_stats': pre_stats,
                'post_stats': post_stats,
                'glm_betas': glm_betas,
                'data_quality': quality_checks
            }

        except Exception as e:
            print(f"Error in concatenated filter for {participant}: {e}")
            return None
