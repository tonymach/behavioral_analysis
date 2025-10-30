"""
fNIRS Data Extraction from XDF Files

Extracts HbO2 and HHb metrics from OxySoft fNIRS data recorded via LabRecorder.
Follows processing pipeline from literature (Holtzer et al., 2011; Pinti et al., 2020).

Data structure:
- 16 channels: 8 HbO2 + 8 HHb
- Side 1 (Rx1): Channels 0-7 (Tx1-4)
- Side 2 (Rx2): Channels 8-15 (Tx5-8)
- Sampling rate: 50 Hz
- Units: micromolar (μM)

Processing steps:
1. Load XDF files
2. Apply low-pass filter (0.1 Hz cutoff)
3. Calculate mean HbO2/HHb by side
4. Extract session-level metrics
"""

import pyxdf
import numpy as np
import pandas as pd
from pathlib import Path
from scipy import signal
from scipy.stats import zscore
import warnings
warnings.filterwarnings('ignore')


# Participant list
PARTICIPANTS = ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR5', 'FAR6', 'FAR7', 'FAR8']

# Session types
SESSION_TYPES = {
    'baseline': 'baseline.xdf',
    'assessment_01': 'assessment_01.xdf',
    'assessment_final': 'assessment_final.xdf',
    'intervention_01': 'intervention_01.xdf',
    'intervention_final': 'intervention_final.xdf'
}

# Channel mapping
CHANNEL_MAP = {
    'side1_hbo2_channels': [0, 2, 4, 6],      # Rx1-Tx1/2/3/4 O2Hb
    'side1_hhb_channels': [1, 3, 5, 7],       # Rx1-Tx1/2/3/4 HHb
    'side2_hbo2_channels': [8, 10, 12, 14],   # Rx2-Tx5/6/7/8 O2Hb
    'side2_hhb_channels': [9, 11, 13, 15]     # Rx2-Tx5/6/7/8 HHb
}


def load_fnirs_stream(xdf_path):
    """
    Load fNIRS data from XDF file

    Returns:
        data: (n_samples, 16) array of HbO2/HHb concentrations
        timestamps: (n_samples,) array of timestamps
        sampling_rate: float
    """
    data, header = pyxdf.load_xdf(str(xdf_path), verbose=False)

    # Find OxySoft NIRS stream
    fnirs_stream = None
    for stream in data:
        if stream['info']['name'][0] == 'OxySoft' and stream['info']['type'][0] == 'NIRS':
            fnirs_stream = stream
            break

    if fnirs_stream is None:
        raise ValueError(f"No fNIRS stream found in {xdf_path}")

    time_series = fnirs_stream['time_series']
    timestamps = fnirs_stream['time_stamps']
    sampling_rate = float(fnirs_stream['info']['nominal_srate'][0])

    return time_series, timestamps, sampling_rate


def apply_lowpass_filter(data, sampling_rate, cutoff=0.1, order=4):
    """
    Apply Butterworth low-pass filter to remove high-frequency noise

    Args:
        data: (n_samples, n_channels) array
        sampling_rate: Hz
        cutoff: Hz (default 0.1 to remove heart rate ~1 Hz)
        order: filter order

    Returns:
        filtered_data: (n_samples, n_channels) array
    """
    nyquist = sampling_rate / 2
    normalized_cutoff = cutoff / nyquist

    b, a = signal.butter(order, normalized_cutoff, btype='low')

    # Filter each channel
    filtered_data = np.zeros_like(data)
    for i in range(data.shape[1]):
        filtered_data[:, i] = signal.filtfilt(b, a, data[:, i])

    return filtered_data


def calculate_metrics(data, timestamps):
    """
    Calculate fNIRS metrics from filtered data

    Args:
        data: (n_samples, 16) filtered array
        timestamps: (n_samples,) timestamps

    Returns:
        dict of metrics
    """
    duration = timestamps[-1] - timestamps[0]

    metrics = {
        'duration_sec': duration,
        'n_samples': len(timestamps),
    }

    # Side 1 (Rx1) metrics
    side1_hbo2 = data[:, CHANNEL_MAP['side1_hbo2_channels']]
    side1_hhb = data[:, CHANNEL_MAP['side1_hhb_channels']]

    metrics['side1_hbo2_mean'] = np.mean(side1_hbo2)
    metrics['side1_hbo2_std'] = np.std(side1_hbo2)
    metrics['side1_hbo2_auc'] = np.trapz(np.mean(side1_hbo2, axis=1), timestamps)

    metrics['side1_hhb_mean'] = np.mean(side1_hhb)
    metrics['side1_hhb_std'] = np.std(side1_hhb)
    metrics['side1_hhb_auc'] = np.trapz(np.mean(side1_hhb, axis=1), timestamps)

    # Side 2 (Rx2) metrics
    side2_hbo2 = data[:, CHANNEL_MAP['side2_hbo2_channels']]
    side2_hhb = data[:, CHANNEL_MAP['side2_hhb_channels']]

    metrics['side2_hbo2_mean'] = np.mean(side2_hbo2)
    metrics['side2_hbo2_std'] = np.std(side2_hbo2)
    metrics['side2_hbo2_auc'] = np.trapz(np.mean(side2_hbo2, axis=1), timestamps)

    metrics['side2_hhb_mean'] = np.mean(side2_hhb)
    metrics['side2_hhb_std'] = np.std(side2_hhb)
    metrics['side2_hhb_auc'] = np.trapz(np.mean(side2_hhb, axis=1), timestamps)

    # Overall dlPFC (average both sides)
    all_hbo2 = data[:, CHANNEL_MAP['side1_hbo2_channels'] + CHANNEL_MAP['side2_hbo2_channels']]
    all_hhb = data[:, CHANNEL_MAP['side1_hhb_channels'] + CHANNEL_MAP['side2_hhb_channels']]

    metrics['dlpfc_hbo2_mean'] = np.mean(all_hbo2)
    metrics['dlpfc_hbo2_std'] = np.std(all_hbo2)
    metrics['dlpfc_hbo2_auc'] = np.trapz(np.mean(all_hbo2, axis=1), timestamps)

    metrics['dlpfc_hhb_mean'] = np.mean(all_hhb)
    metrics['dlpfc_hhb_std'] = np.std(all_hhb)
    metrics['dlpfc_hhb_auc'] = np.trapz(np.mean(all_hhb, axis=1), timestamps)

    # Lateralization index: (Side2 - Side1) / (Side2 + Side1)
    side1_mean = metrics['side1_hbo2_mean']
    side2_mean = metrics['side2_hbo2_mean']
    if (side1_mean + side2_mean) != 0:
        metrics['hbo2_lateralization_index'] = (side2_mean - side1_mean) / (abs(side2_mean) + abs(side1_mean))
    else:
        metrics['hbo2_lateralization_index'] = 0

    return metrics


