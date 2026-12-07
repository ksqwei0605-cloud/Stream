# H001 — 四信号视觉 Token 压缩（原始 Idea）

> 源文件：`D:\ObsidianNote\Note\10_Projects\M3Agent\2.参考文献\research\14_benchmark_idea_pool\I01_token_compression.md`（完整规格见源文件）。
> 来源：A1（12 目录）+ P014 TimeChat-Online（差分冗余）+ P006 SAVEMem（伪问题语义分）+ P041 VisionZip / P038 ToMe（主导 token / 合并）。

## 一句话

把「相邻帧差分」「通用问题语义分」「主导 token / 空间覆盖」缝合成一个**查询无关**的 token 压缩器，在同 token 预算下比较单信号、随机、均匀采样。

## 研究问题

在流式视频 VLM 中，固定每帧 token 预算 `G` 时，如何组合「时间冗余」「语义重要性」「空间覆盖」三种查询无关信号，才能在同预算下最大化 QA？

## 原始假设（全部未实测）

- H1：组合信号在同 `G` 下优于任一单信号，预期 +3~8 分。
- H2：语义分对「具体属性/动作/读字」题贡献最大；差分分对「重复场景」贡献最大；合并对极低 `G`(≤32) 贡献最大。
- H3：`G` 越低，组合相对单信号增益越大。
- H4（与 I02 接口）：加「静态锚点」项提升计数/存在/回看题而总体不掉分。

## 三套数据

- StreamingBench Real-Time Visual 10 项（流式主表）
- OVO-Bench Real-Time 6 项 + Backward 3 项（流式补充）
- Video-MME 中/长（离线泛化，不证明流式）

## 四个信号（§3.2）

1. 时间新颖度 `nov_{t,j} = 1 - max_k cos(x_{t,j}, x_{t-1,k})`
2. 语义重要度 `sem_{t,j} = max_i cos(x_{t,j}, e(q_i))`（固定通用问题库）
3. 空间主导度 `dom_{t,j} = ||x_{t,j}||` 或注意力/空间 farthest-point 覆盖
4. 静态锚点（可选，与 I02 共用）`stat_{t,j} = (1-时间方差)×语义中心性`

## 实验臂（全部同 G）

uniform / diff-only / semantic-only / VisionZip(dominance) / random / **ours(nov+sem+dom)** / **ours+anchor** / full(上界小样本)

## 止损条件

若 `G=64` 上组合与最强单信号差 <1 分且 `G=32` 也无优势 → 交「单信号已够」负结果。
