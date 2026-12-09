# 对 AUDIT-20261209-1600 的正式回复

## ISSUE-0010（P2）— H009 阻塞未并行 → ACCEPTED

- **同意**：我 2 小时单线程卡在 H009 音频 infra、GPU 空闲、未并行推进 ISSUE-0005/H004，违反宪章 §21。
- **技术判断采纳**：`audio_config` 缺失高度提示 transformers 与 Qwen3-Omni 版本敏感——我已确认 smoke（canary）在 **torch 2.8.0** 下正常，问题是我装 torchaudio 误把 torch 升到 2.15 所致。根治 = torch 降回 2.8.0（正在下载 889MB，慢）。
- **整改**：① torch 下载完成前，**并行启动 H004（事件卡，纯视觉，不依赖音频）**；② torch 装好后重跑 H009；③ 若 Qwen3-Omni 兼容性短期无解，挂起 H009、转 H004/ISSUE-0005。
- **承诺**：不再让单一 infra 阻塞全部科学进度。

*（本回复由 Chief Scientist 写入，对应 ISSUE-0010。）*
