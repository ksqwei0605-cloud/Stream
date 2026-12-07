# H001 V1 反思（帧级选择：uniform / recent / diff / random）

> Run: H001-V0-E002-R01（n=40, 10 视频, Qwen3-VL-4B, M=32 池 K=16 帧）

## A. 原本认为会发生什么
H1 假设：时间新颖度（变化优先）应优于均匀采样——变化帧承载更多证据。

## B. 实际发生了什么
| 策略 | acc (n=40) |
|---|---|
| uniform | 82.5% |
| diff | 80.0% |
| random | 80.0% |
| recent | 77.5% |

diff ≈ random，uniform 名义最高但差异在噪声内（±2 题，无统计显著）；唯一较稳的信号是 **recent 最差**。

**补充（semantic 臂，n=16, dev 划分）**：semantic 81.25% ≈ uniform 81.25%。三个 query-independent 信号（变化/语义/覆盖）在帧级**均不赢** uniform，帧级负结果完整。

**patch 级可行性（2026-12-08）**：视觉塔可访问 `model.model.visual`（patch_embed/blocks），可提取 patch 特征算三信号；re-injection 需自定义 forward。

## C. 为什么
- StreamingBench 是「伪流式」：查询点是离散的，前缀内均匀覆盖已足够；帧级「变化」不带来额外证据。
- recent 最差 → 前缀**早期帧（场景建立/上下文）不可丢**，recency 偏置有害。
- 帧级粒度过粗，信号（novelty/semantic）在 token/patch 级才有区分度。

## D. 哪些旧假设可能错误
「帧级变化优先能提升 QA」——不成立（H1 在帧级被否证）。

## E. 哪些失败值得深挖
- recent 最差：早期帧信息的重要性（可作为独立消融）。
- 帧级无信号 → 与审计发现「记忆 99.3% 是向量」一致：真正的压缩杠杆在 **patch/token 级**，不在帧级。

## F. 更本质的解决方案
patch 级 top-G token 选择（原 I01 意图），或向量侧压缩（降维/量化，呼应审计）。

## G. 下一轮最值得验证的假设
H2（语义分对具体属性/动作/读字题有帮助）在**帧级**是否成立：用 Qwen3-VL-Embedding-2B + 固定通用问题库做 query-independent 语义选帧，若也 ≈ uniform，则帧级阶段可收敛为「uniform 已够」。

## H. 下一轮实验设计
- 加 semantic 臂（固定通用问题库 embedding 选帧），同 K=16，同 reader。
- 同时验证 Qwen3-VL 视觉塔可否独立前向拿到 patch 特征（为 V2 patch 级做准备）。

## I. 衍生 Idea
暂无。

## J. Chief Scientist 决策
**继续**：实现 semantic 帧级臂验证 H2；并行评估 patch 级 token 选择可行性。若帧级 semantic 也 ≈ uniform，H001 帧级阶段收敛为负结果「帧级 uniform 已够」，主攻 patch 级/向量侧。
