"""
Magic Leap Behavioral Data Time Series Analyzer
Multi-scale temporal analysis for AR intervention data
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Union
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import signal, stats
from scipy.interpolate import interp1d
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dataclasses import dataclass
from enum import IntEnum
import warnings
warnings.filterwarnings('ignore')


class EventType(IntEnum):
    """Event type enumeration matching C# EventLogger"""
    GAME_START = 0
    GAME_END = 1
    SESSION_START = 2
    SESSION_END = 3
    OBJECT_MOVE_START = 4  # Type_4: User starts moving an object
    OBJECT_MOVE = 5         # Type_5: Continuous object position updates
    OBJECT_MOVE_END = 6     # Type_6: User releases/stops moving object
    BIRD_RETURN = 7
    CUSTOM_EVENT = 8
    DEVICE_STATS = 9        # Type_9: Device telemetry (head/controller/eye tracking)
    TASK_UPDATE = 10        # Type_10: New task presented to user
    CORRECT_PLACEMENT = 11
    INCORRECT_PLACEMENT = 12
    SCORE_CHANGE = 13
    MULTIPLIER_CHANGE = 14
    GAME_STATE_UPDATE = 15
    TANDEM_WALKING_START = 16
    TANDEM_WALKING_END = 17
    BUTTON_PRESS = 18
    # Assessment events
    BLOCK_START = 19
    BLOCK_END = 20
    REST_START = 21
    REST_END = 22
    TRIAL_START = 23
    TRIAL_SUCCESS = 24
    TRIAL_ERROR = 25
    HOLD_START = 26
    HOLD_COMPLETE = 27


@dataclass
class TimeWindow:
    """Time window for event-aligned analysis"""
    pre: float  # seconds before event
    post: float  # seconds after event

    @property
    def total(self) -> float:
        return self.pre + self.post


class MagicLeapDataParser:
    """Parse JSONL event files and extract structured data"""

    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.participants = self._discover_participants()

    def _discover_participants(self) -> List[str]:
        """Find all participant folders"""
        return [p.name for p in self.base_path.glob("FAR*") if p.is_dir()]

    def load_session_events(self, participant: str, session: str) -> pd.DataFrame:
        """Load events from a specific session"""
        session_path = self.base_path / participant / "Intervention" / session
        events = []

        # Load all data_*.txt files
        for data_file in sorted(session_path.glob("data_*.txt")):
            with open(data_file, 'r') as f:
                for line in f:
                    try:
                        event = json.loads(line.strip())
                        events.append(event)
                    except json.JSONDecodeError:
                        continue

        if not events:
            return pd.DataFrame()

        # Convert to DataFrame
        df = pd.DataFrame(events)
        df['Timestamp'] = pd.to_datetime(df['Timestamp'])
        # Try to convert to EventType enum, but keep as int if it fails
        df['Type'] = df['Type'].apply(lambda x: EventType(x) if x in EventType._value2member_map_ else x)

        # Sort by timestamp
        df = df.sort_values('Timestamp').reset_index(drop=True)

        # Calculate relative time from session start
        if len(df) > 0:
            df['RelativeTime'] = (df['Timestamp'] - df['Timestamp'].iloc[0]).dt.total_seconds()

        return df

    def extract_continuous_metrics(self, events_df: pd.DataFrame) -> pd.DataFrame:
        """Extract continuous metrics from device stats events"""
        device_stats = events_df[events_df['Type'] == EventType.DEVICE_STATS].copy()

        if len(device_stats) == 0:
            return pd.DataFrame()

        # Extract nested data
        metrics = []
        for _, row in device_stats.iterrows():
            data = row['Data']
            metric = {
                'Timestamp': row['Timestamp'],
                'RelativeTime': row['RelativeTime'],
                # Head tracking
                'HMD_X': data.get('HMDPos', {}).get('x', np.nan),
                'HMD_Y': data.get('HMDPos', {}).get('y', np.nan),
                'HMD_Z': data.get('HMDPos', {}).get('z', np.nan),
                # Controller
                'Controller_X': data.get('DevicePos', {}).get('x', np.nan),
                'Controller_Y': data.get('DevicePos', {}).get('y', np.nan),
                'Controller_Z': data.get('DevicePos', {}).get('z', np.nan),
                'Trigger': data.get('Trigger', 0),
                # Eye tracking
                'IsTracked': data.get('EyeTracking', {}).get('IsTracked', False),
            }

            # Extract eye tracking if available
            eye_data = data.get('EyeTracking', {})
            if eye_data.get('IsTracked'):
                metric['Gaze_X'] = eye_data.get('GazeDirection', {}).get('x', np.nan)
                metric['Gaze_Y'] = eye_data.get('GazeDirection', {}).get('y', np.nan)
                metric['Gaze_Z'] = eye_data.get('GazeDirection', {}).get('z', np.nan)

                # Pupil data
                pupil_data = eye_data.get('PupilData', [])
                if pupil_data:
                    left_pupil = next((p for p in pupil_data if p['Eye'] == 'Left'), None)
                    right_pupil = next((p for p in pupil_data if p['Eye'] == 'Right'), None)
                    if left_pupil:
                        metric['PupilLeft'] = left_pupil.get('PupilDiameter', np.nan)
                    if right_pupil:
                        metric['PupilRight'] = right_pupil.get('PupilDiameter', np.nan)

            metrics.append(metric)

        return pd.DataFrame(metrics)


