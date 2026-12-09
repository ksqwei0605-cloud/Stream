# H008 (I08 目标局部裁剪) V0 独立审查报告

> ⚠️ 来源声明：本报告由**独立 Reviewer 子 Agent**（Agent Tool subagent，调用 id a62e07e2d29ff92fe）实际产出并落盘；该子 Agent 在最后向主控回传摘要时因 API 402 失败，但审查报告本体已完整写入本文件。主控仅读取本文件获取结论，未代写。
> 审查角色：Scientific Reviewer（独立科研红队）｜审查对象：`scripts/h008_v0.py` + `ideas/H008/ORIGINAL_IDEA_ANALYSIS.md` + `lab_state/RUN_REGISTRY.json`（H008-V0-E001-R01）
> 结果口径：full 66.0 / crop 70.0 / random 72.0（n=100，Video-MME Spatial/Object/Attribute/OCR）
> 日期：2026-12-09

---

## 0. 总判定

**REVISION_REQUIRED**

三臂（full / crop / random）的**实现基本正确**，负控制（random）确实是「同面积随机位置」；raw 观察「random ≥ crop ≥ full」是真实的、可保留的负结果。但作者的两条初步结论——「双面板放大有收益(+4~6)」和「目标定位无信号」——**均未达可发表/可决策标准**：无配对 bootstrap、n=100 下差异全部不显著、检测质量（recall/IoU）从未测量、小目标分层未按设计执行、抽样未按视频聚类。**本 V0 目前不能作为有效结论；需按 §5 修订/补跑后才可判定机制是否否证。**

---

## 1. Gate 2 — 实现审查（逐函数）

### 1.1 `Detector.detect` — REVISION_REQUIRED

- **用整句题干做 grounding 提示**（`main` 里 `det.detect(mid, q)` 直接传 `q`），而设计 §3.1 明确要求「从题干抽中性目标短语（不含数字/颜色）」。整句题干含答案信息与多名词，GroundingDINO 会接地到哪个名词不可控。→ **偏离设计**。
- **只在中间一帧检测**（`mid = frames[len(frames)//2]`），设计 §3.1 要求「对 8 帧都跑检测、取置信度最高的一帧的框」。目标不在中间帧时，8 帧全部用错框。→ **偏离设计**。
- `threshold=0.25 / text_threshold=0.2` 极宽松，`post_process` 几乎必返回框；`argmax` 无条件取最高分框，**置信度从未用于任何后续判断**（`score` 被记录但 summary 未用）。→ H4（高置信子集收益更强）**未测**。

### 1.2 `build_half_local` — PASS_WITH_LIMITATIONS

- 正确：左半 `frame→(256,512)`，右半 `box 区域→(256,512)`，画布 512×512；总像素 262144 = full 臂的 512×512，**名义同像素预算成立**。
- 边界裁剪正确（`x2/y2 ≥ x1+1`），**无空框 bug**。
- **局限**：两半均被强拉成 256×512，宽高比被破坏（左半横向严重挤压、右半按框自身宽高比任意拉伸）。「目标区域获得 ~2× 线性分辨率」的物理解释因此**不干净**——收益只有在检测框「较小」时才真正体现为放大，框大时 crop ≈ 全图重排。
- **未报告实际 pixel/token**（设计 §3.2 要求 budget.json）。

### 1.3 `build_half_random` — PASS

- **正确实现「同面积、随机位置」负控制**：`bw/bh` 直接取检测框的宽高（与 crop 同面积），`x1/y1` 在帧内随机；再复用 `build_half_local` 走**完全相同的双面板布局**。→ 排除了「布局/注意力引导」混淆，这一点的公平性是到位的。
- `seed=idx` 使随机位置跨 8 帧固定，与 crop 的「固定框」口径一致，无泄漏。→ 无 bug。
- 唯一边界：检测框≈整帧时 `randint(0,0)=0`，random 退化为≈全图，但这与 crop 同病，属设计内。

**实现小结**：负控制与主臂的**相对公平性正确**；问题集中在「检测定位的质量与来源」和「分辨率解释」，而非裁剪代码本身。

