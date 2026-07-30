#!/bin/bash
for t in manufacturing-codebook-normalization manufacturing-fjsp-optimization sec-financial-report dapt-intrusion-detection adaptive-cruise-control; do
    echo "=== $t ==="
    head -30 "/root/skillsbench/tasks/$t/task.md" 2>/dev/null
    echo ""
done
