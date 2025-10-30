"""
Check if XDF clock offset correction can fix FAR6 intervention_01
"""

from pathlib import Path
import pyxdf
import json
import numpy as np

def main():
    xdf_path = Path('/Users/anthonymachula/Documents/Flight/FAR_Organized/FAR6/intervention_01.xdf')

    print("="*80)
    print("Checking XDF clock offsets and stream info")
    print("="*80)

    # Load WITHOUT dejitter to see raw timestamps
    data, header = pyxdf.load_xdf(str(xdf_path), verbose=False)

    print("\nStreams found:")
    for i, stream in enumerate(data):
        stream_name = stream['info']['name'][0]
        stream_type = stream['info']['type'][0]

        # Check for clock_offset in stream info
        clock_offset = None
        if 'clock_offsets' in stream:
            clock_offset = stream['clock_offsets']

        timestamps = stream['time_stamps']

        print(f"\n[{i}] {stream_name} ({stream_type})")
        print(f"    Samples: {len(timestamps)}")

        if len(timestamps) == 0:
            print(f"    (empty stream)")
            continue

        print(f"    Raw timestamps: {timestamps[0]:.2f} -> {timestamps[-1]:.2f}")
        print(f"    Duration: {timestamps[-1] - timestamps[0]:.2f}s")

        if clock_offset is not None:
            print(f"    Clock offsets available: {len(clock_offset)} entries")

        # Check if this is the problematic fNIRS stream
        if 'NIRS' in stream_type:
            print(f"    *** THIS IS THE fNIRS STREAM ***")

            # Check if timestamps are monotonic
            diffs = np.diff(timestamps)
            if np.any(diffs < 0):
                print(f"    ⚠️  NON-MONOTONIC: {np.sum(diffs < 0)} backward jumps")

                # Find the jump point
                jump_idx = np.where(diffs < 0)[0]
                if len(jump_idx) > 0:
                    for idx in jump_idx[:5]:  # Show first 5 jumps
                        print(f"        Jump at sample {idx}: {timestamps[idx]:.2f} -> {timestamps[idx+1]:.2f} (Δ={diffs[idx]:.2f}s)")
            else:
                print(f"    ✓ Timestamps are monotonic")

if __name__ == '__main__':
    main()
