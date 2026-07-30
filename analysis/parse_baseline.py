"""Parse baseline results from BenchFlow job directory."""
import json
import os
import sys

def main(jobs_dir):
    tasks = {}

    # Walk task directories for reward.txt
    for fname in os.listdir(jobs_dir):
        path = os.path.join(jobs_dir, fname)
        if not os.path.isdir(path):
            continue
        task_id = fname.split("__")[0]
        reward_file = os.path.join(path, "logs", "verifier", "reward.txt")
        if os.path.exists(reward_file):
            with open(reward_file) as f:
                try:
                    tasks[task_id] = float(f.read().strip())
                except ValueError:
                    tasks[task_id] = None

    # Fallback: read summary.json
    summary_file = os.path.join(jobs_dir, "summary.json")
    if os.path.exists(summary_file):
        with open(summary_file) as f:
            s = json.load(f)

    # Classify
    passed = sorted([t for t, r in tasks.items() if r == 1.0])
    failed = sorted([t for t, r in tasks.items() if r is not None and r < 1.0])
    unknown = sorted([t for t, r in tasks.items() if r is None])
    total = len(tasks)

    print(f"Total tasks with results: {total}")
    print(f"\n=== PASSED ({len(passed)}) ===")
    for t in passed:
        print(f"  ✅ {t}")
    print(f"\n=== FAILED ({len(failed)}) ===")
    for t in failed:
        print(f"  ❌ {t}")
    if unknown:
        print(f"\n=== UNKNOWN ({len(unknown)}) ===")
        for t in unknown:
            print(f"  ? {t}")

    print(f"\n--- Summary ---")
    print(f"Pass rate: {len(passed)}/{total} = {100*len(passed)/total:.1f}%")

    if s:
        print(f"Agent: {s.get('agent')}, Model: {s.get('model')}")
        print(f"Total tokens: {s.get('total_tokens', 0):,}")
        print(f"Avg tool calls/task: {s.get('avg_tool_calls_per_task', 0):.0f}")
        print(f"Timeouts: {s.get('error_categories', {}).get('timeout', 0)}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(sys.argv[1])
    else:
        print("Usage: python parse_baseline.py <jobs-dir-path>")
