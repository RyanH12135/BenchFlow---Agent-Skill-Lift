# BenchFlow Agent Skill Lift — 操作记录

## 环境信息

| 项 | 值 |
|------|------|
| OS | Windows 11 + WSL2 Ubuntu |
| WSL 用户 | root（工具安装）、herui02（交互） |
| 项目路径 | `D:\my_own\BenchFlow---Agent-Skill-Lift` (Windows) = `/mnt/d/my_own/BenchFlow---Agent-Skill-Lift` (WSL) |

## 安装步骤

### 1. 安装 BenchFlow SDK（必须在 WSL/Linux 下，Windows 缺 fcntl 模块）

```bash
# WSL root 内：
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env
uv tool install --python 3.12 "benchflow>=0.6.2,<0.7"   # → v0.6.5

# 安装 Docker
apt-get update && apt-get install -y docker.io docker-compose-v2 git
```

### 2. 克隆 SkillsBench

```bash
cd ~
git clone --depth 1 https://github.com/benchflow-ai/skillsbench.git   # 87 tasks
```

### 3. 配置 API Key

```bash
export DEEPSEEK_API_KEY="<your-deepseek-api-key>"
export OPENAI_API_KEY="$DEEPSEEK_API_KEY"  # DeepSeek 兼容 OpenAI 协议
export LLM_API_KEY="$DEEPSEEK_API_KEY"
```

## 关键踩坑

### 模型名必须加 LiteLLM provider 前缀

❌ `--model deepseek-v4-pro` → LiteLLM 路由到 OpenAI API → 401 错误  
✅ `--model deepseek/deepseek-chat` → LiteLLM 识别为 DeepSeek provider → 正常

LiteLLM 支持的 DeepSeek 模型：`deepseek/deepseek-chat`、`deepseek/deepseek-reasoner`

### Agent 协议兼容性

| Agent | DeepSeek | 原因 |
|-------|----------|------|
| deepagents | ✅ | openai-completions 协议 |
| openhands | ✅ | openai-completions 协议 |
| pi-acp | ✅ | openai-completions 协议 |
| claude-agent-acp | ❌ | 只要 anthropic-messages |
| codex-acp | ❌ | 只要 openai-responses |
| openclaw | ❌ | 不支持自定义模型名 + Node.js 版本不匹配 |

### 运行命令

```bash
# WSL root 内：
service docker start
export PATH="/root/.local/bin:$PATH"
export DEEPSEEK_API_KEY="<your-deepseek-api-key>"
export OPENAI_API_KEY="$DEEPSEEK_API_KEY"
cd /root/skillsbench

# 验证任务结构
bench tasks check tasks/offer-letter-generator

# 单任务 — oracle（参考解法）
bench eval run --tasks-dir tasks/offer-letter-generator --agent oracle --sandbox docker

# 单任务 — no-skill baseline
bench eval run --tasks-dir tasks/offer-letter-generator \
  --agent deepagents --model deepseek/deepseek-chat \
  --skill-mode no-skill --sandbox docker --jobs-dir jobs/test

# 批量 baseline（全部 87 任务）
bench eval run --tasks-dir tasks \
  --agent deepagents --model deepseek/deepseek-chat \
  --skill-mode no-skill --sandbox docker --concurrency 3 \
  --jobs-dir jobs/baseline-full

# 带 skill 运行
bench eval run --tasks-dir tasks/offer-letter-generator \
  --agent deepagents --model deepseek/deepseek-chat \
  --skill-mode with-skill \
  --skills-dir /mnt/d/my_own/BenchFlow---Agent-Skill-Lift/skills \
  --sandbox docker --jobs-dir jobs/test-with-skill
```

## Baseline 当前状态 (2026-07-29)

- Model: deepseek/deepseek-chat (→ deepseek-v4-flash)
- Agent: deepagents
- 进度: 34/87 (39%)
- Pass rate: 21.9% (7 passed, 25 failed, 2 errored)
- ETA: ~6.5 小时

## 项目文件

```
skills/safety-guardrails/SKILL.md   — 通用安全护栏（8 类不安全模式防护）
validation/run_baseline.py          — 批量 no-skill baseline
validation/run_eval.py              — with/without skill 对比评估
validation/measure_lift.py          — lift 分数计算
validation/check_safety.py          — SKILL.md 安全扫描
submission/build_zip.py             — 打包 submission.zip
```

## 下一步

1. 等待 87 任务 baseline 完成
2. 按"低分 + 可结构化流程"选域
3. 设计 3-4 个 P0 domain skill
4. 跑 lift 验证
5. 交叉模型验证（需额外 API key）
6. 迭代 → 提交
