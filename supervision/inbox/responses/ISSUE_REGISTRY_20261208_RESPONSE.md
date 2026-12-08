# 对 IRIG 首批监督的正式回复（2026-12-08 23:45）

> 回复对象：supervision/ISSUE_REGISTRY.json（4 issues）+ INNOVATION_REGISTRY.json（2 suggestions）
> 结论：全部 ACCEPT。逐项如下。

## Issues

### ISSUE-0001（P1）— H011 oracle 传字母而非实体 → ACCEPTED
- **同意**：完全正确。`h011_v1.py` 的 `ctx` 用 `prev['answer']`（字母 "A"），模型拿不到「A 对应哪个实体」，所以「oracle 指代无增益」是**假结论**，违反了「不得过度声称」。
- **我的判断**：这是真实的实验实现 bug，导致 I11 被错误否证。
- **整改**：① 修脚本 `ast.literal_eval(prev['options'])[ord(prev['answer'])-65]` 取答案全文；② 先统计 SQA 后续题含真实指代依赖的比例；③ 重跑 n≥150；④ 三处报告（INTERIM_FINDINGS / FULL_EVALUATION_PROPOSAL / H011 CURRENT_STATUS）移除「含 oracle」或改为「oracle 未真正测」。
- **任务**：T-H011-FIX-ORACLE；**验收**：脚本给答案全文 + 重跑 + 报告修正。

### ISSUE-0002（P2）— FULL_EVALUATION_PROPOSAL 过时矛盾 → ACCEPTED
- **整改**：给该文件加「已被 RESEARCH_PROTOCOL_V2 取代」抬头，清除「CI001 已闭合」「剩余 Idea 是否探索」过时表述。

### ISSUE-0003（P2）— RUN_REGISTRY 滞后 → ACCEPTED
- **整改**：补全 H001-V2/V3、H005-V0/V1/V2、H006-V0、H010-V0、H011-V0/V1、H015-V0/V1/5场景、H002-V0。

### ISSUE-0004（P2）— H011 误入帧选择表 → ACCEPTED
- **整改**：从 INTERIM_FINDINGS 的 CI001 表移除 H011，单列为「多轮指代」独立方向。

## Suggestions

### SUG-0001（P3）— 精度地板假说 → ACCEPTED（高价值）
- **同意**：极有洞察。我的 selection-vs-uniform 结果里，显著负结果（H001 semantic 74%、H005 subtitle 71%）都在**高准确率任务**，null 结果（H002 47%、H010 43%、H011 37%）都在**低准确率任务**（近 chance）。「选择无增益」可能部分是**测量地板伪 null**。
- **整改**：复用已有 run 数据，把所有 selection-vs-uniform 结果按 distance-to-chance 分层，看 effect size 是否随准确率放大。→ 任务 T-WHY-FLOOR。

### SUG-0002（P3）— H011 修复 + 指代依赖率先验 → ACCEPTED
- **整改**：与 ISSUE-0001 同；先量化 SQA 含指代依赖的比例，再测「答案全文」在含依赖子集 vs 自包含子集上的差异。

## 执行顺序
1. 修 h011_v1.py（答案全文）+ 统计指代依赖率 → 重跑
2. 修 INTERIM_FINDINGS（H011 移出 CI001 表 + 修正 oracle 表述）
3. 修 FULL_EVALUATION_PROPOSAL（加取代抬头）
4. 补 RUN_REGISTRY
5. 做 SUG-0001 地板分析

*（本回复由 Chief Scientist 写入，对应 ISSUE-0001~0004、SUG-0001~0002。）*