class EventAlignedAnalyzer:
    """Perform event-aligned analysis of continuous data"""

    def __init__(self, events_df: pd.DataFrame, continuous_df: pd.DataFrame):
        self.events = events_df
        self.continuous = continuous_df
        self.sample_rate = self._estimate_sample_rate()

    def _estimate_sample_rate(self) -> float:
        """Estimate sampling rate from continuous data"""
        if len(self.continuous) < 2:
            return 100.0  # Default

        time_diffs = self.continuous['RelativeTime'].diff().dropna()
        return 1.0 / time_diffs.median()

    def extract_event_windows(self, event_type: EventType,
                             window: TimeWindow) -> Dict[int, pd.DataFrame]:
        """Extract data windows around specific event type"""
        event_times = self.events[self.events['Type'] == event_type]['RelativeTime'].values

        windows = {}
        for i, event_time in enumerate(event_times):
            start_time = event_time - window.pre
            end_time = event_time + window.post

            # Extract window
            mask = (self.continuous['RelativeTime'] >= start_time) & \
                   (self.continuous['RelativeTime'] <= end_time)
            window_data = self.continuous[mask].copy()

            # Normalize time to event
            window_data['EventTime'] = window_data['RelativeTime'] - event_time

            windows[i] = window_data

        return windows

    def compute_event_related_average(self, event_type: EventType,
                                     window: TimeWindow,
                                     metric: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Compute event-related average for a specific metric"""
        windows = self.extract_event_windows(event_type, window)

        if not windows:
            return np.array([]), np.array([]), np.array([])

        # Interpolate to common time grid
        time_grid = np.linspace(-window.pre, window.post,
                               int(window.total * self.sample_rate))

        aligned_data = []
        for window_data in windows.values():
            if len(window_data) < 2 or metric not in window_data.columns:
                continue

            # Interpolate
            f = interp1d(window_data['EventTime'], window_data[metric],
                        kind='linear', bounds_error=False, fill_value=np.nan)
            aligned_data.append(f(time_grid))

        if not aligned_data:
            return time_grid, np.array([]), np.array([])

        aligned_data = np.array(aligned_data)

        # Compute mean and SEM
        mean = np.nanmean(aligned_data, axis=0)
        sem = stats.sem(aligned_data, axis=0, nan_policy='omit')

        return time_grid, mean, sem


class BehavioralStateDetector:
    """Detect and classify behavioral states from multi-modal data"""

    STATES = {
        'IDLE': 0,
        'SEARCHING': 1,
        'REACHING': 2,
        'MANIPULATING': 3,
        'EVALUATING': 4,
        'RECOVERING': 5
    }

    def __init__(self, continuous_df: pd.DataFrame):
        self.data = continuous_df
        self.states = None

    def detect_states(self) -> pd.Series:
        """Detect behavioral states using heuristic rules"""
        states = pd.Series(index=self.data.index, dtype=int)
        states.iloc[:] = self.STATES['IDLE']

        # Movement velocity
        if all(col in self.data.columns for col in ['Controller_X', 'Controller_Y', 'Controller_Z']):
            velocity = self._calculate_velocity()

            # State detection rules
            for i in range(len(self.data)):
                if i < 10:
                    continue

                # Recent velocity
                recent_vel = velocity.iloc[i-10:i].mean()
                trigger = self.data['Trigger'].iloc[i] if 'Trigger' in self.data.columns else 0

                if trigger > 0.5:
                    states.iloc[i] = self.STATES['MANIPULATING']
                elif recent_vel > 0.1:
                    states.iloc[i] = self.STATES['REACHING']
                elif recent_vel > 0.02:
                    states.iloc[i] = self.STATES['SEARCHING']
                else:
                    states.iloc[i] = self.STATES['IDLE']

        self.states = states
        return states

    def _calculate_velocity(self) -> pd.Series:
        """Calculate controller velocity"""
        pos_cols = ['Controller_X', 'Controller_Y', 'Controller_Z']
        positions = self.data[pos_cols].values

        # Calculate differences
        diffs = np.diff(positions, axis=0)
        velocities = np.sqrt(np.sum(diffs**2, axis=1))

        # Pad to match original length
        velocities = np.concatenate([[0], velocities])

        return pd.Series(velocities, index=self.data.index)

    def compute_state_transitions(self) -> pd.DataFrame:
        """Compute state transition probability matrix"""
        if self.states is None:
            self.detect_states()

        # Count transitions
        n_states = len(self.STATES)
        transitions = np.zeros((n_states, n_states))

        for i in range(len(self.states) - 1):
            from_state = self.states.iloc[i]
            to_state = self.states.iloc[i + 1]
            transitions[from_state, to_state] += 1

        # Normalize to probabilities
        row_sums = transitions.sum(axis=1, keepdims=True)
        row_sums[row_sums == 0] = 1  # Avoid division by zero
        transition_probs = transitions / row_sums

        # Create DataFrame
        state_names = list(self.STATES.keys())
        return pd.DataFrame(transition_probs,
                          index=state_names,
                          columns=state_names)


class LongitudinalTracker:
    """Track performance metrics across sessions"""

    def __init__(self, base_path: str):
        self.parser = MagicLeapDataParser(base_path)
        self.session_metrics = {}

    def analyze_participant(self, participant: str) -> pd.DataFrame:
        """Analyze all sessions for a participant"""
        intervention_path = Path(self.parser.base_path) / participant / "Intervention"
        sessions = sorted([s.name for s in intervention_path.glob("I*") if s.is_dir()])

        metrics = []
        for session in sessions:
            session_num = int(session[1:])  # Extract session number

            # Load session data
            events = self.parser.load_session_events(participant, session)
            if len(events) == 0:
                continue

            # Calculate session metrics
            metric = {
                'Participant': participant,
                'Session': session_num,
                'Duration': events['RelativeTime'].iloc[-1] if len(events) > 0 else 0,
                'NumEvents': len(events),
                'NumTasks': len(events[events['Type'] == EventType.TASK_UPDATE]),
                'NumCorrect': len(events[events['Type'] == EventType.CORRECT_PLACEMENT]),
                'NumErrors': len(events[events['Type'] == EventType.INCORRECT_PLACEMENT]),
            }

            # Calculate success rate
            total_trials = metric['NumCorrect'] + metric['NumErrors']
            metric['SuccessRate'] = metric['NumCorrect'] / total_trials if total_trials > 0 else 0

            # Calculate average inter-task interval
            task_times = events[events['Type'] == EventType.TASK_UPDATE]['RelativeTime'].values
            if len(task_times) > 1:
                metric['AvgTaskInterval'] = np.mean(np.diff(task_times))
            else:
                metric['AvgTaskInterval'] = np.nan

            metrics.append(metric)

        return pd.DataFrame(metrics)

    def compare_participants(self, participants: List[str]) -> pd.DataFrame:
        """Compare metrics across multiple participants"""
        all_metrics = []
        for participant in participants:
            participant_metrics = self.analyze_participant(participant)
            all_metrics.append(participant_metrics)

        return pd.concat(all_metrics, ignore_index=True) if all_metrics else pd.DataFrame()


class TimeSeriesVisualizer:
    """Create various time series visualizations"""

    @staticmethod
    def plot_event_timeline(events_df: pd.DataFrame, figsize=(15, 8)):
        """Create event timeline visualization"""
        fig, axes = plt.subplots(2, 1, figsize=figsize, height_ratios=[3, 1])

        # Main timeline
        ax1 = axes[0]
        event_types = events_df['Type'].unique()
        colors = plt.cm.tab20(np.linspace(0, 1, len(event_types)))

        for i, event_type in enumerate(event_types):
            event_times = events_df[events_df['Type'] == event_type]['RelativeTime'].values
            y_pos = [i] * len(event_times)
            ax1.scatter(event_times, y_pos, c=[colors[i]], label=event_type.name, alpha=0.6)

        ax1.set_yticks(range(len(event_types)))
        ax1.set_yticklabels([e.name for e in event_types])
        ax1.set_xlabel('Time (seconds)')
        ax1.set_title('Event Timeline')
        ax1.grid(True, alpha=0.3)

        # Event density
        ax2 = axes[1]
        bins = np.linspace(0, events_df['RelativeTime'].max(), 100)
        ax2.hist(events_df['RelativeTime'], bins=bins, alpha=0.7)
        ax2.set_xlabel('Time (seconds)')
        ax2.set_ylabel('Event Count')
        ax2.set_title('Event Density')
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        return fig

    @staticmethod
    def plot_event_related_average(time_grid: np.ndarray, mean: np.ndarray,
                                  sem: np.ndarray, event_name: str,
                                  metric_name: str):
        """Plot event-related average with confidence interval"""
        fig, ax = plt.subplots(figsize=(10, 6))

        # Plot mean
        ax.plot(time_grid, mean, 'b-', linewidth=2, label='Mean')

        # Plot confidence interval
        ax.fill_between(time_grid, mean - sem, mean + sem,
                        alpha=0.3, color='blue', label='±SEM')

        # Mark event time
        ax.axvline(x=0, color='red', linestyle='--', label='Event')

        ax.set_xlabel('Time from Event (seconds)')
        ax.set_ylabel(metric_name)
        ax.set_title(f'Event-Related Average: {event_name}')
        ax.legend()
        ax.grid(True, alpha=0.3)

        return fig

    @staticmethod
    def plot_longitudinal_progression(metrics_df: pd.DataFrame):
        """Plot performance progression across sessions"""
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Success Rate', 'Task Count',
                          'Error Rate', 'Average Task Interval')
        )

        participants = metrics_df['Participant'].unique()
        colors = plt.cm.tab10(np.linspace(0, 1, len(participants)))

        for i, participant in enumerate(participants):
            p_data = metrics_df[metrics_df['Participant'] == participant]

            # Success rate
            fig.add_trace(
                go.Scatter(x=p_data['Session'], y=p_data['SuccessRate'],
                          mode='lines+markers', name=participant,
                          line=dict(color=f'rgba{tuple(colors[i][:3])}, 0.8)'),
                          showlegend=True),
                row=1, col=1
            )

            # Task count
            fig.add_trace(
                go.Scatter(x=p_data['Session'], y=p_data['NumTasks'],
                          mode='lines+markers', name=participant,
                          line=dict(color=f'rgba{tuple(colors[i][:3])}, 0.8)'),
                          showlegend=False),
                row=1, col=2
            )

            # Error rate
            error_rate = p_data['NumErrors'] / (p_data['NumCorrect'] + p_data['NumErrors'])
            fig.add_trace(
                go.Scatter(x=p_data['Session'], y=error_rate,
                          mode='lines+markers', name=participant,
                          line=dict(color=f'rgba{tuple(colors[i][:3])}, 0.8)'),
                          showlegend=False),
                row=2, col=1
            )

            # Task interval
            fig.add_trace(
                go.Scatter(x=p_data['Session'], y=p_data['AvgTaskInterval'],
                          mode='lines+markers', name=participant,
                          line=dict(color=f'rgba{tuple(colors[i][:3])}, 0.8)'),
                          showlegend=False),
                row=2, col=2
            )

        # Update layout
        fig.update_xaxes(title_text="Session", row=2, col=1)
        fig.update_xaxes(title_text="Session", row=2, col=2)
        fig.update_yaxes(title_text="Success Rate", row=1, col=1)
        fig.update_yaxes(title_text="Count", row=1, col=2)
        fig.update_yaxes(title_text="Error Rate", row=2, col=1)
        fig.update_yaxes(title_text="Seconds", row=2, col=2)

        fig.update_layout(height=800, title_text="Longitudinal Performance Progression")

        return fig

    @staticmethod
    def plot_state_transitions(transition_matrix: pd.DataFrame):
        """Plot state transition matrix as heatmap"""
        fig, ax = plt.subplots(figsize=(8, 6))

        sns.heatmap(transition_matrix, annot=True, fmt='.2f',
                   cmap='YlOrRd', cbar_kws={'label': 'Probability'})

        ax.set_title('Behavioral State Transition Probabilities')
        ax.set_xlabel('To State')
        ax.set_ylabel('From State')

        return fig


class MultiScaleAnalyzer:
    """Perform multi-scale temporal analysis"""

    def __init__(self, continuous_df: pd.DataFrame):
        self.data = continuous_df
        self.scales = {
            'micro': (0.01, 1),    # 10ms - 1s
            'meso': (1, 60),       # 1s - 60s
            'macro': (60, 600),    # 1min - 10min
        }

    def analyze_scale(self, scale_name: str, metric: str) -> Dict:
        """Analyze patterns at specific temporal scale"""
        if scale_name not in self.scales:
            raise ValueError(f"Unknown scale: {scale_name}")

        min_period, max_period = self.scales[scale_name]

        if metric not in self.data.columns:
            return {}

        # Remove NaN values
        clean_data = self.data[metric].dropna()

        if len(clean_data) < 10:
            return {}

        # Spectral analysis
        fs = 100  # Assumed sample rate
        freqs, psd = signal.welch(clean_data, fs=fs, nperseg=min(len(clean_data), int(fs*max_period)))

        # Find dominant frequencies in scale range
        freq_mask = (freqs >= 1/max_period) & (freqs <= 1/min_period)
        scale_freqs = freqs[freq_mask]
        scale_psd = psd[freq_mask]

        if len(scale_freqs) == 0:
            return {}

        # Find peaks
        peaks, properties = signal.find_peaks(scale_psd, height=np.mean(scale_psd))

        dominant_freqs = scale_freqs[peaks] if len(peaks) > 0 else []
        dominant_periods = 1/dominant_freqs if len(dominant_freqs) > 0 else []

        return {
            'scale': scale_name,
            'metric': metric,
            'dominant_frequencies': dominant_freqs.tolist(),
            'dominant_periods': dominant_periods.tolist(),
            'mean_power': np.mean(scale_psd),
            'peak_power': np.max(scale_psd) if len(scale_psd) > 0 else 0
        }


def main_analysis_demo():
    """Demonstration of analysis pipeline"""

    # Initialize
    base_path = "/Users/anthonymachula/Documents/Flight"
    parser = MagicLeapDataParser(base_path)

    print(f"Found participants: {parser.participants}")

    # Example: Analyze one session
    if 'FAR6' in parser.participants:
        print("\n=== Analyzing FAR6 Session I1 ===")

        # Load data
        events = parser.load_session_events('FAR6', 'I1')
        continuous = parser.extract_continuous_metrics(events)

        print(f"Loaded {len(events)} events")
        print(f"Extracted {len(continuous)} continuous samples")

        if len(events) > 0:
            # Event timeline
            fig = TimeSeriesVisualizer.plot_event_timeline(events)
            plt.savefig('behavioral_analysis/event_timeline.png')
            print("Saved event timeline plot")

        if len(continuous) > 0:
            # State detection
            state_detector = BehavioralStateDetector(continuous)
            states = state_detector.detect_states()
            transitions = state_detector.compute_state_transitions()

            print("\nState Transition Matrix:")
            print(transitions)

            # Save transition plot
            fig = TimeSeriesVisualizer.plot_state_transitions(transitions)
            plt.savefig('behavioral_analysis/state_transitions.png')

        # Event-aligned analysis
        if len(events) > 0 and len(continuous) > 0:
            analyzer = EventAlignedAnalyzer(events, continuous)

            # Example: Task update aligned analysis
            window = TimeWindow(pre=2.0, post=5.0)
            time_grid, mean, sem = analyzer.compute_event_related_average(
                EventType.TASK_UPDATE, window, 'HMD_Y'
            )

            if len(mean) > 0:
                fig = TimeSeriesVisualizer.plot_event_related_average(
                    time_grid, mean, sem, 'Task Update', 'Head Height (Y)'
                )
                plt.savefig('behavioral_analysis/event_related_average.png')
                print("Saved event-related average plot")

    # Longitudinal analysis
    print("\n=== Longitudinal Analysis ===")
    tracker = LongitudinalTracker(base_path)

    # Analyze available participants
    available = [p for p in ['FAR6', 'FAR7', 'FAR8'] if p in parser.participants]

    if available:
        all_metrics = tracker.compare_participants(available)

        if len(all_metrics) > 0:
            print(f"\nSession metrics summary:")
            print(all_metrics.groupby('Participant')[['SuccessRate', 'NumTasks']].mean())

            # Plot progression
            fig = TimeSeriesVisualizer.plot_longitudinal_progression(all_metrics)
            fig.write_html('behavioral_analysis/longitudinal_progression.html')
            print("Saved longitudinal progression plot")


if __name__ == "__main__":
    main_analysis_demo()