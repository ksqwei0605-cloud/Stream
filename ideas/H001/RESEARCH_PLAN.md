# H001 — 研究计划（V0–V5 迭代路线）

## 总策略

先跑通 Stage 0 smoke + uniform 基线，再逐步加入四信号压缩臂，逐轮反思改进（每轮 ≥1 个实质机制改动）。

## V0 — 原始实现与验证

- 目标：端到端 pipeline 走通 + uniform 基线出数。
- 实现：StreamingBench 数据加载器 + Qwen3-VL reader + MCQ 评估 + uniform 帧采样。
- **状态：smoke 通过（2/2，Qwen3-VL-4B，8 帧，1 视频）**。
- 下一步：扩到 20 视频 smoke，实现 diff/semantic/dominance 单信号臂。

## V1 — 帧级四信号（退化版）

- 关键科学问题：固定帧预算下，预算该给「变化/语义/覆盖」哪个？
- 帧级实现：`diff`（相邻帧残差大）、`semantic`（与通用问题相关）、`dominance`（帧内 token norm 和）。
- 注意：这是 I01 §3.4 的「帧级退化」路径；若后续能 hook 视觉塔做 patch 级，再升级 claim。

## V2 — patch 级 token 选择（若可行）

- 目标：hook Qwen3-VL 视觉塔拿 patch 特征，做真正的 per-frame top-G token 选择。
- 需先验证 Qwen3-VL 视觉塔可独立前向 + patch 特征可注入 LLM。

## V3 — 组合权重与自适应

- α/β/γ 扫描 + 按题型/场景自适应权重。

## V4 — 合并(ToMe)与 OCR 保护

- token 合并 on/off；OCR 区域保护；G∈{32,64,128} 预算扫描。

## V5 — 静态锚点接口与跨 Idea 融合

- 接入 H002 静态锚点；评估「组合+锚点」在计数/存在/回看题的增益。

## 每轮实验规格

按 `runs/` 下 Run ID 记录；同 reader、同预算、同前缀、配对统计、dev/test 隔离（见 LAB_CHARTER §11-13）。
