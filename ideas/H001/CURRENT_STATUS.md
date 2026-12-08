# H001 — 当前状态

- **状态**：REFLECTING（V1 帧级负结果完整，V2a patch 级诊断完成，待定 V2b）
- **版本**：V1（帧级，已收敛）→ V2a（patch 诊断，已完成）→ V2b（re-injection，待评估）

## V1 确定结论（n=250, 8B）
- uniform 74.0% ≈ random 74.0% > recent 73.2% > diff 70.8% > **semantic 67.2%**。
- query-independent 语义选帧**显著劣于 uniform 6.8 分**（配对 bootstrap CI[+2.0,+11.6]）。
- 结论：帧级时间覆盖是最强基线；"偏向某类帧"的 query-independent 信号有害。

## V2a patch 级诊断（2026-12-08）
- patch 特征可提取：`model.model.visual` → last_hidden_state，每帧 **8160 patch × 1024 维**。
- 主导度(norm)：CV 0.73（高方差，informative）。
- 新颖度(相邻帧余弦距离)：均值 0.07、std 0.11、max 1.24（少数 patch 剧烈变化）。
- **novelty 与 dominance 相关系数 −0.27**（负相关，非冗余）→ 支持 I01「组合信号」假设。

## 下一个动作与阻碍
- V2b（patch 选择 + re-injection）是**复杂模型手术**：8160 patch → 选 top-G → 经 merger/projector 送 LLM，需自定义 forward。
- 决策待定：投入 V2b（工程量大、收益不确定）vs 转向量侧压缩（审计「记忆 99% 是向量」）vs 启动 I10/I05。
