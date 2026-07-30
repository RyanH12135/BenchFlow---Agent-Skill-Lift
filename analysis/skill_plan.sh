#!/bin/bash
# Check existing curated skills in failed tasks for reference
for t in manufacturing-codebook-normalization manufacturing-fjsp-optimization sec-financial-report dapt-intrusion-detection adaptive-cruise-control; do
    echo "=== $t — existing skills ==="
    ls "/root/skillsbench/tasks/$t/environment/skills/" 2>/dev/null || echo "(none)"
    echo ""
done
