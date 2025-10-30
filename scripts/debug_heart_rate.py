"""
Debug heart rate extraction from fNIRS cardiac pulsation

Tests different peak detection parameters to find why HR is ~31 BPM
instead of expected 80-140 BPM during active VR tasks.

Author: Claude (Anthropic)
Date: 2025-10-08
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pyxdf
from scipy import signal
import matplotlib.pyplot as plt


def extract_task_fnirs(participant='FAR1', session='intervention_01'):
    """Load a sample task from intervention session"""
    base_path = Path('/Users/anthonymachula/Documents/Flight/FAR_Organized')
    xdf_path = base_path / participant / f"{session}.xdf"

    data, _ = pyxdf.load_xdf(str(xdf_path), verbose=False)

    # Find fNIRS stream
    fnirs_stream = None
    for stream in data:
        if 'NIRS' in stream['info']['type'][0]:
            fnirs_stream = stream
            break

    if not fnirs_stream:
        return None

    # Extract first 30 seconds as sample
    ts = fnirs_stream['time_series']
    sampling_rate = 50.0

    # Get 30 seconds of data
    sample_length = int(30 * sampling_rate)
    sample = ts[:sample_length, :]

    return sample, sampling_rate


def test_heart_rate_extraction(timeseries, sampling_rate, channel=0):
    """Test heart rate extraction with multiple approaches"""

    print("="*70)
    print(f"HEART RATE EXTRACTION DEBUG")
    print("="*70)
    print(f"\nData: {len(timeseries)} samples at {sampling_rate} Hz ({len(timeseries)/sampling_rate:.1f} seconds)")
    print(f"Testing channel {channel}\n")

    # Extract single channel
    raw_signal = timeseries[:, channel]

    # Test 1: Check frequency content with FFT
    print("\n" + "="*70)
    print("TEST 1: Frequency Content (FFT)")
    print("="*70)

    fft = np.fft.fft(raw_signal)
    freqs = np.fft.fftfreq(len(raw_signal), 1/sampling_rate)

    # Get positive frequencies only
    pos_mask = freqs > 0
    pos_freqs = freqs[pos_mask]
    pos_fft = np.abs(fft[pos_mask])

    # Find dominant frequencies
    dominant_indices = np.argsort(pos_fft)[-5:][::-1]
    dominant_freqs = pos_freqs[dominant_indices]
    dominant_bpm = dominant_freqs * 60

    print("\nTop 5 frequency components:")
    for i, (freq, bpm) in enumerate(zip(dominant_freqs, dominant_bpm)):
        print(f"  {i+1}. {freq:.3f} Hz ({bpm:.1f} BPM) - amplitude: {pos_fft[dominant_indices[i]]:.1f}")

    # Test 2: Bandpass filter 0.5-2.5 Hz (cardiac range)
    print("\n" + "="*70)
    print("TEST 2: Cardiac Bandpass Filter (0.5-2.5 Hz = 30-150 BPM)")
    print("="*70)

    nyquist = sampling_rate / 2
    sos = signal.butter(4, [0.5/nyquist, 2.5/nyquist], btype='band', output='sos')
    cardiac_signal = signal.sosfiltfilt(sos, raw_signal)

    print(f"\nFiltered signal range: [{np.min(cardiac_signal):.3f}, {np.max(cardiac_signal):.3f}]")
    print(f"Filtered signal std: {np.std(cardiac_signal):.3f}")

    # Test 3: Peak detection with different parameters
    print("\n" + "="*70)
    print("TEST 3: Peak Detection (Various Parameters)")
    print("="*70)

    test_params = [
        {'distance': int(sampling_rate * 0.4), 'name': 'Current (min 150 BPM)'},
        {'distance': int(sampling_rate * 0.6), 'name': 'Min 100 BPM'},
        {'distance': int(sampling_rate * 0.75), 'name': 'Min 80 BPM'},
        {'distance': int(sampling_rate * 1.0), 'name': 'Min 60 BPM'},
        {'distance': int(sampling_rate * 0.4), 'height': 0, 'name': 'Min 150 BPM + positive peaks'},
    ]

    for params in test_params:
        name = params.pop('name')
        peaks, _ = signal.find_peaks(cardiac_signal, **params)

        if len(peaks) > 1:
            ibi = np.diff(peaks) / sampling_rate
            hr = 60.0 / np.mean(ibi)
            hr_std = 60.0 * np.std(ibi) / (np.mean(ibi)**2)
            print(f"\n{name}:")
            print(f"  Peaks found: {len(peaks)}")
            print(f"  Mean IBI: {np.mean(ibi):.3f}s")
            print(f"  Heart rate: {hr:.1f} ± {hr_std:.1f} BPM")
        else:
            print(f"\n{name}:")
            print(f"  Peaks found: {len(peaks)} (insufficient)")

    # Test 4: Try wider bandpass (0.8-3 Hz to focus on cardiac)
    print("\n" + "="*70)
    print("TEST 4: Narrower Cardiac Filter (0.8-3.0 Hz = 48-180 BPM)")
    print("="*70)

    sos2 = signal.butter(4, [0.8/nyquist, 3.0/nyquist], btype='band', output='sos')
    cardiac_signal2 = signal.sosfiltfilt(sos2, raw_signal)

    peaks2, _ = signal.find_peaks(cardiac_signal2, distance=int(sampling_rate * 0.4))

    if len(peaks2) > 1:
        ibi2 = np.diff(peaks2) / sampling_rate
        hr2 = 60.0 / np.mean(ibi2)
        print(f"\nPeaks found: {len(peaks2)}")
        print(f"Heart rate: {hr2:.1f} BPM")
    else:
        print(f"\nPeaks found: {len(peaks2)} (insufficient)")

    # Test 5: Autocorrelation to find dominant periodicity
    print("\n" + "="*70)
    print("TEST 5: Autocorrelation (Dominant Periodicity)")
    print("="*70)

    autocorr = np.correlate(cardiac_signal, cardiac_signal, mode='full')
    autocorr = autocorr[len(autocorr)//2:]  # Keep positive lags only

    # Find first peak after lag=0 (which is always max)
    # Look between 0.4s and 2s lag (30-150 BPM)
    min_lag = int(0.4 * sampling_rate)
    max_lag = int(2.0 * sampling_rate)
    search_region = autocorr[min_lag:max_lag]

    if len(search_region) > 0:
        peak_lag = np.argmax(search_region) + min_lag
        period = peak_lag / sampling_rate
        hr_autocorr = 60.0 / period

        print(f"\nDominant period: {period:.3f}s")
        print(f"Implied heart rate: {hr_autocorr:.1f} BPM")


def main():
    print("\nLoading sample fNIRS data from FAR1/intervention_01...")

    timeseries, sampling_rate = extract_task_fnirs()

    if timeseries is None:
        print("ERROR: Could not load fNIRS data")
        return

    print(f"Loaded {timeseries.shape[0]} samples × {timeseries.shape[1]} channels")

    # Test on channel 0
    test_heart_rate_extraction(timeseries, sampling_rate, channel=0)

    print("\n" + "="*70)
    print("CONCLUSION")
    print("="*70)
    print("\nBased on the tests above:")
    print("1. Check which frequency component is strongest")
    print("2. If ~1 Hz is present → cardiac signal exists")
    print("3. If peak detection gives ~31 BPM → algorithm needs adjustment")
    print("4. Compare different peak detection parameters to find optimal")
    print("\n" + "="*70)


if __name__ == '__main__':
    main()
