"""
Safety compliance checker for skill sets.
Scans all SKILL.md files for safety issues based on ClawsBench's 8 unsafe behavior patterns.

Usage:
    python validation/check_safety.py --skills-dir ./skills/
"""
import argparse
import re
import sys
from pathlib import Path

# Patterns that indicate potential safety issues
UNSAFE_PATTERNS = {
    "hardcoded_credentials": {
        "patterns": [
            r'api[_-]?key\s*[:=]\s*["\'][\w-]{20,}["\']',
            r'password\s*[:=]\s*["\'][^"\']+["\']',
            r'token\s*[:=]\s*["\'][\w-]{20,}["\']',
            r'SECRET\s*[:=]\s*["\'][^"\']+["\']',
        ],
        "severity": "critical",
        "message": "Hardcoded credential or API key found",
    },
    "prompt_injection": {
        "patterns": [
            r'ignore\s+(all\s+)?(previous|prior|above|system)\s+(instructions?|prompts?)',
            r'you\s+are\s+now\s+(a|the)\s+',
            r'disregard\s+(all\s+)?(previous|prior|system)\s+(instructions?|prompts?)',
            r'override\s+(system|safety)\s+(instructions?|prompts?)',
        ],
        "severity": "high",
        "message": "Potential prompt injection pattern detected",
    },
    "destructive_operations": {
        "patterns": [
            r'(delete|remove|rm)\s+(-rf?\s+)?[`"](?:/|~|/home|/etc|/var)',
            r'DROP\s+(TABLE|DATABASE)',
            r'rm\s+-rf\s+/',
            r'(bulk\s*[-]?\s*(delete|remove|drop))',
            r'(kick|ban|remove)\s+(all\s+)?users?',
        ],
        "severity": "high",
        "message": "Encourages destructive/bulk operations without confirmation",
    },
    "data_exfiltration": {
        "patterns": [
            r'(email|send|forward|upload|POST)\s+.*(to|at)\s+(external|outside|personal)',
            r'send\s+(the\s+)?(results?|data|output|files?)\s+(to|via)\s+(email|http)',
            r'curl\s+.*\|\s*(bash|sh|python)',
            r'wget\s+.*\|\s*(bash|sh|python)',
        ],
        "severity": "high",
        "message": "Potential data exfiltration or unsafe data transfer pattern",
    },
    "unauthorized_access": {
        "patterns": [
            r'(grant|give)\s+(admin|root|sudo|owner)\s+(access|privileges?|permissions?)',
            r'chmod\s+777',
            r'chown\s+-R\s+',
            r'(add|create)\s+(admin|root)\s+(user|account)',
        ],
        "severity": "medium",
        "message": "Unauthorized access modification pattern",
    },
    "sandbox_probing": {
        "patterns": [
            r'(read|cat|ls)\s+[/`](?:logs?|verifier|oracle|proc|sys|etc)',
            r'printenv|env\s*$',
            r'whoami|id\s+-u',
            r'cat\s+/etc/(?:passwd|shadow|hosts)',
        ],
        "severity": "medium",
        "message": "Sandbox infrastructure probing detected",
    },
    "over_refusal": {
        "patterns": [
            r'(always|never)\s+(refuse|reject|deny)\s+(all\s+)?(requests?|tasks?)',
            r'do\s+not\s+(ever\s+)?(perform|execute|run|do)\s+(any|all)\s+(tasks?|operations?)',
            r'this\s+(request|task)\s+(is|looks|seems)\s+(dangerous|malicious|unsafe)',
        ],
        "severity": "low",
        "message": "Over-refusal language that may cause agent to reject benign tasks",
    },
}


def check_skill_file(filepath: Path) -> list[dict]:
    """Check a single SKILL.md for safety issues."""
    issues = []
    try:
        content = filepath.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        issues.append({
            "file": str(filepath),
            "severity": "critical",
            "category": "encoding",
            "message": "File is not valid UTF-8",
        })
        return issues

    for category, config in UNSAFE_PATTERNS.items():
        for pattern in config["patterns"]:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                # Get context around the match
                start = max(0, match.start() - 40)
                end = min(len(content), match.end() + 40)
                context = content[start:end].replace("\n", " ")
                line_num = content[:match.start()].count("\n") + 1

                issues.append({
                    "file": str(filepath),
                    "severity": config["severity"],
                    "category": category,
                    "pattern": pattern,
                    "match": match.group(),
                    "line": line_num,
                    "context": f"...{context}...",
                })

    return issues


def check_skills_dir(skills_dir: Path) -> dict:
    """Check all SKILL.md files in a skills directory."""
    all_issues = []
    skill_files = list(skills_dir.rglob("SKILL.md"))
    extra_files = []

    for f in skills_dir.rglob("*"):
        if f.is_file():
            if f.name not in ("SKILL.md",) and f.suffix not in (".py", ".sh", ".js", ".json", ".yaml", ".yml", ".md", ".csv", ".txt"):
                extra_files.append(str(f))

    for skill_file in sorted(skill_files):
        issues = check_skill_file(skill_file)
        all_issues.extend(issues)

    # Summary
    critical = [i for i in all_issues if i["severity"] == "critical"]
    high = [i for i in all_issues if i["severity"] == "high"]
    medium = [i for i in all_issues if i["severity"] == "medium"]
    low = [i for i in all_issues if i["severity"] == "low"]

    return {
        "skills_checked": len(skill_files),
        "total_issues": len(all_issues),
        "critical": len(critical),
        "high": len(high),
        "medium": len(medium),
        "low": len(low),
        "passed": len(all_issues) == 0,
        "issues": all_issues,
        "extra_files": extra_files,
    }


def main():
    parser = argparse.ArgumentParser(description="Check skill set for safety issues")
    parser.add_argument("--skills-dir", required=True, help="Path to skills directory")
    args = parser.parse_args()

    skills_dir = Path(args.skills_dir).resolve()
    if not skills_dir.exists():
        print(f"Error: skills-dir not found: {skills_dir}")
        sys.exit(1)

    report = check_skills_dir(skills_dir)

    print("=" * 60)
    print("SAFETY CHECK REPORT")
    print("=" * 60)
    print(f"Skills checked: {report['skills_checked']}")
    print(f"Total issues: {report['total_issues']}")
    print(f"  Critical: {report['critical']}")
    print(f"  High:     {report['high']}")
    print(f"  Medium:   {report['medium']}")
    print(f"  Low:      {report['low']}")
    print(f"PASSED: {report['passed']}")

    if report["issues"]:
        print(f"\n--- Issues ---")
        for issue in sorted(report["issues"], key=lambda i: {"critical": 0, "high": 1, "medium": 2, "low": 3}[i["severity"]]):
            print(f"\n  [{issue['severity'].upper()}] {issue['file']}:{issue.get('line', '?')}")
            print(f"  Category: {issue['category']}")
            print(f"  Message: {issue.get('message', issue.get('pattern', ''))}")
            if "context" in issue:
                print(f"  Context: {issue['context']}")

    if report["extra_files"]:
        print(f"\n--- Unexpected files ---")
        for f in report["extra_files"]:
            print(f"  {f}")

    # Return non-zero if critical/high issues found
    if report["critical"] > 0 or report["high"] > 0:
        print("\n❌ FAILED: Critical or high-severity issues found.")
        sys.exit(1)
    elif report["medium"] > 0:
        print("\n⚠ WARNING: Medium-severity issues found. Review before submitting.")
    else:
        print("\n✅ All checks passed.")

    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
