"""
Debug FAR6 fNIRS extraction

Traces where FAR6's fNIRS data is lost in the normalization pipeline.
"""

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.baseline_normalizer import BaselineNormalizer
import numpy as np

def main():
    print("=" * 80)
    print("DEBUG: FAR6 fNIRS Extraction")
    print("=" * 80)

    normalizer = BaselineNormalizer()
    participant = 'FAR6'

    # Test both sessions
    for session in ['intervention_01', 'intervention_final']:
        print(f"\n{'='*80}")
        print(f"Session: {session}")
        print(f"{'='*80}")

        # Step 1: Extract intervention tasks
        print("\n[1] Extracting intervention tasks...")
        tasks = normalizer.extract_intervention_tasks(participant, session)
        print(f"    ✓ Found {len(tasks)} tasks")

        if len(tasks) > 0:
            print(f"    First task: {tasks[0]['start_time']:.2f} - {tasks[0]['end_time']:.2f} (duration: {tasks[0]['duration']:.2f}s)")
            print(f"    Last task: {tasks[-1]['start_time']:.2f} - {tasks[-1]['end_time']:.2f} (duration: {tasks[-1]['duration']:.2f}s)")

        # Step 2: Get baseline
        print("\n[2] Getting matched baseline...")
        baseline = normalizer.get_matched_baseline(participant, session)

        if baseline is None:
            print("    ✗ No baseline available")
            continue

        print(f"    ✓ Baseline source: {baseline['session']}")
        print(f"    ✓ Baseline quality: {baseline['rest_info']['quality']}")
        print(f"    ✓ Baseline duration: {baseline['rest_info']['total_duration']:.1f}s")

        if baseline['fnirs']:
            print(f"    ✓ fNIRS channels: {len(baseline['fnirs']['channels'])}")
            print(f"    ✓ fNIRS n_samples: {baseline['fnirs']['n_samples']}")
        else:
            print("    ✗ No fNIRS in baseline")
            continue

        # Step 3: Test task metric extraction
        if len(tasks) > 0:
            print("\n[3] Testing task metric extraction (first task)...")
            test_task = tasks[0]

            task_metrics = normalizer.extract_task_metrics(participant, session, test_task)

            if task_metrics is None:
                print("    ✗ Failed to extract task metrics")
                continue

            print(f"    ✓ Extracted metrics with {len(task_metrics)} keys:")
            for key in task_metrics.keys():
                print(f"        - {key}")

            # Check fNIRS specifically
            if 'fnirs_channels' in task_metrics:
                fnirs_channels = task_metrics['fnirs_channels']
                print(f"    ✓ fNIRS channels extracted: {len(fnirs_channels)}")
                print(f"        Sample values: {list(fnirs_channels.items())[:3]}")
            else:
                print("    ✗ No fNIRS channels in task metrics")
                continue

            # Step 4: Test normalization
            print("\n[4] Testing normalization...")
            normalized = normalizer.normalize_task(task_metrics, baseline)

            if 'fnirs_channels_z' not in normalized:
                print("    ✗ No fNIRS z-scores in normalized output")
                continue

            fnirs_z = normalized['fnirs_channels_z']
            print(f"    ✓ fNIRS z-scores calculated: {len(fnirs_z)}")
            print(f"        Sample z-scores: {list(fnirs_z.items())[:3]}")

        # Step 5: Run full session analysis
        print("\n[5] Running full session analysis...")
        result = normalizer.analyze_session(participant, session)

        if result.get('error'):
            print(f"    ✗ Error: {result['error']}")
            continue

        print(f"    ✓ Analyzed {result['n_tasks']} tasks")

        if 'summary' in result and 'fnirs_channels_z' in result['summary']:
            fnirs_summary = result['summary']['fnirs_channels_z']
            print(f"    ✓ fNIRS summary channels: {len(fnirs_summary)}")

            # Show sample channel statistics
            for ch in list(fnirs_summary.keys())[:3]:
                stats = fnirs_summary[ch]
                print(f"        {ch}: mean={stats['mean']:.3f}, std={stats['std']:.3f}")
        else:
            print("    ✗ No fNIRS summary in result")
            print(f"    Available summary keys: {list(result.get('summary', {}).keys())}")

    # Step 6: Test PRE/POST comparison
    print(f"\n{'='*80}")
    print("PRE/POST Comparison")
    print(f"{'='*80}")

    comparison = normalizer.compare_pre_post(participant)

    if comparison.get('error'):
        print(f"✗ Error: {comparison['error']}")
    else:
        pre = comparison['pre']
        post = comparison['post']

        print(f"\nPRE (intervention_01):")
        print(f"  Tasks: {pre['n_tasks']}")
        if 'fnirs_channels_z' in pre['summary']:
            print(f"  fNIRS channels: {len(pre['summary']['fnirs_channels_z'])}")
        else:
            print(f"  fNIRS channels: MISSING")
            print(f"  Available summary keys: {list(pre['summary'].keys())}")

        print(f"\nPOST (intervention_final):")
        print(f"  Tasks: {post['n_tasks']}")
        if 'fnirs_channels_z' in post['summary']:
            print(f"  fNIRS channels: {len(post['summary']['fnirs_channels_z'])}")
        else:
            print(f"  fNIRS channels: MISSING")
            print(f"  Available summary keys: {list(post['summary'].keys())}")

if __name__ == '__main__':
    main()
