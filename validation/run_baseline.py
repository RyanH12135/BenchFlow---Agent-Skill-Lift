"""
Batch run no-skill baseline on all SkillsBench tasks.

Usage:
    python validation/run_baseline.py \
        --tasks-dir ../skillsbench/tasks/ \
        --agent openhands \
        --model deepseek-v4-pro \
        --sandbox docker \
        --output ./analysis/baseline_results/
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime


def parse_args():
    p = argparse.ArgumentParser(description="Run no-skill baseline on all tasks")
    p.add_argument("--tasks-dir", required=True, help="Path to SkillsBench tasks/ directory")
    p.add_argument("--agent", default="openhands", help="Agent harness name")
    p.add_argument("--model", default="deepseek-v4-pro", help="Model name")
    p.add_argument("--sandbox", default="docker", help="Sandbox provider")
    p.add_argument("--output", default="./analysis/baseline_results/", help="Output directory")
    p.add_argument("--max-runs", type=int, default=3, help="Trials per task")
    p.add_argument("--timeout", type=int, default=1800, help="Timeout per task (seconds)")
    p.add_argument("--task-ids", nargs="*", help="Specific task IDs (default: all)")
    return p.parse_args()


def discover_tasks(tasks_dir: Path) -> list[str]:
    """Find all task directories containing task.md."""
    tasks = []
    for d in sorted(tasks_dir.iterdir()):
        if d.is_dir() and (d / "task.md").exists():
            tasks.append(d.name)
    return tasks


def run_baseline(task_dir: Path, agent: str, model: str, sandbox: str, output_dir: Path, max_runs: int, timeout: int):
    """Run no-skill baseline for a single task."""
    task_id = task_dir.name
    task_output = output_dir / task_id
    task_output.mkdir(parents=True, exist_ok=True)

    results = []
    for run_idx in range(max_runs):
        run_dir = task_output / f"run_{run_idx + 1}"
        run_dir.mkdir(exist_ok=True)

        cmd = [
            "bench", "eval", "run",
            "--tasks-dir", str(task_dir),
            "--agent", agent,
            "--model", model,
            "--skill-mode", "no-skill",
            "--sandbox", sandbox,
            "--run-dir", str(run_dir),
        ]

        print(f"  [{run_idx + 1}/{max_runs}] Running: {' '.join(cmd)}")
        start = time.time()

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(task_dir.parent.parent),  # Run from skillsbench root
            )
            elapsed = time.time() - start
            reward = _parse_reward(run_dir)

            results.append({
                "run": run_idx + 1,
                "returncode": result.returncode,
                "elapsed_sec": elapsed,
                "reward": reward,
                "timeout": False,
            })
            print(f"    -> reward={reward}, elapsed={elapsed:.0f}s")

        except subprocess.TimeoutExpired:
            results.append({
                "run": run_idx + 1,
                "returncode": None,
                "elapsed_sec": timeout,
                "reward": None,
                "timeout": True,
            })
            print(f"    -> TIMEOUT after {timeout}s")

    return results


def _parse_reward(run_dir: Path) -> float | None:
    """Extract reward from bench output."""
    reward_file = run_dir / "logs" / "verifier" / "reward.txt"
    if reward_file.exists():
        try:
            return float(reward_file.read_text().strip())
        except (ValueError, OSError):
            pass

    # Try to find in bench results JSON
    for f in run_dir.rglob("*.json"):
        try:
            data = json.loads(f.read_text())
            if isinstance(data, dict) and "reward" in data:
                return float(data["reward"])
        except (json.JSONDecodeError, OSError, ValueError):
            continue

    return None


def main():
    args = parse_args()
    tasks_dir = Path(args.tasks_dir).resolve()
    output_dir = Path(args.output).resolve()

    if not tasks_dir.exists():
        print(f"Error: tasks-dir not found: {tasks_dir}")
        sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Discover tasks
    if args.task_ids:
        task_names = args.task_ids
    else:
        task_names = discover_tasks(tasks_dir)

    print(f"Found {len(task_names)} tasks")
    print(f"Agent: {args.agent}, Model: {args.model}, Sandbox: {args.sandbox}")
    print(f"Output: {output_dir}")
    print(f"Max runs per task: {args.max_runs}")
    print(f"Timeout: {args.timeout}s")
    print("-" * 60)

    all_results = {}
    start_time = datetime.now()

    for i, task_name in enumerate(task_names):
        task_dir = tasks_dir / task_name
        print(f"\n[{i + 1}/{len(task_names)}] Task: {task_name}")
        results = run_baseline(
            task_dir, args.agent, args.model, args.sandbox,
            output_dir, args.max_runs, args.timeout,
        )
        all_results[task_name] = results

        # Save incremental results
        summary_path = output_dir / "summary.json"
        summary_path.write_text(json.dumps({
            "timestamp": datetime.now().isoformat(),
            "agent": args.agent,
            "model": args.model,
            "tasks_dir": str(tasks_dir),
            "tasks_completed": i + 1,
            "tasks_total": len(task_names),
            "elapsed_total_sec": (datetime.now() - start_time).total_seconds(),
            "results": all_results,
        }, indent=2))

    elapsed_total = (datetime.now() - start_time).total_seconds()
    print(f"\n{'=' * 60}")
    print(f"Done! {len(task_names)} tasks in {elapsed_total:.0f}s")

    # Print summary
    rewards = []
    for task_name, runs in all_results.items():
        for r in runs:
            if r["reward"] is not None and not r["timeout"]:
                rewards.append((task_name, r["reward"]))

    if rewards:
        avg_reward = sum(r[1] for r in rewards) / len(rewards)
        passed = sum(1 for _, r in rewards if r >= 1.0)
        print(f"Average reward: {avg_reward:.3f}")
        print(f"Passed (reward=1.0): {passed}/{len(rewards)}")
        print(f"Tasks with no valid trials: {len(task_names) - len({t for t, _ in rewards})}")


if __name__ == "__main__":
    main()
