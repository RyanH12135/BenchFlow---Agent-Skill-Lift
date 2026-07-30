#!/bin/bash
JOBS_DIR="/root/skillsbench/jobs/baseline-full/2026-07-29__15-43-50"
cd "$JOBS_DIR" || exit 1
for d in */; do
    t=${d%%__*}
    r=$(cat "$d/verifier/reward.txt" 2>/dev/null || echo "N/A")
    echo "$r|$t"
done | sort -t'|' -k1 -rn
