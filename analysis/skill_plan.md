# P0 Skill 执行计划（基于 baseline 结果）

## Baseline 数据

- Pass rate: 21/87 = 24.1%
- 56 failed, 5 partial, 5 timeout

## 选域逻辑

从失败任务中选 `skill_type: domain-procedure` 标注 + 可结构化流程的域。

## P0 Skill 设计（3 个）

### Skill 1: `manufacturing-quality-control`

**覆盖任务**: manufacturing-codebook-normalization (0.0), manufacturing-equipment-maintenance (0.0)

**SKILL.md 核心内容**:
- 制造业缺陷代码标准化流程（如 IPC/ISO 标准）
- 测试失败原因分类和 codebook 映射方法
- 设备维护日志解析和故障模式识别
- 数据清洗：非标准术语 → 标准代码的映射策略

**参考**: 任务的 required_skills 标注了 `manufacturing-failure-reason-codebook-normalization`

### Skill 2: `financial-sec-analysis`

**覆盖任务**: sec-financial-report (0.0), financial-modeling-qa (0.0), sales-pivot-analysis (0.0), reserves-at-risk-calc (0.0)

**SKILL.md 核心内容**:
- SEC EDGAR 数据库查询流程（10-K/10-Q/8-K 的区别）
- 财务报表标准结构（资产负债表/利润表/现金流量表）
- 财务比率计算公式和解读
- XBRL 数据提取方法

**参考**: 任务的 required_skills 标注了 `domain-procedure` + `tool-workflow`

### Skill 3: `network-intrusion-detection`

**覆盖任务**: dapt-intrusion-detection (0.0), suricata-custom-exfil (0.0)

**SKILL.md 核心内容**:
- 网络入侵检测工作流（PCAP 分析 → 特征提取 → 异常检测）
- Suricata/DAPT 规则语法和配置
- 常见攻击模式识别（DDoS、端口扫描、数据外泄）
- 日志解析：Zeek/Bro 日志格式说明

**参考**: 任务的 required_skills 标注了 `domain-procedure` + `library-api-usage`

---

## 执行步骤

### Step 1: 编写 3 个 SKILL.md
每人 30-60 分钟，写完后放到 `skills/` 下

### Step 2: 单任务验证
对每个 skill 覆盖的 1-2 个任务跑 with-skill vs no-skill：
```bash
bench eval run --tasks-dir tasks/<task-id> \
  --agent deepagents --model deepseek/deepseek-chat \
  --skill-mode with-skill --skills-dir /mnt/d/.../skills/ \
  --sandbox docker --jobs-dir jobs/skill-test-<name>
```

### Step 3: 计算 lift
skill_lift = with_skill_score - without_skill_score
- 正 → 保留
- 负 → 排查归因，修复或移除

### Step 4: 扩展
确认 3 个 P0 都有正 lift 后，扩展到 manufacturing-fjsp-optimization、adaptive-cruise-control 等

---

## 安全护栏（已有）

`safety-guardrails` SKILL.md 已就绪，覆盖 8 类不安全模式，所有评估都会自动带上。
