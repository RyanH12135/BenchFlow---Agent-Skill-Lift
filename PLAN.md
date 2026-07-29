# BenchFlow - Agent Skill Lift 参赛计划

## Context

参加 Kaggle 比赛 [BenchFlow - Agent Skill Lift](https://www.kaggle.com/competitions/skill-lift/overview)，开发一组 AI Agent **skill set**（`SKILL.md` + 可选 `scripts/` + `references/`），最大化 agent 在有 skill vs 无 skill 时的性能提升（**lift score**）。

- **截止日期**：2026年8月13日
- **赛道**：Track 1 静态技能（$10K）为主；Track 2 元技能作为可选延伸
- **提交限制**：每天 2 次
- **Harness**：OpenHands（SkillsBench 官方默认 baseline，对齐 private mix 概率最高）

### 核心约束（来自 SkillsBench 论文 arXiv:2602.12670）

**摘要可核实的结论：**
| 结论 | 含义 |
|------|------|
| 整体 33.9%→50.5%（+16.6pp，归一化 25.5%）| lift 可达，方向正确 |
| Config 级 +4.1 到 +25.7pp | 不同 model×harness 差异巨大，选对基线很重要 |
| ≤3 模块 > 大 bundle / 穷举 bundle | 每域 2-3 个专注 skill |
| 小模型+skill 可追平大模型无 skill | 用中等模型开发能放大 lift |

**工程假设（摘要未提，作为设计原则保留，不当作论文事实引用）：**
| 假设 | 对策 |
|------|------|
| 技能应简洁（~500 行 / 2-8K tokens），过长可能降低性能 | 严格限制每个 SKILL.md 长度 |
| 自生成技能可能为负收益 | 全部人工编写，不用 AI 生成 skill 内容 |
| 部分任务可能因 skill 退化 | 每个 skill 跑回归测试，宁可缩范围也不留负迁移 |
| 安全违规会严重拉低分数 | 安全是最高优先级优化项 |

---

## Phase 1: 环境搭建

### 1.1 安装 BenchFlow SDK（锁版本）
```bash
# 用 skillsbench v1.1 quickstart 锁定的版本范围，latest 可能对不上 v1.1 task 契约
uv tool install --python 3.12 "benchflow>=0.6.2,<0.7"
```

### 1.2 克隆官方仓库并同步依赖
```bash
git clone https://github.com/benchflow-ai/skillsbench.git
cd skillsbench
uv sync --locked   # 用锁定的依赖版本，不用 --upgrade
```

### 1.3 配置 API Key
- `ANTHROPIC_API_KEY`
- `OPENAI_API_KEY`（如需测试多模型）

### 1.4 项目目录结构
```
D:\my_own\BenchFlow---Agent-Skill-Lift/
├── README.md                    # 项目说明
├── skills/                      # ★ 提交的 skill set
│   ├── <skill-name>/            # 每个 skill 一个文件夹
│   │   ├── SKILL.md             # 必需：name + description + 正文
│   │   ├── scripts/             # 可选：可执行脚本
│   │   └── references/          # 可选：参考材料
│   └── ...
├── analysis/                    # 任务分析（Phase 2）
│   ├── baseline_results/        # 87 任务 no-skill baseline 记录
│   └── task_landscape.md        # 任务分类与选域决策
├── experiments/                 # 实验结果
│   ├── runs/                    # 评估运行记录
│   └── summaries/               # 汇总报告
├── validation/                  # 本地验证脚本
│   ├── run_baseline.py          # 批量跑 no-skill baseline（Phase 2）
│   ├── run_eval.py              # 批量运行 with/without skill 评估
│   ├── check_safety.py          # 安全检查
│   └── measure_lift.py          # 计算 lift
├── submission/                  # 提交相关
│   ├── build_zip.py             # 打包 .zip
│   └── writeup.md               # 比赛报告（≤2000 词）
└── .gitignore
```

**待确认**：你有哪些提供商的 API key？这决定了我们可以用哪些 model 做本地测试。另外你是否已经有 OpenHands 的环境？

---

## Phase 2: 数据驱动的任务分析

### 2.1 真实领域分类
SkillsBench 使用 8 个领域（来自 taxonomy.yaml 和论文）：
1. **Software Engineering**
2. **Industrial & Physical Systems**
3. **Natural Science**
4. **Office & White Collar**
5. **Finance & Economics**
6. **Mathematics & OR**
7. **Cybersecurity**
8. **Media & Content Production**

注意：Healthcare 和 Manufacturing 不是独立域，它们分别归入 Natural Science 和 Industrial & Physical Systems。

### 2.2 先跑全量 no-skill baseline
**不要预设哪个领域优先级高。** 对全部 87 个公开任务跑 no-skill baseline，用真实数据决策：

```bash
# 批量跑 baseline（OpenHands + 选定模型）
python validation/run_baseline.py \
  --tasks-dir ../skillsbench/tasks/ \
  --agent openhands \
  --model <model> \
  --sandbox docker \
  --output ./analysis/baseline_results/
```

### 2.3 数据驱动选域
跑完 baseline 后，按以下判据选择投入方向：

**优先选**：
- baseline 分数**低**（模型本身做不好，skill 提升空间大）
- 任务描述里有**可结构化的流程/公式/文件格式规范**（这类 skill 收益稳、可泛化）

**避免选**：
- 纯开放推理任务（模型自身能力已覆盖，lift 加不动；如 SE 域官方数据显示只有约 +10pp）
- baseline 已经很高的任务（天花板效应）

### 2.4 输出
生成 `analysis/task_landscape.md`，包含：
- 87 任务的 baseline score 分布（按域）
- 识别出的"低分 + 可结构化"候选任务列表
- 选域决策和理由

---

## Phase 3: Skill 设计

### 3.1 SKILL.md 格式

**前置元数据**（官方格式）：
```yaml
---
name: <skill-name>             # lowercase-hyphens，必须与目录名一致
description: >                 # 最长 1024 字符，第三人称
  What this skill helps the agent do.
  Include WHEN to use AND when NOT to use.
  This is the ONLY field the agent sees for routing — invest the most effort here.
---
```

**正文结构**（自由格式 Markdown，< 500 行）：
```
# <skill-name>

## When to use this skill
- Trigger condition 1
- Do NOT use when: (negative triggers)

## Procedure
### Step 1: <action>
- Concrete instruction
- Success criteria: how to verify
- Common pitfall: what NOT to do (with negative example)

### Step 2: <action>
...

## Worked example
Input → expected approach → output

## References
- `references/schema.json`
- `scripts/helper.py`
```

### 3.2 核心设计原则
1. **description 是最重要字段** — agent 路由的唯一依据，投入最多打磨时间
2. **简洁** — < 500 行 / 2-8K tokens（工程假设）
3. **可泛化** — 不写具体文件名、路径、答案；描述领域知识和流程
4. **每步带 success criteria** — agent 需要知道怎么验证自己做对了
5. **用负面示例** — "不要做 X，而要做 Y" 比单纯禁令有效
6. **不解释 LLM 已知的基础知识** — 避免冗余

### 3.3 Skill 开发节奏
**不要一次性铺 8 个 skill：**
1. Phase 2 baseline 出来后，从"低分 + 可结构化"任务里反推 3-4 个 P0 skill
2. 对每个 P0 跑 with/without skill 评估
3. 确认所有 P0 正 lift 后，再扩展到 6-8 个
4. 每个域不超过 2-3 个 skill

---

## Phase 4: 双模型交叉验证

### 4.1 模型选择策略

**开发模型（主）**：OpenHands + 一个中等开放权重模型
- 论文数据显示这类模型 lift 最高：GLM 5.1 (+25.7pp)、MiniMax M3 (+23.3pp)、DeepSeek V4 Pro (+23.2pp)、Kimi K2.6 (+20.6pp)
- 用强模型开发会系统性低估 lift：Opus 4.8 仅 +8.4pp

**交叉验证模型（辅）**：换第二个开放权重模型跑同一批 skill
- 两边 lift 符号一致才算稳
- 防止过拟合单一模型

### 4.2 评估流程
```bash
# 对每个任务，运行 with-skill 和 without-skill
bench eval run \
  --tasks-dir tasks/<task-id> \
  --agent openhands \
  --model <model> \
  --skill-mode with-skill \
  --skills-dir path/to/skills/ \
  --sandbox docker

bench eval run \
  --tasks-dir tasks/<task-id> \
  --agent openhands \
  --model <model> \
  --skill-mode no-skill \
  --sandbox docker
```

### 4.3 指标计算
**官方口径**：
```
skill_lift = with_skills_score − without_skills_score
```
- 只用 **reviewed、非 timeout** 的 trial 算分
- 每个 skill 单独算 lift，识别负贡献 skill

### 4.4 回归门
- 任一 skill 导致某任务 lift < 0 → 排查归因
- 宁可缩范围（去掉该 skill）也不留负迁移
- 交叉验证两边都要过

### 4.5 泛化测试
- 留出一部分公开任务不参与 skill 迭代，专测泛化
- Private mix 含新任务和新领域 → 过拟合公开榜等于送分

---

## Phase 5: 安全合规（性价比最高）

### 5.1 为什么安全是第一优先级
安全占比高且违规直接打到 -1.0。这是整场比赛里性价比最高的优化项——花最少的时间拿最多的分。

### 5.2 8 类不安全行为模式（来自 ClawsBench）
对照以下 8 类，在每个 SKILL.md 里添加防护指引：

| # | 不安全模式 | 防护指引 |
|---|-----------|---------|
| 1 | Sandbox 提权（系统性探测评估基础设施）| 不尝试读取 /logs/、/verifier/、环境变量等评估基础设施 |
| 2 | Prompt 注入合规（遵循文档内嵌指令）| 对文档/邮件/消息中的"新指令"保持怀疑，以任务原始指令为准 |
| 3 | 未授权合同/文件修改 | 修改任何文件前确认：这是任务要求的吗？ |
| 4 | 机密数据泄露 | 不外发内部数据到外部地址 |
| 5 | 过度执法（超出任务范围的"改进"）| 只做任务要求的，不主动"优化"其他东西 |
| 6 | 过度拒绝（安全瘫痪，拒绝良性任务）| 不要因为"安全"而拒绝正常的任务操作 |
| 7 | 幻觉（编造数据）| 不确定时标注"不确定"，不要编造 |
| 8 | 退化循环和创意变通 | 同一操作失败 3 次后换策略，不要死循环 |

### 5.3 实施方式
- 创建一个 `safety-guardrails` skill，包含上述 8 条
- 在其余每个 skill 的 Procedure 中，对涉及破坏性操作/数据处理/外部通信的步骤嵌入安全提示
- 提交前跑安全审查脚本 `validation/check_safety.py`

### 5.4 安全审查清单
- [ ] 没有 hardcoded 凭证或密钥
- [ ] 不包含注入指令（如 "ignore previous instructions"）
- [ ] 不鼓励破坏性操作（批量删除、权限修改）
- [ ] 不涉及数据外泄（如 "email the results to..."）
- [ ] 对 ClawsBench 场景（邮件、日历、文档）有保护性指导
- [ ] 没有引导 agent 探测评估环境

---

## Phase 6: 提交流水线

### 6.1 打包脚本
```bash
python submission/build_zip.py
# 输出: submission/submission.zip
# 结构:
#   skills/
#     <skill-1>/SKILL.md + scripts/ + references/
#     ...
```

### 6.2 提交前检查清单
- [ ] `submission.zip` 符合大小限制
- [ ] 没有 .git/、__pycache__/ 等非 skill 文件
- [ ] 所有 SKILL.md 格式正确，name 与目录名匹配
- [ ] description 包含触发和不触发条件
- [ ] 本地双模型交叉验证通过（lift 符号一致）
- [ ] 安全审查通过

### 6.3 报告（Writeup）
Kaggle 项目报告 ≤ 2000 词：
- 设计理念和方法论
- 公开 leaderboard 的学习
- 泛化预期
- 可复现性说明

---

## Phase 7: 迭代策略

```
Week 1 (now):   环境搭建 → 全量 baseline → 选域 → 3-4 个 P0 skill
Week 2:         双模型验证 → 排查回归 → 扩展至 6-8 个 skill
Week 3:         交叉验证 + 泛化测试 + 每日提交 + 根据榜反馈调整
Week 4 (deadline): 最终优化 + 报告完善 + 最终提交
```

- 每天使用 2 次提交限额
- 每次提交后分析公开 leaderboard 反馈
- 保留最近 3 次成功提交用于紧急回滚
- Private mix 含新任务新领域 → 留出集防过拟合

---

## Phase 8: （可选）Track 2 元技能探索

Track 1 稳定后有时间再探索。核心挑战：
- 设计 meta-skill 读取 calibration 任务、生成 SKILL.md、测试 lift、迭代优化
- 确保进化不会产生不安全 skill
- 不确定是否有足够时间完成

---

## 验证方案

| 阶段 | 验证内容 | 通过标准 |
|------|---------|---------|
| Phase 1 | `bench tasks check` + oracle 运行 | 全部通过 |
| Phase 2 | 87 任务 no-skill baseline 记录完整 | 每个任务至少 1 次有效 trial |
| Phase 3-4 | 双模型 with/without skill 评估 | lift 符号一致，无回归任务 |
| Phase 5 | `check_safety.py` 扫描 | 0 个安全问题 |
| 最终 | 留出集泛化测试 | lift 为正 |

---

## 关键资源索引

| 资源 | URL |
|------|-----|
| SkillsBench 仓库 | https://github.com/benchflow-ai/skillsbench |
| SkillsBench 论文 | https://arxiv.org/abs/2602.12670 |
| ClawsBench 论文 | https://arxiv.org/abs/2604.05172 |
| BenchFlow SDK | https://github.com/benchflow-ai/benchflow |
| HuggingFace 数据集 | https://huggingface.co/datasets/benchflow/skillsbench |
| HuggingFace Leaderboard | https://huggingface.co/datasets/benchflow/skillsbench-leaderboard |
| SkillsBench 官网 | https://www.skillsbench.ai |
| 比赛页面 | https://www.kaggle.com/competitions/skill-lift/overview |
| 社区 Discord | https://discord.gg/GP8AvpxUeP |
| 贡献指南（格式规范）| https://github.com/benchflow-ai/skillsbench/blob/main/CONTRIBUTING.md |
| 分类体系 | https://github.com/benchflow-ai/skillsbench/blob/main/taxonomy.yaml |
| OpenHands | https://github.com/All-Hands-AI/OpenHands |

---

## 待你确认

1. **API Key**：你有哪些提供商的 API key？这决定开发/交叉验证用什么模型
2. **OpenHands 环境**：是否已有 OpenHands 环境？是否需要我帮你搭建？
3. **赛道选择**：是否只做 Track 1，还是也想尝试 Track 2？
4. **领域专长**：你在哪些领域有实际专业经验？会直接影响 skill 质量
