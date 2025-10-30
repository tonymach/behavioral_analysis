"""
Sliding window analysis to detect movement-related fNIRS artifacts

Approach:
1. Load HMD movement and fNIRS data simultaneously
2. Calculate sliding window correlations (movement × fNIRS)
3. Identify contaminated time periods (high correlation)
4. Option to exclude or regress out movement effects

Author: Claude (Anthropic)
Date: 2025-10-14
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
from scipy import signal, stats
import matplotlib.pyplot as plt
import pyxdf

def load_session_data(participant: str, session: str):
    """Load HMD and fNIRS streams from XDF file"""
    base_path = Path(f'/Users/anthonymachula/Documents/Flight/{participant}/VR')
    xdf_files = list(base_path.glob(f'{session}*.xdf'))

    if len(xdf_files) == 0:
        return None, None

    streams, header = pyxdf.load_xdf(str(xdf_files[0]))

    hmd_stream = None
    fnirs_stream = None

    for stream in streams:
        stream_name = stream['info']['name'][0].lower()
        if 'hmd' in stream_name or 'unity' in stream_name:
            hmd_stream = stream
        elif 'artinis' in stream_name or 'nirs' in stream_name or 'oxy' in stream_name:
            fnirs_stream = stream

    return hmd_stream, fnirs_stream

def calculate_hmd_speed(hmd_data, timestamps):
    """Calculate instantaneous HMD speed (position change)"""
    # Position is typically first 3 columns (x, y, z)
    position = hmd_data[:, :3]

    # Calculate velocity (change in position / time)
    dt = np.diff(timestamps)
    velocity = np.diff(position, axis=0) / dt[:, np.newaxis]

    # Speed = magnitude of velocity vector
    speed = np.linalg.norm(velocity, axis=1)

    return speed

def sliding_window_correlation(signal1, signal2, window_size, step_size=1):
    """
    Calculate correlation between two signals in sliding windows

    Args:
        signal1: First signal (e.g., HMD speed)
        signal2: Second signal (e.g., fNIRS HbO)
        window_size: Number of samples per window
        step_size: Step size between windows

    Returns:
        correlations: Array of correlation coefficients
        window_centers: Time indices for each window center
    """
    n_samples = min(len(signal1), len(signal2))
    correlations = []
    window_centers = []

    for start in range(0, n_samples - window_size, step_size):
        end = start + window_size

        window1 = signal1[start:end]
        window2 = signal2[start:end]

        # Calculate Pearson correlation
        if np.std(window1) > 0 and np.std(window2) > 0:
            r, _ = stats.pearsonr(window1, window2)
            correlations.append(r)
            window_centers.append(start + window_size // 2)

    return np.array(correlations), np.array(window_centers)

def detect_movement_artifacts(hmd_speed, fnirs_channel,
                              window_seconds=10,
                              sampling_rate_hmd=90,
                              sampling_rate_fnirs=50,
                              threshold=0.5):
    """
    Detect time periods with high movement-fNIRS correlation

    Args:
        hmd_speed: HMD speed time series
        fnirs_channel: fNIRS channel time series
        window_seconds: Window size in seconds
        sampling_rate_hmd: HMD sampling rate
        sampling_rate_fnirs: fNIRS sampling rate
        threshold: Correlation threshold (|r| > threshold = artifact)

    Returns:
        artifact_windows: Boolean array (True = contaminated)
        correlations: Correlation in each window
    """
    # Resample to match rates (downsample to lower rate)
    target_rate = min(sampling_rate_hmd, sampling_rate_fnirs)

    if sampling_rate_hmd > target_rate:
        hmd_speed = signal.resample(hmd_speed,
                                    int(len(hmd_speed) * target_rate / sampling_rate_hmd))

    if sampling_rate_fnirs > target_rate:
        fnirs_channel = signal.resample(fnirs_channel,
                                        int(len(fnirs_channel) * target_rate / sampling_rate_fnirs))

    # Match lengths
    min_len = min(len(hmd_speed), len(fnirs_channel))
    hmd_speed = hmd_speed[:min_len]
    fnirs_channel = fnirs_channel[:min_len]

    # Calculate sliding window correlations
    window_size = int(window_seconds * target_rate)
    step_size = int(window_size // 2)  # 50% overlap

    correlations, window_centers = sliding_window_correlation(
        hmd_speed, fnirs_channel, window_size, step_size
    )

    # Identify artifact windows
    artifact_windows = np.abs(correlations) > threshold

    return artifact_windows, correlations, window_centers

def analyze_participant(participant: str, session: str):
    """Analyze movement artifacts for one session"""
    print(f"\n{'='*80}")
    print(f"Participant: {participant} | Session: {session}")
    print(f"{'='*80}")

    # Load data
    hmd_stream, fnirs_stream = load_session_data(participant, session)

    if hmd_stream is None or fnirs_stream is None:
        print("  ❌ Failed to load data")
        return None

    # Extract data
    hmd_data = np.array(hmd_stream['time_series'])
    hmd_timestamps = np.array(hmd_stream['time_stamps'])
    fnirs_data = np.array(fnirs_stream['time_series'])
    fnirs_timestamps = np.array(fnirs_stream['time_stamps'])

    # Calculate HMD speed
    hmd_speed = calculate_hmd_speed(hmd_data, hmd_timestamps)

    # Analyze each fNIRS channel (first 8 = HbO)
    results = {}

    for ch_idx in range(min(8, fnirs_data.shape[1])):
        fnirs_channel = fnirs_data[:, ch_idx]

        # Detect artifacts
        artifact_windows, correlations, window_centers = detect_movement_artifacts(
            hmd_speed, fnirs_channel,
            window_seconds=10,
            sampling_rate_hmd=90,
            sampling_rate_fnirs=50,
            threshold=0.5
        )

        # Calculate percentage of contaminated windows
        pct_contaminated = 100 * np.sum(artifact_windows) / len(artifact_windows)

        # Average correlation magnitude
        avg_abs_corr = np.mean(np.abs(correlations))

        results[f'ch_{ch_idx}'] = {
            'pct_contaminated': pct_contaminated,
            'avg_abs_correlation': avg_abs_corr,
            'max_correlation': np.max(np.abs(correlations)),
            'n_windows': len(correlations),
            'n_contaminated': np.sum(artifact_windows)
        }

        print(f"  Ch{ch_idx}: {pct_contaminated:.1f}% contaminated | "
              f"avg |r|={avg_abs_corr:.3f} | max |r|={results[f'ch_{ch_idx}']['max_correlation']:.3f}")

    return results

def main():
    print("=" * 80)
    print("Movement Artifact Detection - Sliding Window Analysis")
    print("=" * 80)
    print()
    print("METHOD:")
    print("1. Load HMD movement (position → velocity → speed)")
    print("2. Load fNIRS data (8 HbO channels)")
    print("3. Sliding window correlation (10-second windows, 50% overlap)")
    print("4. Flag windows with |r| > 0.5 as movement-contaminated")
    print("5. Report % contaminated for each channel\n")

    participants = ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR6', 'FAR7', 'FAR8']
    sessions = ['intervention_01', 'intervention_final']

    all_results = []

    for participant in participants:
        for session in sessions:
            result = analyze_participant(participant, session)
            if result:
                result['participant'] = participant
                result['session'] = session
                all_results.append(result)

    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)

    if len(all_results) > 0:
        print(f"\nAnalyzed {len(all_results)} sessions")
        print("\nInterpretation:")
        print("  0-20% contaminated: Clean data ✓")
        print("  20-40% contaminated: Moderate artifacts ⚠️")
        print("  >40% contaminated: Heavy contamination ❌")
        print("\nNext steps:")
        print("  - If contamination is LOW: Use raw data as-is")
        print("  - If contamination is MODERATE: Add movement regressors to GLM")
        print("  - If contamination is HIGH: Consider low-pass filtering (<1 Hz)")

if __name__ == '__main__':
    main()