---

## 2. Gate 3 — 协议/设计执行核对

| 设计要求（ORIGINAL_IDEA_ANALYSIS） | 代码实际 | 判定 |
|---|---|---|
| §3.1 题干抽中性短语 | 传整句题干 | REVISION_REQUIRED |
| §3.1 对 8 帧检测取最高置信框 | 仅中间帧 | REVISION_REQUIRED |
| §3.1 低置信 fallback + 计 fallback rate | 有 fallback 分支，但 `detected_rate=1.0` 说明从未触发 | REVISION_REQUIRED |
| §3.4 按视频聚类抽样（同视频多题不独立） | 顺序取前 N 个匹配 task_type 的行（无聚类，同视频多题大概率相邻） | REVISION_REQUIRED |
| §3.4 OCR 作为「可选、不算主表」 | OCR 混入主子集，未单列 | PASS_WITH_LIMITATIONS |
| §3.5 主指标 = crop−full 配对差 + 95% bootstrap CI | **只存了三个总分**，无配对差、无 CI | REVISION_REQUIRED |
| §3.5 检测召回/fallback/短语抽取正确率单列 | 只报 `detected_rate`（无意义），无 recall/IoU | REVISION_REQUIRED |
| §3.3 三臂（A/B/N） | 正确落地 | PASS |

---

## 3. Gate 4 — 结果真实性与统计

### 3.1 原始结果未落盘可复核 — REVISION_REQUIRED

`RUN_REGISTRY.json` 只有 `{"full":0.66,"crop":0.70,"random":0.72}` 三个聚合数；**无 `predictions.jsonl` / `per_sample_results.jsonl`**（`--out` 默认 None，全盘检索无输出 JSON）。→ 违反 LAB_CHARTER §12，配对 bootstrap 无法复算，逐样本对错无法核查。

### 3.2 n=100 的 +4/+6/+2 全部不显著 — REVISION_REQUIRED

配对差 95% CI 的宽度由「不一致对」数量决定。对 n=100 给出**最有利于作者的乐观上界**（不一致对数量取最小可能值，且假设零反向翻转）：

- `random − crop = +2`：最少不一致对=2，SE=√2/100≈0.0141，95% CI≈[−0.008, +0.048]，**必然含 0**。→ 无论相关性如何都不显著。
- `crop − full = +4`：最乐观（仅 4 个不一致对且全为 crop 赢）CI≈[+0.001, +0.079]，勉强排 0；但现实中 100 题里不一致对通常在 15–30，SE≈√20/100≈0.045，CI≈[−0.05, +0.13]，**含 0**。→ 不显著。
- `random − full = +6`：同理，仅在「仅 6 对且零反翻」的假想下才排 0；现实情况含 0。

**结论：作者「双面板放大有收益(+4~6)」是过度声称——在 n=100 下这些差异处于噪声带内，未做配对检验就直接当收益。**（McNemar 在 +2 的量级下即使最小不一致对也 p≈0.5。）

### 3.3 `detected_rate=1.0` 的真相 — REVISION_REQUIRED

`detected_rate = n_detected / len(full)`，`n_detected` 仅在 `box is not None`（即检测器返回≥1框）时自增。**=1.0 的含义是「检测器从未返回空」，即 fallback 从未触发**——不是「检测对了」。阈值 0.25/0.2 下 GroundingDINO 几乎必然吐一个框。**没有人工框子集的 recall/IoU，「检测质量」完全未知**。因此「random ≥ crop → 定位无信号」**被检测质量混淆**：若定位基本是噪声，crop 与 random 本就应无差别——观测到的「无信号」完全可能等于「定位很烂」，而非「定位无用」。这是当前结果最危险的误读。

### 3.4 小目标分层未按设计执行 — REVISION_REQUIRED

- `box_ratio` 是**检测框面积/帧面积**，不是**真实目标尺寸**（无真值框）。检测框错时，一个「大框」可能被记为「大目标」，一个「错目标的小框」被记为「小目标」。H1（收益随真实目标变小单调递增）**被偷换为「检测框大小的分层」**。
- 代码只报每臂 small/large 的**各自准确率**，**未算 small/large 层内的 crop−full 配对差**，而 H1 的判据正是「分层配对差单调」。

