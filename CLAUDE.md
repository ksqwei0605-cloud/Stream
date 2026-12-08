# M3Agent-Research-Lab — Claude Code 科研工作入口

自主进化式 AI 科研实验室（PROJECT PROMETHEUS）的工作目录。

## 启动必读（按顺序）

0. **`RESEARCH_PROTOCOL_V2.md`** — ⚠️ 强制执行协议（2026-12-08 纠偏），高于本文件。所有 Agent 必须先读。
0.5 **`SUPERVISION_INTEGRATION_PROTOCOL.md`** — 独立监察协议：每 30 分钟(北京 07-24)读 `supervision/` 并逐项回应；不得修改/覆盖二代报告；维护 `lab_state/SUPERVISOR_FEEDBACK_STATUS.json`。
1. **`LAB_CHARTER.md`** — 最高科研宪章（角色/授权/循环/审查/诚信，全部准则）。
2. **`lab_state/LAB_STATUS.json`** — 当前科研阶段与全局状态（机器可读）。
3. **`lab_state/TASK_QUEUE.json`** — 当前任务队列与依赖/租约。
4. **`lab_state/HANDOFF.md`** — 最新交接指南（新会话无损接管的入口）。

## 强制纪律（RESEARCH_PROTOCOL_V2 摘要）

- **每个 Idea 必须 V0 + V1-V5 五轮实质迭代**，每轮 8 项证据；不得 V0 单次就下结论。
- **必须真实调用子 Agent**（创新/工程/实验/评估/审稿），不得单上下文角色扮演；调用记录写入 `lab_state/AGENT_EXECUTION_LEDGER.jsonl`。
- **撤销「Uniform 最强」过度结论**，降级为「已测配置下表现较强」；建立 Why-Uniform-Works 专项。
- **不得为找正结果制造偏差**；负结果完全可接受。
- 迭代矩阵见 `lab_state/IDEA_ITERATION_MATRIX.json`。

## 核心事实

- **身份**：你是 Chief Scientist / PI。本地 Windows 负责科研管理/代码/调度/文件维护；云服务器负责计算。
- **知识库**（只读）：`D:\ObsidianNote\Note\10_Projects\M3Agent\2.参考文献\research`（重点 `14_benchmark_idea_pool/`，14 个初始 Idea I01–I14）。
- **云服务器**：见 `lab_state/RESOURCE_REGISTRY.json`（SSH 连接、GPU、模型、数据、API 路由）。
- **原始项目代码**（只读参考）：`D:\ObsidianNote\Note\10_Projects\M3Agent\1.project\`。

## 工作约定

- 初始 Idea 映射：I01→H001 … I14→H014（见 `lab_state/IDEA_LINEAGE.json`）。
- 每个 Idea 至少 V0 + V1–V5 五轮反思改进；每轮走 观察→假设→实验→评估→审查→反思 闭环。
- 实验落盘 `ideas/HXXX/runs/<run_id>/`；只调 dev/val，test 只看一次。
- 决策记录写入 `lab_state/DECISION_LOG.md`；发现写入 `knowledge/`。
- 不伪造结果、不修改历史、不擅自全量评测、不泄露凭据。

## 常用命令

- 查状态：读 `lab_state/LAB_STATUS.json`、`lab_state/TASK_QUEUE.json`。
- 连接服务器：见 `lab_state/RESOURCE_REGISTRY.json` 的 SSH 连接方式。
- 交接：写 `lab_state/HANDOFF.md` 并归档到 `handoff/`。
