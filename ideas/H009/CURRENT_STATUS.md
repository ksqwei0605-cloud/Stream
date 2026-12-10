# H009 — 当前状态

- **状态**：BLOCKED（transformers 双向不兼容：4.57 图像OK音频空、5.26 音频OK图像坏）
- **V0 已跑通六臂**（20 题 ER）：V=25% / T=30% / V+T=25%（视觉文本臂，接近随机25%）；**A=0% / V+A=0% / V+A+T=0%（音频臂空预测，音频输入坏）**。
- **根因链**：
  1. 模型 config 写 `transformers_version: 4.57.0.dev0`（dev 版本）。
  2. transformers 5.26：音频输入 OK（smoke canary "Cough"），但图像输入报 `talker_config 缺 audio_config`。
  3. transformers 4.57（release）：图像 OK（V 臂出分），但音频输入产生空输出（A 臂 0%）。
  → **双向不兼容**，需精确匹配 4.57.0.dev0 或找到兼容的 dev/commit，或用其它音频加载方式。
- **下一步（留给新会话）**：
  1. 装 `transformers==4.57.0.dev0`（从 GitHub commit）或查 Qwen3-Omni 模型卡的确切 transformers 要求；
  2. 或分离：图像用 4.57、音频用 5.26（两个 conda 环境分别跑 V/A 臂）；
  3. 或换音频表示（clap-htsat-fused 音频事件特征 → 文本，降级 claim）。
- **关键文件**：`scripts/h009_v0.py`（六臂已写好）、`ideas/H009/ORIGINAL_IDEA_ANALYSIS.md`（设计+止损）。
