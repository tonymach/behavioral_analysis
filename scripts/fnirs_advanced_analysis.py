"""
Advanced fNIRS Analysis Pipeline with Visualization

Follows methodology from literature with visual validation at each step:
1. Load raw XDF data
2. Apply low-pass filtering (0.1 Hz)
3. Calculate AUC metrics
4. Visualize data quality and processing steps

"""

import pyxdf
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from scipy import signal
import seaborn as sns

sns.set_style("whitegrid")


def load_and_visualize_raw(xdf_path, participant, session_type):
    """
    Step 1: Load raw fNIRS data and visualize
    """
    print(f"\n{'='*80}")
    print(f"STEP 1: Loading {participant} - {session_type}")
    print(f"{'='*80}")

    data, header = pyxdf.load_xdf(str(xdf_path), verbose=False)

    # Find fNIRS stream
    fnirs_stream = None
    for stream in data:
        if stream['info']['name'][0] == 'OxySoft' and stream['info']['type'][0] == 'NIRS':
            fnirs_stream = stream
            break

    if fnirs_stream is None:
        raise ValueError(f"No fNIRS stream found")

    time_series = fnirs_stream['time_series']
    timestamps = fnirs_stream['time_stamps']
    sampling_rate = float(fnirs_stream['info']['nominal_srate'][0])

    duration = timestamps[-1] - timestamps[0]

    print(f"✓ Loaded successfully")
    print(f"  Duration: {duration:.1f} seconds ({duration/60:.1f} minutes)")
    print(f"  Samples: {len(timestamps)}")
    print(f"  Sampling rate: {sampling_rate} Hz")
    print(f"  Channels: {time_series.shape[1]} (8 HbO2 + 8 HHb)")

    # Visualize raw data
    fig, axes = plt.subplots(3, 1, figsize=(14, 10))

    # Plot 1: All HbO2 channels (even indices)
    hbo2_channels = time_series[:, [0, 2, 4, 6, 8, 10, 12, 14]]
    for i in range(hbo2_channels.shape[1]):
        axes[0].plot(timestamps - timestamps[0], hbo2_channels[:, i], alpha=0.6, label=f'Ch{i*2}')
    axes[0].set_title(f'Raw HbO2 Signal - {participant} {session_type}', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('HbO2 (μM)')
    axes[0].legend(ncol=4, fontsize=8)
    axes[0].grid(True, alpha=0.3)

    # Plot 2: All HHb channels (odd indices)
    hhb_channels = time_series[:, [1, 3, 5, 7, 9, 11, 13, 15]]
    for i in range(hhb_channels.shape[1]):
        axes[1].plot(timestamps - timestamps[0], hhb_channels[:, i], alpha=0.6, label=f'Ch{i*2+1}')
    axes[1].set_title(f'Raw HHb Signal - {participant} {session_type}', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('HHb (μM)')
    axes[1].legend(ncol=4, fontsize=8)
    axes[1].grid(True, alpha=0.3)

    # Plot 3: Mean HbO2 across all channels
    mean_hbo2 = hbo2_channels.mean(axis=1)
    axes[2].plot(timestamps - timestamps[0], mean_hbo2, 'b-', linewidth=2)
    axes[2].set_title(f'Mean dlPFC HbO2 (all 8 channels) - {participant} {session_type}', fontsize=12, fontweight='bold')
    axes[2].set_xlabel('Time (seconds)')
    axes[2].set_ylabel('Mean HbO2 (μM)')
    axes[2].grid(True, alpha=0.3)

    plt.tight_layout()

    # Save figure
    output_dir = Path('behavioral_analysis/outputs/fnirs_qc')
    output_dir.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_dir / f'{participant}_{session_type}_01_raw.png', dpi=150, bbox_inches='tight')
    print(f"✓ Saved visualization: {output_dir / f'{participant}_{session_type}_01_raw.png'}")
    plt.close()

    return time_series, timestamps, sampling_rate


def apply_filtering_and_visualize(time_series, timestamps, sampling_rate, participant, session_type):
    """
    Step 2: Apply low-pass filter and visualize before/after
    """
    print(f"\n{'='*80}")
    print(f"STEP 2: Applying Low-Pass Filter (0.1 Hz cutoff)")
    print(f"{'='*80}")

    # Filter parameters
    cutoff = 0.1  # Hz
    order = 4
    nyquist = sampling_rate / 2
    normalized_cutoff = cutoff / nyquist

    b, a = signal.butter(order, normalized_cutoff, btype='low')

    # Apply filter to each channel
    filtered_data = np.zeros_like(time_series)
    for i in range(time_series.shape[1]):
        filtered_data[:, i] = signal.filtfilt(b, a, time_series[:, i])

    print(f"✓ Filter applied successfully")
    print(f"  Filter type: Butterworth low-pass")
    print(f"  Cutoff: {cutoff} Hz (removes heart rate ~1 Hz)")
    print(f"  Order: {order}")

    # Visualize filtering effect
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    # Extract HbO2 and HHb channels
    raw_hbo2 = time_series[:, [0, 2, 4, 6, 8, 10, 12, 14]]
    filtered_hbo2 = filtered_data[:, [0, 2, 4, 6, 8, 10, 12, 14]]
    raw_hhb = time_series[:, [1, 3, 5, 7, 9, 11, 13, 15]]
    filtered_hhb = filtered_data[:, [1, 3, 5, 7, 9, 11, 13, 15]]

    # Mean signals
    raw_mean_hbo2 = raw_hbo2.mean(axis=1)
    filtered_mean_hbo2 = filtered_hbo2.mean(axis=1)
    raw_mean_hhb = raw_hhb.mean(axis=1)
    filtered_mean_hhb = filtered_hhb.mean(axis=1)

    time_axis = timestamps - timestamps[0]

    # Plot HbO2 - Full time series
    axes[0, 0].plot(time_axis, raw_mean_hbo2, 'r-', alpha=0.5, linewidth=1, label='Raw')
    axes[0, 0].plot(time_axis, filtered_mean_hbo2, 'b-', linewidth=2, label='Filtered')
    axes[0, 0].set_title('HbO2 - Before/After Filtering (Full Session)', fontweight='bold')
    axes[0, 0].set_ylabel('HbO2 (μM)')
    axes[0, 0].legend()
    axes[0, 0].grid(True, alpha=0.3)

    # Plot HbO2 - Zoomed (first 60 seconds)
    zoom_samples = int(60 * sampling_rate)
    axes[0, 1].plot(time_axis[:zoom_samples], raw_mean_hbo2[:zoom_samples], 'r-', alpha=0.5, linewidth=1, label='Raw')
    axes[0, 1].plot(time_axis[:zoom_samples], filtered_mean_hbo2[:zoom_samples], 'b-', linewidth=2, label='Filtered')
    axes[0, 1].set_title('HbO2 - Zoomed (First 60s)', fontweight='bold')
    axes[0, 1].set_ylabel('HbO2 (μM)')
    axes[0, 1].legend()
    axes[0, 1].grid(True, alpha=0.3)

    # Plot HHb - Full time series
    axes[1, 0].plot(time_axis, raw_mean_hhb, 'r-', alpha=0.5, linewidth=1, label='Raw')
    axes[1, 0].plot(time_axis, filtered_mean_hhb, 'g-', linewidth=2, label='Filtered')
    axes[1, 0].set_title('HHb - Before/After Filtering (Full Session)', fontweight='bold')
    axes[1, 0].set_xlabel('Time (seconds)')
    axes[1, 0].set_ylabel('HHb (μM)')
    axes[1, 0].legend()
    axes[1, 0].grid(True, alpha=0.3)

    # Plot HHb - Zoomed
    axes[1, 1].plot(time_axis[:zoom_samples], raw_mean_hhb[:zoom_samples], 'r-', alpha=0.5, linewidth=1, label='Raw')
    axes[1, 1].plot(time_axis[:zoom_samples], filtered_mean_hhb[:zoom_samples], 'g-', linewidth=2, label='Filtered')
    axes[1, 1].set_title('HHb - Zoomed (First 60s)', fontweight='bold')
    axes[1, 1].set_xlabel('Time (seconds)')
    axes[1, 1].set_ylabel('HHb (μM)')
    axes[1, 1].legend()
    axes[1, 1].grid(True, alpha=0.3)

    plt.suptitle(f'{participant} - {session_type}', fontsize=14, fontweight='bold')
    plt.tight_layout()

    # Save
    output_dir = Path('behavioral_analysis/outputs/fnirs_qc')
    plt.savefig(output_dir / f'{participant}_{session_type}_02_filtering.png', dpi=150, bbox_inches='tight')
    print(f"✓ Saved visualization: {output_dir / f'{participant}_{session_type}_02_filtering.png'}")
    plt.close()

    return filtered_data


def calculate_auc_and_visualize(filtered_data, timestamps, participant, session_type):
    """
    Step 3: Calculate Area Under Curve metrics and visualize
    """
    print(f"\n{'='*80}")
    print(f"STEP 3: Calculating Area Under Curve (AUC) Metrics")
    print(f"{'='*80}")

    # Extract channels
    side1_hbo2 = filtered_data[:, [0, 2, 4, 6]]
    side2_hbo2 = filtered_data[:, [8, 10, 12, 14]]
    side1_hhb = filtered_data[:, [1, 3, 5, 7]]
    side2_hhb = filtered_data[:, [9, 11, 13, 15]]

    # Mean signals
    dlpfc_hbo2 = np.concatenate([side1_hbo2, side2_hbo2], axis=1).mean(axis=1)
    dlpfc_hhb = np.concatenate([side1_hhb, side2_hhb], axis=1).mean(axis=1)
    side1_hbo2_mean = side1_hbo2.mean(axis=1)
    side2_hbo2_mean = side2_hbo2.mean(axis=1)
    side1_hhb_mean = side1_hhb.mean(axis=1)
    side2_hhb_mean = side2_hhb.mean(axis=1)

    # Calculate AUC using trapezoidal integration
    time_axis = timestamps - timestamps[0]

    auc_dlpfc_hbo2 = np.trapz(dlpfc_hbo2, time_axis)
    auc_dlpfc_hhb = np.trapz(dlpfc_hhb, time_axis)
    auc_side1_hbo2 = np.trapz(side1_hbo2_mean, time_axis)
    auc_side2_hbo2 = np.trapz(side2_hbo2_mean, time_axis)

    # Calculate modulus (absolute AUC - as mentioned in paper)
    modulus_dlpfc_hbo2 = np.trapz(np.abs(dlpfc_hbo2), time_axis)
    modulus_dlpfc_hhb = np.trapz(np.abs(dlpfc_hhb), time_axis)

    # Summary statistics
    mean_hbo2 = dlpfc_hbo2.mean()
    std_hbo2 = dlpfc_hbo2.std()
    mean_hhb = dlpfc_hhb.mean()
    std_hhb = dlpfc_hhb.std()

    print(f"✓ AUC metrics calculated")
    print(f"  dlPFC HbO2 AUC: {auc_dlpfc_hbo2:.2f} μM·s")
    print(f"  dlPFC HbO2 Modulus: {modulus_dlpfc_hbo2:.2f} μM·s (absolute AUC)")
    print(f"  dlPFC HbO2 Mean: {mean_hbo2:.3f} ± {std_hbo2:.3f} μM")
    print(f"  dlPFC HHb AUC: {auc_dlpfc_hhb:.2f} μM·s")
    print(f"  Side1 HbO2 AUC: {auc_side1_hbo2:.2f} μM·s")
    print(f"  Side2 HbO2 AUC: {auc_side2_hbo2:.2f} μM·s")

    # Visualize AUC
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    # Plot 1: HbO2 with AUC shading
    axes[0, 0].plot(time_axis, dlpfc_hbo2, 'b-', linewidth=2, label='dlPFC HbO2')
    axes[0, 0].fill_between(time_axis, 0, dlpfc_hbo2, alpha=0.3, color='blue')
    axes[0, 0].axhline(y=0, color='k', linestyle='--', alpha=0.5)
    axes[0, 0].set_title(f'dlPFC HbO2 - AUC = {auc_dlpfc_hbo2:.1f} μM·s', fontweight='bold')
    axes[0, 0].set_ylabel('HbO2 (μM)')
    axes[0, 0].grid(True, alpha=0.3)
    axes[0, 0].legend()

    # Plot 2: HbO2 absolute values (modulus)
    axes[0, 1].plot(time_axis, np.abs(dlpfc_hbo2), 'b-', linewidth=2, label='|dlPFC HbO2|')
    axes[0, 1].fill_between(time_axis, 0, np.abs(dlpfc_hbo2), alpha=0.3, color='blue')
    axes[0, 1].set_title(f'dlPFC HbO2 Modulus - AUC = {modulus_dlpfc_hbo2:.1f} μM·s', fontweight='bold')
    axes[0, 1].set_ylabel('|HbO2| (μM)')
    axes[0, 1].grid(True, alpha=0.3)
    axes[0, 1].legend()

    # Plot 3: Side comparison
    axes[1, 0].plot(time_axis, side1_hbo2_mean, 'r-', linewidth=2, label=f'Side1 (AUC={auc_side1_hbo2:.1f})')
    axes[1, 0].plot(time_axis, side2_hbo2_mean, 'g-', linewidth=2, label=f'Side2 (AUC={auc_side2_hbo2:.1f})')
    axes[1, 0].axhline(y=0, color='k', linestyle='--', alpha=0.5)
    axes[1, 0].set_title('Side1 vs Side2 HbO2', fontweight='bold')
    axes[1, 0].set_xlabel('Time (seconds)')
    axes[1, 0].set_ylabel('HbO2 (μM)')
    axes[1, 0].legend()
    axes[1, 0].grid(True, alpha=0.3)

    # Plot 4: HbO2 vs HHb
    axes[1, 1].plot(time_axis, dlpfc_hbo2, 'b-', linewidth=2, label=f'HbO2 (AUC={auc_dlpfc_hbo2:.1f})')
    axes[1, 1].plot(time_axis, dlpfc_hhb, 'r-', linewidth=2, label=f'HHb (AUC={auc_dlpfc_hhb:.1f})')
    axes[1, 1].axhline(y=0, color='k', linestyle='--', alpha=0.5)
    axes[1, 1].set_title('HbO2 vs HHb', fontweight='bold')
    axes[1, 1].set_xlabel('Time (seconds)')
    axes[1, 1].set_ylabel('Concentration (μM)')
    axes[1, 1].legend()
    axes[1, 1].grid(True, alpha=0.3)

    plt.suptitle(f'{participant} - {session_type}', fontsize=14, fontweight='bold')
    plt.tight_layout()

    # Save
    output_dir = Path('behavioral_analysis/outputs/fnirs_qc')
    plt.savefig(output_dir / f'{participant}_{session_type}_03_auc.png', dpi=150, bbox_inches='tight')
    print(f"✓ Saved visualization: {output_dir / f'{participant}_{session_type}_03_auc.png'}")
    plt.close()

    # Return metrics
    metrics = {
        'auc_dlpfc_hbo2': auc_dlpfc_hbo2,
        'auc_dlpfc_hhb': auc_dlpfc_hhb,
        'modulus_dlpfc_hbo2': modulus_dlpfc_hbo2,
        'modulus_dlpfc_hhb': modulus_dlpfc_hhb,
        'auc_side1_hbo2': auc_side1_hbo2,
        'auc_side2_hbo2': auc_side2_hbo2,
        'mean_hbo2': mean_hbo2,
        'std_hbo2': std_hbo2,
        'mean_hhb': mean_hhb,
        'std_hhb': std_hhb
    }

    return metrics


def process_single_session(participant, session_type, base_path='FAR_Organized'):
    """
    Process a single session through the full pipeline with visualizations
    """
    print(f"\n{'#'*80}")
    print(f"# PROCESSING: {participant} - {session_type}")
    print(f"{'#'*80}")

    # Session type mapping
    session_files = {
        'baseline': 'baseline.xdf',
        'assessment_01': 'assessment_01.xdf',
        'assessment_final': 'assessment_final.xdf',
        'intervention_01': 'intervention_01.xdf',
        'intervention_final': 'intervention_final.xdf'
    }

    xdf_path = Path(base_path) / participant / session_files[session_type]

    if not xdf_path.exists():
        print(f"⚠️  File not found: {xdf_path}")
        return None

    try:
        # Step 1: Load and visualize raw data
        time_series, timestamps, sampling_rate = load_and_visualize_raw(xdf_path, participant, session_type)

        # Step 2: Apply filtering and visualize
        filtered_data = apply_filtering_and_visualize(time_series, timestamps, sampling_rate, participant, session_type)

        # Step 3: Calculate AUC and visualize
        metrics = calculate_auc_and_visualize(filtered_data, timestamps, participant, session_type)

        # Add metadata
        metrics['participant'] = participant
        metrics['session_type'] = session_type
        metrics['duration_sec'] = timestamps[-1] - timestamps[0]
        metrics['sampling_rate'] = sampling_rate

        print(f"\n✓ SUCCESS: {participant} - {session_type} processed")

        return metrics

    except Exception as e:
        print(f"\n❌ ERROR: {participant} - {session_type}")
        print(f"   {str(e)}")
        return None


def create_summary_visualization(all_metrics_df):
    """
    Step 4: Create summary visualizations across all participants/sessions
    """
    print(f"\n{'='*80}")
    print(f"STEP 4: Creating Summary Visualizations")
    print(f"{'='*80}")

    fig, axes = plt.subplots(2, 3, figsize=(18, 10))

    # Plot 1: AUC by session type
    session_order = ['baseline', 'assessment_01', 'intervention_01', 'intervention_final', 'assessment_final']
    session_summary = all_metrics_df.groupby('session_type')['auc_dlpfc_hbo2'].agg(['mean', 'std']).reindex(session_order)

    axes[0, 0].bar(range(len(session_summary)), session_summary['mean'], yerr=session_summary['std'], capsize=5, alpha=0.7)
    axes[0, 0].set_xticks(range(len(session_summary)))
    axes[0, 0].set_xticklabels(session_summary.index, rotation=45, ha='right')
    axes[0, 0].set_title('Mean dlPFC HbO2 AUC by Session Type', fontweight='bold')
    axes[0, 0].set_ylabel('AUC (μM·s)')
    axes[0, 0].axhline(y=0, color='k', linestyle='--', alpha=0.5)
    axes[0, 0].grid(True, alpha=0.3)

    # Plot 2: Mean HbO2 by session type
    session_mean = all_metrics_df.groupby('session_type')['mean_hbo2'].agg(['mean', 'std']).reindex(session_order)
    axes[0, 1].bar(range(len(session_mean)), session_mean['mean'], yerr=session_mean['std'], capsize=5, alpha=0.7, color='orange')
    axes[0, 1].set_xticks(range(len(session_mean)))
    axes[0, 1].set_xticklabels(session_mean.index, rotation=45, ha='right')
    axes[0, 1].set_title('Mean dlPFC HbO2 Concentration by Session', fontweight='bold')
    axes[0, 1].set_ylabel('Mean HbO2 (μM)')
    axes[0, 1].axhline(y=0, color='k', linestyle='--', alpha=0.5)
    axes[0, 1].grid(True, alpha=0.3)

    # Plot 3: Participant comparison - intervention training effect
    int_pre = all_metrics_df[all_metrics_df['session_type'] == 'intervention_01'].set_index('participant')['auc_dlpfc_hbo2']
    int_post = all_metrics_df[all_metrics_df['session_type'] == 'intervention_final'].set_index('participant')['auc_dlpfc_hbo2']
    training_effect = int_post - int_pre
    training_effect = training_effect.dropna()

    colors = ['green' if x > 0 else 'red' for x in training_effect.values]
    axes[0, 2].bar(range(len(training_effect)), training_effect.values, color=colors, alpha=0.7)
    axes[0, 2].set_xticks(range(len(training_effect)))
    axes[0, 2].set_xticklabels(training_effect.index, rotation=45, ha='right')
    axes[0, 2].set_title('Intervention Training Effect (AUC change)', fontweight='bold')
    axes[0, 2].set_ylabel('Δ AUC (μM·s)')
    axes[0, 2].axhline(y=0, color='k', linestyle='--', alpha=0.5)
    axes[0, 2].grid(True, alpha=0.3)

    # Plot 4: Modulus comparison
    axes[1, 0].scatter(all_metrics_df['auc_dlpfc_hbo2'], all_metrics_df['modulus_dlpfc_hbo2'], alpha=0.6)
    for _, row in all_metrics_df.iterrows():
        axes[1, 0].annotate(f"{row['participant']}\n{row['session_type'][:3]}",
                           (row['auc_dlpfc_hbo2'], row['modulus_dlpfc_hbo2']),
                           fontsize=7, alpha=0.7)
    axes[1, 0].set_xlabel('AUC (μM·s)')
    axes[1, 0].set_ylabel('Modulus (|AUC|) (μM·s)')
    axes[1, 0].set_title('AUC vs Modulus', fontweight='bold')
    axes[1, 0].grid(True, alpha=0.3)

    # Plot 5: Side1 vs Side2 lateralization
    axes[1, 1].scatter(all_metrics_df['auc_side1_hbo2'], all_metrics_df['auc_side2_hbo2'], alpha=0.6)
    for _, row in all_metrics_df.iterrows():
        axes[1, 1].annotate(f"{row['participant']}\n{row['session_type'][:3]}",
                           (row['auc_side1_hbo2'], row['auc_side2_hbo2']),
                           fontsize=7, alpha=0.7)

    # Add diagonal line
    max_val = max(all_metrics_df['auc_side1_hbo2'].max(), all_metrics_df['auc_side2_hbo2'].max())
    min_val = min(all_metrics_df['auc_side1_hbo2'].min(), all_metrics_df['auc_side2_hbo2'].min())
    axes[1, 1].plot([min_val, max_val], [min_val, max_val], 'k--', alpha=0.5, label='Equal')
    axes[1, 1].set_xlabel('Side1 AUC (μM·s)')
    axes[1, 1].set_ylabel('Side2 AUC (μM·s)')
    axes[1, 1].set_title('Side1 vs Side2 Lateralization', fontweight='bold')
    axes[1, 1].legend()
    axes[1, 1].grid(True, alpha=0.3)

    # Plot 6: Duration vs AUC
    axes[1, 2].scatter(all_metrics_df['duration_sec'], all_metrics_df['auc_dlpfc_hbo2'],
                      c=all_metrics_df['mean_hbo2'], cmap='coolwarm', s=100, alpha=0.6)
    axes[1, 2].set_xlabel('Session Duration (seconds)')
    axes[1, 2].set_ylabel('AUC (μM·s)')
    axes[1, 2].set_title('Duration vs AUC (color=mean HbO2)', fontweight='bold')
    axes[1, 2].grid(True, alpha=0.3)
    cbar = plt.colorbar(axes[1, 2].collections[0], ax=axes[1, 2])
    cbar.set_label('Mean HbO2 (μM)')

    plt.tight_layout()

    # Save
    output_dir = Path('behavioral_analysis/outputs/fnirs_qc')
    plt.savefig(output_dir / 'summary_all_sessions.png', dpi=150, bbox_inches='tight')
    print(f"✓ Saved summary visualization: {output_dir / 'summary_all_sessions.png'}")
    plt.close()


if __name__ == '__main__':
    print(f"\n{'#'*80}")
    print(f"# fNIRS ADVANCED ANALYSIS PIPELINE")
    print(f"# With Visual Quality Control at Each Step")
    print(f"{'#'*80}")

    # Process ALL participants
    participants_to_process = ['FAR1', 'FAR2', 'FAR3', 'FAR4', 'FAR5', 'FAR6', 'FAR7', 'FAR8']
    sessions_to_process = ['intervention_01', 'intervention_final']

    all_metrics = []

    for participant in participants_to_process:
        for session in sessions_to_process:
            metrics = process_single_session(participant, session)
            if metrics is not None:
                all_metrics.append(metrics)

    # Create DataFrame
    if all_metrics:
        metrics_df = pd.DataFrame(all_metrics)

        # Save detailed metrics
        output_path = Path('behavioral_analysis/data/clinical/fnirs_auc_detailed_metrics.csv')
        metrics_df.to_csv(output_path, index=False)
        print(f"\n✓ Saved detailed metrics: {output_path}")

        # Create summary visualizations
        create_summary_visualization(metrics_df)

        print(f"\n{'='*80}")
        print("PIPELINE COMPLETE!")
        print(f"{'='*80}")
        print(f"\nProcessed {len(all_metrics)} sessions")
        print(f"Quality control figures saved to: behavioral_analysis/outputs/fnirs_qc/")
        print(f"\nMetrics summary:")
        print(metrics_df[['participant', 'session_type', 'auc_dlpfc_hbo2', 'mean_hbo2', 'duration_sec']])