def process_participant_session(participant, session_type, base_path='FAR_Organized'):
    """
    Process a single session for a participant

    Args:
        participant: e.g., 'FAR1'
        session_type: e.g., 'baseline', 'assessment_01', etc.
        base_path: path to FAR_Organized folder

    Returns:
        dict of metrics or None if file doesn't exist
    """
    xdf_filename = SESSION_TYPES.get(session_type)
    if xdf_filename is None:
        return None

    xdf_path = Path(base_path) / participant / xdf_filename

    if not xdf_path.exists():
        print(f"  ⚠️  {participant}/{xdf_filename} not found")
        return None

    try:
        # Load data
        data, timestamps, sampling_rate = load_fnirs_stream(xdf_path)

        # Apply filtering
        filtered_data = apply_lowpass_filter(data, sampling_rate, cutoff=0.1)

        # Calculate metrics
        metrics = calculate_metrics(filtered_data, timestamps)

        # Add metadata
        metrics['participant'] = participant
        metrics['session_type'] = session_type
        metrics['sampling_rate'] = sampling_rate

        print(f"  ✓ {participant}/{xdf_filename}: {metrics['duration_sec']:.1f}s, {metrics['n_samples']} samples")

        return metrics

    except Exception as e:
        print(f"  ❌ {participant}/{xdf_filename}: {str(e)}")
        return None


def extract_all_fnirs_data(base_path='FAR_Organized'):
    """
    Extract fNIRS metrics for all participants and sessions

    Returns:
        DataFrame with all metrics
    """
    all_metrics = []

    print("Extracting fNIRS data from XDF files...")
    print("=" * 80)

    for participant in PARTICIPANTS:
        print(f"\n{participant}:")

        for session_type in SESSION_TYPES.keys():
            metrics = process_participant_session(participant, session_type, base_path)
            if metrics is not None:
                all_metrics.append(metrics)

    # Convert to DataFrame
    df = pd.DataFrame(all_metrics)

    print("\n" + "=" * 80)
    print(f"Extracted {len(df)} sessions from {df['participant'].nunique()} participants")

    return df


def calculate_change_scores(df):
    """
    Calculate change scores relative to baseline

    Args:
        df: DataFrame from extract_all_fnirs_data()

    Returns:
        DataFrame with change scores added
    """
    change_df = df.copy()

    # For each participant, calculate changes relative to baseline
    for participant in df['participant'].unique():
        p_data = df[df['participant'] == participant]

        # Get baseline metrics
        baseline = p_data[p_data['session_type'] == 'baseline']

        if baseline.empty:
            continue

        baseline_side1_hbo2 = baseline['side1_hbo2_mean'].values[0]
        baseline_side2_hbo2 = baseline['side2_hbo2_mean'].values[0]
        baseline_dlpfc_hbo2 = baseline['dlpfc_hbo2_mean'].values[0]

        # Calculate changes for all sessions
        for idx in p_data.index:
            change_df.loc[idx, 'side1_hbo2_change_from_baseline'] = df.loc[idx, 'side1_hbo2_mean'] - baseline_side1_hbo2
            change_df.loc[idx, 'side2_hbo2_change_from_baseline'] = df.loc[idx, 'side2_hbo2_mean'] - baseline_side2_hbo2
            change_df.loc[idx, 'dlpfc_hbo2_change_from_baseline'] = df.loc[idx, 'dlpfc_hbo2_mean'] - baseline_dlpfc_hbo2

            # Percent change
            if baseline_dlpfc_hbo2 != 0:
                change_df.loc[idx, 'dlpfc_hbo2_percent_change'] = ((df.loc[idx, 'dlpfc_hbo2_mean'] - baseline_dlpfc_hbo2) / abs(baseline_dlpfc_hbo2)) * 100
            else:
                change_df.loc[idx, 'dlpfc_hbo2_percent_change'] = 0

    return change_df


if __name__ == '__main__':
    # Extract all fNIRS data
    fnirs_df = extract_all_fnirs_data()

    # Calculate change scores
    fnirs_df = calculate_change_scores(fnirs_df)

    # Save to CSV
    output_path = Path('behavioral_analysis/data/clinical/fnirs_dlpfc_metrics.csv')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fnirs_df.to_csv(output_path, index=False)

    print(f"\n✓ Saved fNIRS metrics to {output_path}")

    # Display summary
    print("\n" + "=" * 80)
    print("fNIRS Data Summary:")
    print("-" * 80)
    print(fnirs_df.groupby('session_type')[['dlpfc_hbo2_mean', 'side1_hbo2_mean', 'side2_hbo2_mean']].describe())