---

## 4. Gate 5 — 结论分拣

### 可靠结论（可保留）

1. **负控制实现成立**：random 确为「同面积随机位置」双面板，与 crop 布局完全同构。因此「在本检测器 + 宽松阈值 + 中间帧 grounding 配置下，目标框裁剪未超过同面积随机裁剪（72 vs 70）」是**真实、可保留的观察**。
2. **「目标定位没有带来超过『任意同面积放大』的可测增益」这一窄结论，在本配置下成立**——但须明确挂上「检测质量未验证」的前提，不能泛化为「定位无用」。

### 过度声称（必须撤回/降级）

1. **「双面板放大有收益(+4~6)」**：n=100 无配对检验，+4/+6 不显著。应改为「有 +4~6 的方向性迹象，统计不显著，需扩量/补 CI」。
2. **「目标定位无信号」**：混淆了「定位无价值」与「本检测器定位质量未知」。更简单且更可能的解释是：(a) 检测框来自整句题干 + 仅中间帧 → 定位≈噪声，crop≈random 是必然结果；(b) 双面板本身（全景 256 宽 + 局部 256 宽，同一场景两档分辨率）带来的「分辨率多样性/内容重复」是唯一起作用因素，**与框指向哪里无关**。

### 更简单的竞争解释（作者未排除）

双面板放大收益若存在，最可能是「**双分辨率/内容重复**」而非「目标定位」。需要一个额外对照才能区分：同面积但**固定中心裁剪**（非随机、非目标），或「全景两档分辨率（256+512 全图）」臂——若中心裁 ≈ random ≈ crop，则机制是布局/分辨率多样性，I08 的「目标定位」claim 在该预算下**整体否证**。

---

## 5. V1 该做什么（按优先级）

1. **落盘逐样本结果**（predictions.jsonl + per_sample），补 **配对 bootstrap 95% CI + McNemar**，这是任何结论的前提。
2. **测量真实检测质量**：20 例人工框子集 → recall/IoU；高置信子集分析（H4）判「检测好时 crop 是否涨」。
3. **先回答「框对了值不值」**（设计 Level 1 oracle 降级）：用人工/oracle 框跑 crop vs random vs full，**若 oracle 框都不涨 → 机制否证、止损**；若 oracle 涨而自动框不涨 → 问题在检测器。
4. **修正定位管线**：中性目标短语抽取 + 对 8 帧检测取最高置信框（或 SAM2 显著性代理）。
5. **小目标分层改用真值框尺寸**，报**分层内配对差**（不是每臂各自 acc）。
6. **按视频聚类抽样/聚类 bootstrap**（同视频多题不独立，现顺序取前 N 行可能只有少数几个视频）。
7. **加「中心裁剪」对照**以区分「分辨率多样性」vs「目标定位」。

---

## 6. 逐项状态汇总

| 项 | 判定 |
|---|---|
| build_half_random（同面积随机位置） | PASS |
| build_half_local（用检测框、无空框、同像素） | PASS_WITH_LIMITATIONS（宽高比破坏、token 未报） |
| Detector.detect（整句题干/仅中间帧/无置信过滤） | REVISION_REQUIRED |
| 三臂对照结构 | PASS |
| 视频聚类抽样 | REVISION_REQUIRED |
| 逐样本落盘 + 配对 bootstrap | REVISION_REQUIRED |
| detected_rate/recall/IoU 报告 | REVISION_REQUIRED |
| 小目标分层（真值尺寸 + 分层配对差） | REVISION_REQUIRED |
| 「双面板放大 +4~6」结论 | REVISION_REQUIRED（不显著，过度声称） |
| 「目标定位无信号」结论 | REVISION_REQUIRED（被检测质量混淆，需 oracle 定界） |

**最终状态：REVISION_REQUIRED**（非 INVALID——三臂实现与负控制公平性成立，raw 观察真实可保留；但所有定量结论与机制归因当前不成立，须按 §5 补跑后重审。）
