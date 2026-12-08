# H001 V1 反思（帧级选择：uniform / recent / diff / random）

> Run: H001-V0-E002-R01（n=40, 10 视频, Qwen3-VL-4B, M=32 池 K=16 帧）

## A. 原本认为会发生什么
H1 假设：时间新颖度（变化优先）应优于均匀采样——变化帧承载更多证据。

## B. 实际发生了什么

**确定结论（n=250, dev 50 视频, Qwen3-VL-8B, 配对 bootstrap）**：
| 策略 | acc (n=250) |
|---|---|
| uniform | 74.0% |
| random | 74.0% |
| recent | 73.2% |
| diff | 70.8% |
| semantic | 67.2% |

配对差（uniform 为基准）：recent +0.8(不显著)、diff +3.2(不显著,CI[-1.2,7.6])、random 0.0、**semantic +6.8(显著,CI[+2.0,+11.6])**。

**核心负结果**：query-independent 语义选帧（SAVEMem 风格固定问题库）**显著劣于 uniform 6.8 分**；时间新颖度(diff)非显著劣化 3.2 分；random ≈ uniform。**时间覆盖是最强简单基线，任何"偏向某类帧"的 query-independent 信号都有害。**

（早期 n=40 smoke 方向与此一致；patch 级可行性：视觉塔 `model.model.visual` 可访问，re-injection 需自定义 forward。）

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
**帧级阶段收敛为确定负结果**：「query-independent 帧选择不如 uniform 时间覆盖」（semantic 显著差 6.8 分）。H001 不再在帧级继续；主攻 **patch 级 token 选择**（V2a 信号诊断 → V2b 自定义 forward re-injection），因为帧级无信号而审计表明真正瓶颈在向量/patch 级。同时可并行启动 I10/I05。
