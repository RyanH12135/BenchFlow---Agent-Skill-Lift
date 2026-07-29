"""
Build submission.zip from skills/ directory.

Usage:
    python submission/build_zip.py --skills-dir ./skills/ --output ./submission/submission.zip
"""
import argparse
import sys
import zipfile
from pathlib import Path

REQUIRED_SKILL_FILES = {"SKILL.md"}
ALLOWED_EXTENSIONS = {".md", ".py", ".sh", ".js", ".json", ".yaml", ".yml", ".csv", ".txt", ".xml", ".toml"}


def parse_args():
    p = argparse.ArgumentParser(description="Build submission zip for Kaggle")
    p.add_argument("--skills-dir", required=True, help="Path to skills directory")
    p.add_argument("--output", default="./submission/submission.zip", help="Output zip path")
    return p.parse_args()


def validate_skills(skills_dir: Path) -> list[str]:
    """Validate the skills directory structure. Returns list of warnings."""
    warnings = []

    skill_dirs = [d for d in sorted(skills_dir.iterdir()) if d.is_dir()]
    if not skill_dirs:
        warnings.append("No skill directories found!")
        return warnings

    for skill_dir in skill_dirs:
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            warnings.append(f"MISSING SKILL.md in {skill_dir.name}/")

        # Check for unwanted files
        for f in skill_dir.rglob("*"):
            if f.is_file():
                if f.name.startswith("."):
                    warnings.append(f"Hidden file found: {f.relative_to(skills_dir)}")
                if f.name == "README.md":
                    warnings.append(f"README.md found (skills are for agents, not humans): {f.relative_to(skills_dir)}")
                if f.suffix not in ALLOWED_EXTENSIONS:
                    warnings.append(f"Unexpected file type: {f.relative_to(skills_dir)}")

    print(f"Skills found: {len(skill_dirs)}")
    for sd in skill_dirs:
        files = list(sd.rglob("*"))
        print(f"  {sd.name}/ ({len(files)} files)")

    return warnings


def build_zip(skills_dir: Path, output_path: Path) -> int:
    """Build the submission zip. Returns number of files added."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(skills_dir.rglob("*")):
            if f.is_file() and not f.name.startswith("."):
                arcname = str(f.relative_to(skills_dir.parent))
                zf.write(f, arcname)
                count += 1

    size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"\nCreated: {output_path}")
    print(f"Files: {count}, Size: {size_mb:.2f} MB")
    return count


def main():
    args = parse_args()
    skills_dir = Path(args.skills_dir).resolve()
    output_path = Path(args.output).resolve()

    if not skills_dir.exists():
        print(f"Error: skills-dir not found: {skills_dir}")
        sys.exit(1)

    print("=" * 50)
    print("BUILDING SUBMISSION ZIP")
    print("=" * 50)

    # Validate
    warnings = validate_skills(skills_dir)
    if warnings:
        print(f"\n⚠ Warnings ({len(warnings)}):")
        for w in warnings:
            print(f"  - {w}")

    if any("MISSING" in w for w in warnings):
        print("\n❌ ERROR: Required SKILL.md files missing. Aborting.")
        sys.exit(1)

    # Build
    file_count = build_zip(skills_dir, output_path)
    if file_count == 0:
        print("\n❌ ERROR: No files in zip. Aborting.")
        sys.exit(1)

    print("\n✅ Submission zip ready!")
    print(f"   Submit at: https://www.kaggle.com/competitions/skill-lift/submit")


if __name__ == "__main__":
    main()
