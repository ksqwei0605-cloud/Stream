# H001 — 当前状态

- **状态**：RUNNING（V1 帧级四策略对比已跑通，正在扩量）
- **版本**：V1（帧级退化：uniform/recent/diff/random）
- **最新进展**（2026-12-07）：
  - 公共框架 `core/` 已建并在服务器跑通（V0 smoke 2/2）。
  - V1 四策略对比 smoke 通过（n=12）：uniform 91.7% > recent 83.3% = diff 83.3% > random 75.0%。
  - 已启动 40 题/10 视频的扩量探索运行（后台）。
- **下一个动作**：收集扩量结果 → 判定 diff 是否优于 uniform（当前信号不支持）→ 决定 V2 方向（patch 级 token 选择 or 语义/主导信号）。
- **阻碍**：patch 级 token 选择需先验证 Qwen3-VL 视觉塔 hook 可行性；semantic 臂需 Qwen3-VL-Embedding-2B 接入。
