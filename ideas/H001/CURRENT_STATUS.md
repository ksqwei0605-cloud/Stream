# H001 — 当前状态

- **状态**：REFLECTING（帧级阶段收敛为确定负结果，转 patch 级）
- **版本**：V1（帧级）已收敛 → V2（patch 级 token 选择）
- **确定结论**（n=250, 8B, 配对 bootstrap）：
  - uniform 74.0% ≈ random 74.0% > recent 73.2% > diff 70.8% > **semantic 67.2%**。
  - **query-independent 语义选帧显著劣于 uniform 6.8 分（CI[+2.0,+11.6]）**；diff 非显著劣化 3.2 分。
  - 结论：时间覆盖是最强简单基线，任何"偏向某类帧"的 query-independent 信号有害。
- **下一个动作**：V2a patch 级信号诊断（提取 `model.model.visual` 的 patch 特征，检验三信号在 patch 级是否 informative）；并行启动 I10/I05。
- **阻碍**：V2b re-injection 需自定义 forward（选中 patch 经 projector 送回 LLM）。
