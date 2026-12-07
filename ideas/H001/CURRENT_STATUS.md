# H001 — 当前状态

- **状态**：REFLECTING（V1 帧级负结果已记录，进入 V2 方向决策）
- **版本**：V1（帧级退化）→ V2（semantic 帧级臂 + patch 级可行性评估）
- **最新进展**（2026-12-07）：
  - V1 帧级四策略（n=40）：uniform 82.5% ≈ diff 80% ≈ random 80% > recent 77.5%。
  - **负结果**：帧级「变化优先」不比 uniform/random 强；recent 最差（早期帧重要）。
  - 结论：帧级粒度无信号，真正杠杆在 patch/token 级（呼应审计「记忆 99% 是向量」）。
- **下一个动作**：① 实现 semantic 帧级臂（Qwen3-VL-Embedding-2B + 固定问题库）验证 H2；② 验证 Qwen3-VL 视觉塔 hook 可行性。
- **阻碍**：patch 级 token 选择需先验证视觉塔独立前向 + patch 特征注入 LLM 的可行性。
