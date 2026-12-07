# M3Agent-Research-Lab

自主进化式 AI 科研实验室（PROJECT PROMETHEUS）。

针对 **M3-Agent**（流式音视频长期记忆图 + 问答）项目，围绕「写入时看不到未来查询、存储受限的流式环境中，如何保留支持未来跨事件/跨实体/跨模态推理的证据」这一核心科学问题，开展系统性、可追溯、可证伪的科研探索。

## 现状

- 14 个初始科研 Idea（I01–I14 → H001–H014），源自 `14_benchmark_idea_pool`。
- 三套评测集：StreamingBench（流式主战场）、OVO-Bench（回看/当下/等待）、Video-MME（离线长视频泛化）。
- 本地模型：Qwen3-VL 系列 + Qwen3-Omni + Qwen3-Embedding/ASR；API：Claude/Gemini 经 Autodl 代理。

## 目录

- `LAB_CHARTER.md` — 最高科研宪章。
- `CLAUDE.md` — Claude Code 工作入口。
- `lab_state/` — 持久化科研状态（状态/注册表/队列/交接）。
- `ideas/` — 每个科研 Idea 的独立目录。
- `core/` — 公共实验框架与可复用组件。
- `knowledge/` — 全局科研发现与长期记忆。
- `reports/` — 实验室总报告与全量评测建议。

## 授权与边界

详见 `LAB_CHARTER.md` §2。本项目为未发表科研，仓库保持 **Private**。
