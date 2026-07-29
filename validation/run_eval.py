"""
Run paired evaluation (with-skill and without-skill) for a set of tasks.

Usage:
    python validation/run_eval.py \
        --tasks-dir ../skillsbench/tasks/ \
        --skills-dir ./skills/ \
        --agent openhands \
        --model deepseek-v4-pro \
        --sandbox docker \
        --output ./experiments/runs/ \
        --task-ids offer-letter-generator data-to-d3
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime


def parse_args():
    p = argparse.ArgumentParser(description="Run paired skill evaluation")
    p.add_argument("--tasks-dir", required=True, help="Path to SkillsBench tasks/ directory")
    p.add_argument("--skills-dir", required=True, help="Path to your skills/ directory")
    p.add_argument("--agent", default="openhands", help="Agent harness name")
    p.add_argument("--model", default="deepseek-v4-pro", help="Model name")
    p.add_argument("--sandbox", default="docker", help="Sandbox provider")
    p.add_argument("--output", default="./experiments/runs/", help="Output directory")
    p.add_argument("--max-runs", type=int, default=3, help="Trials per mode per task")
    p.add_argument("--timeout", type=int, default=1800, help="Timeout per trial (seconds)")
    p.add_argument("--task-ids", nargs="*", help="Specific task IDs (default: all)")
    p.add_argument("--modes", nargs="*", default=["no-skill", "with-skill"],
                   help="Which modes to run (default: both)")
    return p.parse_args()


def discover_tasks(tasks_dir: Path) -> list[str]:
    tasks = []
    for d in sorted(tasks_dir.iterdir()):
        if d.is_dir() and (d / "task.md").exists():
            tasks.append(d.name)
    return tasks


def run_single(task_dir: Path, skill_mode: str, skills_dir: str,
               agent: str, model: str, sandbox: str, output_dir: Path, timeout: int) -> dict:
    """Run a single evaluation trial."""
    run_dir = output_dir / skill_mode
    run_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        "bench", "eval", "run",
        "--tasks-dir", str(task_dir),
        "--agent", agent,
        "--model", model,
        "--skill-mode", skill_mode,
        "--sandbox", sandbox,
        "--run-dir", str(run_dir),
    ]

    if skill_mode == "with-skill":
        cmd.extend(["--skills-dir", skills_dir])

    start = time.time()
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        elapsed = time.time() - start
        reward = _read_reward(run_dir)
        return {
            "returncode": result.returncode,
            "elapsed_sec": elapsed,
            "reward": reward,
            "timeout": False,
            "mode": skill_mode,
        }
    except subprocess.TimeoutExpired:
        return {
            "returncode": None,
            "elapsed_sec": timeout,
            "reward": None,
            "timeout": True,
            "mode": skill_mode,
        }


def _read_reward(run_dir: Path) -> float | None:
    reward_file = run_dir / "logs" / "verifier" / "reward.txt"
    if reward_file.exists():
        try:
            return float(reward_file.read_text().strip())
        except (ValueError, OSError):
            pass
    return None


def main():
    args = parse_args()
    tasks_dir = Path(args.tasks_dir).resolve()
    skills_dir = Path(args.skills_dir).resolve()
    output_dir = Path(args.output).resolve()

    if not tasks_dir.exists():
        print(f"Error: tasks-dir not found: {tasks_dir}")
        sys.exit(1)
    if not skills_dir.exists():
        print(f"Error: skills-dir not found: {skills_dir}")
        sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)

    if args.task_ids:
        task_names = args.task_ids
    else:
        task_names = discover_tasks(tasks_dir)

    print(f"Tasks: {len(task_names)}")
    print(f"Agent: {args.agent}, Model: {args.model}, Sandbox: {args.sandbox}")
    print(f"Modes: {args.modes}, Max runs: {args.max_runs}")
    print("-" * 60)

    all_results = {}
    start_time = datetime.now()

    for i, task_name in enumerate(task_names):
        task_dir = tasks_dir / task_name
        task_output = output_dir / task_name
        task_output.mkdir(parents=True, exist_ok=True)

        print(f"\n[{i + 1}/{len(task_names)}] Task: {task_name}")
        task_results = []

        for mode in args.modes:
            for run_idx in range(args.max_runs):
                mode_output = task_output / f"{mode}_run_{run_idx + 1}"
                print(f"  [{mode}] run {run_idx + 1}/{args.max_runs}...", end=" ")
                result = run_single(task_dir, mode, str(skills_dir),
                                    args.agent, args.model, args.sandbox,
                                    mode_output, args.timeout)
                task_results.append(result)
                if result["reward"] is not None:
                    print(f"reward={result['reward']}")
                elif result["timeout"]:
                    print("TIMEOUT")
                else:
                    print(f"exit={result['returncode']}")

                # Save incrementally
                all_results[task_name] = task_results
                summary_path = output_dir / "summary.json"
                summary_path.write_text(json.dumps({
                    "timestamp": datetime.now().isoformat(),
                    "agent": args.agent,
                    "model": args.model,
                    "tasks_completed": i + 1,
                    "tasks_total": len(task_names),
                    "results": all_results,
                }, indent=2))

    # Final summary
    elapsed = (datetime.now() - start_time).total_seconds()
    print(f"\nDone in {elapsed:.0f}s")

    # Compute lift summary
    for task_name, runs in all_results.items():
        for mode in args.modes:
            mode_runs = [r for r in runs if r["mode"] == mode and not r["timeout"]]
            if mode_runs:
                rewards = [r["reward"] for r in mode_runs if r["reward"] is not None]
                if rewards:
                    print(f"  {task_name} [{mode}]: mean={sum(rewards)/len(rewards):.3f} (n={len(rewards)})")


if __name__ == "__main__":
    main()
