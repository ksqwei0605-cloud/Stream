# H001 — 当前状态

- **状态**：IMPLEMENTING（V0 pipeline 已验证，smoke 通过）
- **版本**：V0
- **最新进展**（2026-12-07）：
  - 公共框架 `core/`（数据加载器 / VLM runner / MCQ 评估）已建并在服务器跑通。
  - 首个 smoke：Qwen3-VL-4B，8 帧，1 视频 2 题，2/2 正确（pipeline 全链路 OK）。
  - 修复：transformers 5.26 的 hub-kernels 特性导致模型加载失败 → `USE_HUB_KERNELS=NO` + `use_kernels=False`。
- **下一个动作**：扩到 20 视频 smoke，实现 diff/semantic/dominance 单信号帧级臂。
- **阻碍**：patch 级 token 选择需先验证视觉塔 hook 可行性（V2）。
