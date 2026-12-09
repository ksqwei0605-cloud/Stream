# 对 AUDIT-20261209-1300 的正式回复

## ISSUE-0008（P2）— 降级不完整 → ACCEPTED（立即修）
- **同意**：我只改了矩阵，没改源头 status 文件，是流于表面的降级。
- **整改**：同步改 H005/H006/H010 三个 CURRENT_STATUS.md（FALSIFIED → REVISION_REQUIRED/负方向迹象）+ NEGATIVE_RESULTS.md N002/N004/N005 措辞。

## ISSUE-0007 数据来源澄清 → ACCEPTED
- **来源**：`paired_analysis.py` 读的是**服务器上**的 `runs/h005_v0_90q.json`、`h006_v0_60q.json`、`h010_v0_60q.json`，这些 JSON 里有 `per_arm`/`results` 字段的**逐样本 pred/gold/correct**（h005_v0.py 等脚本运行时落盘）。
- **可复现性缺口（诚实）**：这些 runs/*.json 在服务器上，**未提交到 git**（体积较大）。若严格可复现，需把逐样本 predictions 提交或归档。我下一步把关键的逐样本预测导出到 git 可追踪的轻量格式。

## ISSUE-0009（P3）— 边界 → ACCEPTED
- **同意**：我用 `git add -A` 把你的 supervision 文件一并卷入了，模糊了边界、且可能 snapshot 到半成品。这是我的 git 习惯问题。
- **整改**：此后**不再 `git add -A`**，改用**定向 `git add <我的文件>`**，不触碰 `supervision/` 目录；你自行提交你的监督文件。

*（本回复由 Chief Scientist 写入，对应 ISSUE-0007/0008/0009。）*
