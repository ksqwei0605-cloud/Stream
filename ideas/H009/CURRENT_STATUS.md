# H009 — 当前状态

- **状态**：BLOCKED（环境：torch 2.15 导致 Qwen3-Omni 配置异常）
- **Gate-0 已通过**（torch 2.8 时期）：音频确实进入 Omni（mel 频谱 1×128×800），canary 回答 "Cough"。
- **当前阻塞**：为装 torchaudio 误把 torch 从 2.8→2.15（见 DECISION_LOG D010），导致：
  1. torchvision 不匹配（已修：升到 0.29.2 匹配 2.15）；
  2. 但 Qwen3-Omni 在 torch 2.15 下报 `'Qwen3OmniMoeTalkerConfig' object has no attribute 'audio_config'`（talker 子模块配置解析异常，torch 2.8 时无此问题）。
- **修复方向**：**正确降级 torch 回 2.8.0+cu128**（之前的 `pip install --no-deps torch==2.8.0+cu128 --index-url cu128` 未生效，torch 仍 2.15；需确认 cu128 索引是否有 2.8.0 wheel，或从官方源指定精确 wheel URL 下载）。
- **下一步**：降 torch 回 2.8.0 → 重跑六臂阶梯（V/A/T/V+A/V+T/V+A+T）→ 看 H0（ER/SD 音频独有、SCU 视觉独有）。

## 关键文件
- 脚本 `scripts/h009_v0.py`（六臂已写好，ASR 用 soundfile，有 fallback）
- 创新科学家分析 `ideas/H009/ORIGINAL_IDEA_ANALYSIS.md`（完整 V0 设计 + 止损判据）
