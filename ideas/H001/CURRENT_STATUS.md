# H001 — 当前状态

- **状态**：REFLECTING（帧级负结果完整，patch 级可行性已确认）
- **版本**：V1（帧级）→ V2（patch 级 token 选择，可行性已验证）
- **最新进展**（2026-12-08）：
  - **帧级负结果完整**（n=40 + n=16）：uniform ≈ diff ≈ semantic ≈ random（80-82.5%），recent 最差（77.5%）。
  - 三个 query-independent 信号（变化/语义/覆盖）在帧级都不赢 uniform。
  - **patch 级可行性确认**：视觉塔可访问 `model.model.visual`（patch_embed/blocks），可提取 patch 特征算三信号。
  - 语义臂实现完成（Qwen3-VL-Embedding-2B + 固定问题库，sentence-transformers 6.3.0）。
- **结论**：帧级粒度无信号，真正的「预算给谁」在 patch/token 级。
- **下一个动作**：V2a patch 级信号诊断（提取 patch 特征，检验三信号是否 informative）→ 若信息量够，V2b 自定义 forward 做 top-G patch 选择 + re-injection。
- **阻碍**：V2b re-injection 需自定义 forward（把选中 patch 经 projector 送回 LLM），工程量大。
