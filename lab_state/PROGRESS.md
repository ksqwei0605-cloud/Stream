# 实验室进度（用户可随时查看）

_最后更新：2026-12-08 00:xx（每 30 分钟进度汇报自动更新）_

## 一句话状态

实验室引导完成、框架跑通；H001 帧级实验出**完整负结果**（变化/语义/覆盖都不赢均匀采样），确认杠杆在 patch 级，已确认视觉塔可访问，准备做 patch 级诊断。

## 当前在做什么

- **H001 V2**：patch 级 token 选择（已确认视觉塔 `model.model.visual` 可提取 patch 特征；下一步 V2a 信号诊断 → V2b 自定义 forward re-injection）。
- 模型下载：35B-A3B 已下完；Qwen3-VL-32B 下载中（~60/67G）。

## 最新实验结果

- V0 smoke：2/2 通过。
- **帧级负结果（完整）**：uniform ≈ diff ≈ semantic ≈ random（80-82.5%）> recent（77.5%）。
  - 三个 query-independent 信号（变化/语义/覆盖）在帧级都不赢 uniform。
  - 结论：帧级粒度无信号；真正的「预算给谁」在 patch/token 级。

## 需要你处理的问题

- **暂无**。

## 下一步

1. H001 V2a：patch 级信号诊断（提取 patch 特征，检验变化/语义/覆盖三信号是否 informative）。
2. 若信息量够 → V2b 自定义 forward 做 top-G patch 选择。
3. 并行：细化 I10（最近目击核验）/ I05（粗到细门控）规格。
