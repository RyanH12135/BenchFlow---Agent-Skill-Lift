"""
Calculate lift scores from with-skill and without-skill evaluation results.

Usage:
    python validation/measure_lift.py \
        --baseline-dir ./analysis/baseline_results/ \
        --with-skill-dir ./experiments/runs/with_skill/ \
        --output ./experiments/summaries/lift_report.json
"""
import argparse
import json
from pathlib import Path
from collections import defaultdict


def parse_args():
    p = argparse.ArgumentParser(description="Calculate skill lift scores")
    p.add_argument("--baseline-dir", required=True, help="Path to no-skill baseline results")
    p.add_argument("--with-skill-dir", required=True, help="Path to with-skill evaluation results")
    p.add_argument("--output", required=True, help="Output JSON path for lift report")
    return p.parse_args()


def load_results(results_dir: Path) -> dict[str, list[dict]]:
    """Load results from a directory of task subdirectories."""
    results = {}
    summary_file = results_dir / "summary.json"
    if summary_file.exists():
        data = json.loads(summary_file.read_text())
        return data.get("results", {})

    for task_dir in sorted(results_dir.iterdir()):
        if not task_dir.is_dir():
            continue
        task_runs = []
        for run_dir in sorted(task_dir.iterdir()):
            if not run_dir.is_dir():
                continue
            reward_file = run_dir / "logs" / "verifier" / "reward.txt"
            if reward_file.exists():
                try:
                    reward = float(reward_file.read_text().strip())
                    task_runs.append({"reward": reward, "run": run_dir.name})
                except (ValueError, OSError):
                    pass
        if task_runs:
            results[task_dir.name] = task_runs
    return results


def compute_lift(baseline: dict, with_skill: dict) -> dict:
    """Compute lift per task and overall."""
    lift_by_task = {}

    for task_name in with_skill:
        base_runs = baseline.get(task_name, [])
        skill_runs = with_skill[task_name]

        # Use only reviewed, non-timeout trials
        base_rewards = [r["reward"] for r in base_runs if r.get("reward") is not None]
        skill_rewards = [r["reward"] for r in skill_runs if r.get("reward") is not None]

        if not base_rewards or not skill_rewards:
            continue

        base_mean = sum(base_rewards) / len(base_rewards)
        skill_mean = sum(skill_rewards) / len(skill_rewards)

        lift_by_task[task_name] = {
            "baseline_mean": round(base_mean, 4),
            "with_skill_mean": round(skill_mean, 4),
            "lift": round(skill_mean - base_mean, 4),
            "baseline_trials": len(base_rewards),
            "skill_trials": len(skill_rewards),
        }

    # Aggregate
    lifts = [v["lift"] for v in lift_by_task.values()]
    positive = [l for l in lifts if l > 0]
    negative = [l for l in lifts if l < 0]
    zero = [l for l in lifts if l == 0]

    return {
        "tasks_evaluated": len(lift_by_task),
        "mean_lift": round(sum(lifts) / len(lifts), 4) if lifts else 0,
        "median_lift": round(sorted(lifts)[len(lifts) // 2], 4) if lifts else 0,
        "positive_tasks": len(positive),
        "negative_tasks": len(negative),
        "zero_tasks": len(zero),
        "regressions": {t: v for t, v in lift_by_task.items() if v["lift"] < 0},
        "by_task": lift_by_task,
    }


def main():
    args = parse_args()
    baseline_dir = Path(args.baseline_dir)
    with_skill_dir = Path(args.with_skill_dir)

    baseline = load_results(baseline_dir)
    with_skill = load_results(with_skill_dir)

    print(f"Baseline tasks: {len(baseline)}")
    print(f"With-skill tasks: {len(with_skill)}")

    report = compute_lift(baseline, with_skill)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2))

    print(f"\nLift Report:")
    print(f"  Tasks evaluated: {report['tasks_evaluated']}")
    print(f"  Mean lift: {report['mean_lift']:.4f}")
    print(f"  Median lift: {report['median_lift']:.4f}")
    print(f"  Positive: {report['positive_tasks']}, Negative: {report['negative_tasks']}")

    if report["regressions"]:
        print(f"\n  ⚠ REGRESSIONS ({len(report['regressions'])} tasks):")
        for task_name, v in sorted(report["regressions"].items(), key=lambda x: x[1]["lift"]):
            print(f"    {task_name}: {v['lift']:.4f}")

    print(f"\nReport saved to: {output_path}")


if __name__ == "__main__":
    main()
