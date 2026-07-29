# BenchFlow - Agent Skill Lift

Kaggle competition entry for [BenchFlow - Agent Skill Lift](https://www.kaggle.com/competitions/skill-lift/overview).

## Structure

```
skills/          # ★ Submission: skill set (SKILL.md + scripts/ + references/)
analysis/        # Task landscape analysis & baseline results
experiments/     # Evaluation runs & summaries
validation/      # Local validation scripts
submission/      # Build scripts & writeup
```

## Setup

```bash
# Install BenchFlow SDK
uv tool install --python 3.12 "benchflow>=0.6.2,<0.7"

# Clone SkillsBench tasks
git clone https://github.com/benchflow-ai/skillsbench.git
cd skillsbench && uv sync --locked
```

## Evaluation

```bash
# Run with skills
bench eval run --tasks-dir tasks/<id> --agent openhands --model <model> \
  --skill-mode with-skill --skills-dir ../skills/ --sandbox docker

# Run without skills (baseline)
bench eval run --tasks-dir tasks/<id> --agent openhands --model <model> \
  --skill-mode no-skill --sandbox docker
```
