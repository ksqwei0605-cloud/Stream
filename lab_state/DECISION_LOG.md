# DECISION_LOG — 科研决策日志

> 记录 Chief Scientist 的关键决策及其理由。按时间倒序追加，不修改历史条目。

## 2026-12-07

### D001 — 实验室工作目录定位
- **决策**：实验室代码+状态置于本地 `D:\M3Agent-Research-Lab`（git/GitHub + 便捷开发），云服务器 `/root/autodl-tmp/M3Agent-Research-Lab` 放完整克隆执行计算；两者通过 git 同步。
- **理由**：(1) 宪章 §8 明确「本地负责科研管理/代码开发/文件维护，云负责计算」；(2) 计算、模型、数据都在服务器，代码需在服务器执行；(3) 本地 Write/Edit 工具便捷，git 双向同步兼顾两者。
- **备注**：不将实验产物写入 Obsidian 原始知识库（只读）。

### D002 — 换 hf-mirror 加速下载的结论：瓶颈在服务器出口带宽
- **决策**：不改用 hf-mirror 做大模型加速（原方案），因为实测瓶颈是服务器出口带宽约 9-10 MB/s，与下载源无关。
- **证据**：仅 ModelScope×3 = 9MB/s；ModelScope×3 + aria2c 16连接灌 hf-mirror 仍 = 9MB/s；hf-mirror 单流 curl 下 2GB 超时(<17MB/s)。三种方式总 RX 全被压在 ~9MB/s。
- **附带修复**：hf-mirror 曾因 `brotli 1.0.9` 版本 bug 无法用（httpx2 解压崩溃），升级 `brotli 1.2.1` 后恢复，现可作为可用兜底源。

### D003 — 首轮实验主 reader 用本地模型，不依赖 API
- **决策**：I01/I05/I10 首轮 smoke/主表用本地 Qwen3-VL-4B（smoke）/8B（主表），评估用 MCQ 字母精确匹配；API 仅用于上界/裁判/hard case 子集。
- **理由**：本地模型已下载完成且可复现；API 走 Autodl 代理（Claude/Gemini）用于上界，避免首轮被 API 配额/限流阻塞。

### D004 — 初始 Idea 编号映射
- **决策**：I01→H001 … I14→H014，H 编号作为实验室规范 ID，I 编号保留为 source_id。
- **理由**：宪章 §5/§23 示例用 HXXX，便于分支 H001-A-V1 命名与谱系记录。

### D005 — 待办：GitHub 认证
- **状态**：gh 未安装（可 winget 安装）；git 已配 GCM + SSH 密钥(id_ed25519/id_rsa)；github.com 可达(200)。需确认 SSH 密钥映射到 ksqwei0605-cloud 账号后创建 private 仓库。

### D006 — GitHub 仓库确定并推送（2026-12-07）
- **决策**：使用用户建好的仓库 `git@github.com:ksqwei0605-cloud/Stream.git`，SSH 推送；本地 main 已推到 origin/main。
- **理由**：SSH 密钥已映射 ksqwei0605-cloud；用户选定仓库名 Stream。
- **用户反馈**：遇到 GitHub 这类基础设施问题不要停止实验，继续做；用户自己会看问题。

### D007 — 进度汇报机制（2026-12-07）
- **决策**：白天每 30 分钟自动进度汇报（Cron `13,43 7-23 * * *`），夜间(0-7点)不汇报；每次更新 `lab_state/PROGRESS.md` 并输出终端简报；需要用户拍板的事在汇报中提出。
- **理由**：用户希望有空随时视察进度，且夜间不被打扰。

### D008 — H015 方向决策 + I10 数据 Gate 0（2026-12-08）
- **决策**：不等 A/B/C 确认，自主推进 B（向量侧压缩）→ 注册为 H015；结果：float32 量化 2.22x 无损、float16 约 4x 近无损、PCA 有损。
- **I10 Gate 0**：Contextual CSV（MCU/ACU）500 题涉及 50 个 sample，但 sample_N 在 real/omni/sqa/proactive 四目录均存在且无专门 MCU/ACU 目录 → **MCU/ACU 视频缺失/映射不可靠，I10 核心实验本轮不可执行**；仅 CT(计数)子集可用（Real-Time）。

### D009 — 流程审计修正（2026-12-08，用户指正）
- **问题**：此前探索是「单上下文、单次 V0 就下结论」，未真正做到宪章要求的「多 Agent 协作 + V0-V5 五轮迭代 + 独立审查」；「uniform 最强」被过度声称成「元发现闭合」，且被错误泛化到「所有方法不如均匀」。
- **用户三点决策**：① 全量评测暂不做；② 模型用本地（API 仅 Claude 5.5/Gemini）；③ 剩余 6 个 Idea 全部跑完；要求找「真正有用、和均匀不一样」的正结果。
- **修正**：① 真正派子 Agent（创新科学家/算法工程师/审稿人）分工；② 每个 Idea 走 V0-V5 实质迭代；③ CI001 降级为「帧选择维度的 V0 初步结论」；④ 优先攻不同维度的 Idea（I08 空间裁剪、I09 跨模态、I14 音频、I04 事件卡）。

### D010 — torch/torchvision 版本不匹配（2026-12-09，我引起的 infra 事故）
- **事故**：为 I09 音频实验装 torchaudio 时，第一次 `pip install torchaudio`（未 --no-deps、未 pin 版本）把 torch 从 2.8.0+cu128 升级到 2.15.0+cu132，与 torchvision 0.23.0+cu128 不匹配，导致 `torchvision::nms does not exist` + Qwen3-Omni import 失败。
- **教训**：装 torch 生态包必须 --no-deps + pin 版本（或显式 --index-url 同一 cu 版本）；否则 pip 会静默升级 torch。
- **修复（部分）**：torchvision 升级到 0.29.2 匹配 torch 2.15，nms 恢复；ASR 改用 soundfile。
- **残留问题（2026-12-09 后补，最终根因更正）**：`Qwen3OmniMoeTalkerConfig has no attribute audio_config` 的**真正根因不是 torch，而是 transformers 版本冲突**——Qwen3-Omni 模型 config 写 `transformers_version: 4.57.0.dev0`，而服务器装的是 5.26.0；transformers 5.x 改了 Omni config 结构（talker_config 期望有 audio_config）。torch 已降回 2.8.0+cu128 恢复原状，但 audio_config 依旧。**修复方向：降 transformers 到 4.57.x 或用独立 conda 环境装 4.57 跑 Omni（需确认 Qwen3-VL 系列在 4.57 下兼容）**。教训：装新模型先读模型卡的 transformers_version 要求，别假设最新 transformers 兼容。
