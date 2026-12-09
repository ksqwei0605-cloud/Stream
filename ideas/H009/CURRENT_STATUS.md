# H009 — 当前状态

- **状态**：BLOCKED（根因已定位：transformers 版本冲突，非 torch）
- **Gate-0 已通过**：音频确实进入 Omni（mel 频谱 1×128×800），canary 回答 "Cough"。
- **根因（2026-12-09 最终定位）**：
  - Qwen3-Omni-30B-A3B 的 config.json 写 `transformers_version: 4.57.0.dev0`，而服务器装的是 **transformers 5.26.0**。
  - transformers 5.x 改了 Qwen3-Omni 的 config 结构：期望 `talker_config` 里有 `audio_config`，但模型 config（为 4.57 保存）没有 → `Qwen3OmniMoeTalkerConfig has no attribute audio_config`。
  - **不是 torch 问题**（之前误判，已把 torch 降回 2.8.0+cu128 恢复原状，但 audio_config 依旧）。
- **修复方向（非平凡，需谨慎）**：
  1. 降 transformers 到 4.57.x（或模型卡要求的版本）——但需确认 Qwen3-VL-4B/8B 系列（H001/H005 等用过）在 4.57 下也能跑，否则用**独立 conda 环境**装 4.57 专门跑 Omni。
  2. 或从 HF 重新下载与 transformers 5.26 兼容的 Qwen3-Omni 权重（若存在新版 config）。
- **下一步**：解决 transformers 版本后重跑六臂阶梯，看 H0（ER/SD 音频独有、SCU 视觉独有）。

## 关键文件
- `scripts/h009_v0.py`（六臂已写好，ASR 用 soundfile + fallback）
- `ideas/H009/ORIGINAL_IDEA_ANALYSIS.md`（完整 V0 设计 + 止损判据）
