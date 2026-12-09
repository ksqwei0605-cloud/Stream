# H005 / H006 / H010 — V0 独立审查报告（帧选择/覆盖维度，合并一份）

> 来源声明：本报告由 **Scientific Reviewer（独立科研红队）** 独立产出，审查代码 + 结果登记 + 结论文件，未采用开发者自述结论。
> 覆盖范围：本文件合并覆盖三个「帧选择/覆盖」维度的旧 V0 实验——**H005（I05，V0/V1/V2 三条）**、**H006（I06，V0 一条）**、**H010（I10，V0 一条）**。三者此前均无独立审查（`lab_state/IDEA_ITERATION_MATRIX.json` 中 `review_status` 均为 `REVIEW_PENDING`/`BLOCKED`）。
> 审查对象：
> - `scripts/h005_v0.py` / `h005_v1.py` / `h005_v2.py` + `lab_state/RUN_REGISTRY.json`（H005-V0-E001-R01 / V1-E002-R01 / V2-E003-R01）+ `ideas/H005/{CURRENT_STATUS.md,reflections/*}`
> - `scripts/h006_v0.py` + RUN_REGISTRY（H006-V0-E001-R01）+ `ideas/H006/CURRENT_STATUS.md`
> - `scripts/h010_v0.py` + RUN_REGISTRY（H010-V0-E001-R01）+ `ideas/H010/CURRENT_STATUS.md`
> - 结论被写入的共享知识：`knowledge/NEGATIVE_RESULTS.md`（N002/N003/N004/N005）、`knowledge/CROSS_IDEA_INSIGHTS.md`（CI001）
> 日期：2026-12-09

---

## 0. 总判定

| 实验 | 结论文件当前状态 | 审查判定 |
|---|---|---|
| H005 V0（字幕粗答 vs 帧 vs 两者） | 「字幕不是足够强的粗表示」 | **PASS_WITH_LIMITATIONS** |
| H005 V1（题型门控下钻） | 「题型门控太弱」 | **PASS_WITH_LIMITATIONS** |
| H005 V2（自一致性门控下钻） | 「自一致性门控也失败」 | **PASS_WITH_LIMITATIONS** |
| H005 最终结论「规则门控无法同预算击败固定深度；帧预算本质是『帧不够』而非『分配不当』」 | FALSIFIED | **REVISION_REQUIRED** |
| H006「字幕定位不如均匀（−8.3）」 | FALSIFIED | **REVISION_REQUIRED** |
| H010「端点组合不如均匀（−8.3）」 | FALSIFIED | **REVISION_REQUIRED** |

**一句话**：三个实验的 **raw 观察（原始准确率数字）是真实的、可保留的**，且方向（覆盖 > 简单选择/定位/规则门控）与更强的 H001（n=250）一致；但**没有任何一条结论具备可发表/可决策的统计支撑**：三条全部**无配对 bootstrap CI、无逐样本落盘、n=40/60 欠功效**，且每条结论都用「FALSIFIED/否证/科学假设错误」这类强措辞把「n=60 未显著的方向性差异」升级成了「否证」。其中 H006 还存在**非配对比较**（两臂样本集可能不同）的实现缺陷，H005 的「同预算」从未实测。**均非 INVALID（实现大体正确、raw 观察真实），但所有「否证」级结论必须降级。**

---

## 1. 跨实验共性问题（Gate 4 — 结果真实性）

### 1.1 无逐样本落盘、无法复算配对 CI — 三条共同 REVISION_REQUIRED

- LAB_CHARTER §212 要求每次 run 落盘 `predictions.jsonl` / `per_sample_results.jsonl` / `metrics.json`。三个脚本的 `--out` 均为可选参数，全盘检索（`find` 全仓库）**无任何 H005/H006/H010 的输出 JSON**；`RUN_REGISTRY.json` 只存了聚合准确率。
- 结论文件与反思里出现的 CI（H005 V0 反思称「配对 bootstrap：frame−subtitle +13.3 CI[+2.2,+24.4]、both−frame +5.6 CI[0,+11.1]」）**不是任何脚本算出的**。`core/evaluation/mcq_eval.py:30` 的 `paired_bootstrap()` 是**死代码**——全仓库只有 `scripts/h008_v1.py`（后写的）真正调用了配对 bootstrap；h005/h006/h010 三个脚本只调用 `mcq_eval.summarize()`，从不输出 CI。
- 后果：这些 CI 数字既无法复核、也无原始逐样本对错可查，违反 Gate 4「抽样复算」。**在任何配对检验补做之前，三条实验的所有「显著/否证」表述都不成立。**

### 1.2 n 不足 + 地板效应未处理 — 三条共同

- MCQ 均为 4 选项（`_parse_letter` 只匹配 `[A-D]`），**chance = 25%**。
- H010 三臂 35.0–43.3%（距 chance 仅 10–18 分）、H005 V1 的 fixed4 41.7%、H005 V2 的 fixed4 32.5%，都在接近地板的区域；`knowledge/WHY_UNIFORM_FLOOR_ANALYSIS.md` 已承认「低准确率任务上 selection 差异可能被地板效应吞没」，**但 H005/H006/H010 的 `CURRENT_STATUS.md` 仍写「FALSIFIED」，未把这个地板 caveat 传导回去**。
- 显著性与距 chance 距离中等正相关（r≈0.55，见该文件），而这三条里只有 H005-V0 的 frame−subtitle 是高准确率任务上、且很可能显著（但那是「纯文本 vs 视觉」的平凡差异，见 §2.1）。

---

## 2. H005（I05）逐版本审查

### 2.1 V0（字幕粗答）— PASS_WITH_LIMITATIONS

- **实现**：`subtitle` 臂走 `answer_mcq_text()`（**零图像，纯文本字幕**）；`frame` 臂 16 帧；`both` 臂 16 帧 + 字幕 context。三臂同 reader（4B）、同 prompt、temperature=0，公平性 OK。
- **raw 观察**（n=90）：subtitle 57.8% < frame 71.1% < both 76.7%，数字真实可保留。
- **局限（关键）**：`subtitle` 臂是**纯文本、无任何视觉**，所以「字幕 57.8% < 帧 71.1%」本质是「**无视觉 < 有视觉**」，这个 −13.3 是平凡的、几乎必然的，**不能直接支持「字幕不是足够强的粗表示」**——它混淆了「字幕质量差」与「模态缺失」两个解释。真正有信息量的是 **both−frame = +5.6**（字幕在视觉之上的边际价值），而它恰好是边缘（反思自称 CI[0,+11.1] 刚好不含 0），且该 CI 无代码来源、无法复核。
- **可保留的窄结论**：「纯字幕单独作答远弱于视觉」成立（平凡但真实）；「字幕作为视觉之上的补充边际价值有限（+5.6）」是**方向性迹象，未确立**，需补配对 CI + 更大 n。
- 「字幕不能作独立粗层」作为启发可接受，但须去掉「显著」字样。

### 2.2 V1（题型门控）— PASS_WITH_LIMITATIONS

- **实现**：`fixed4 = frames16[::4][:4]`（16 帧的均匀子集，**嵌套采样，干净**）；`gated` 在 `task ∈ {Counting Problem, OCR Problems}` 时下钻到 16。臂内公平。
- **raw 观察**（n=60）：fixed4 41.7% / fixed16 61.7% / gated 43.3%，下钻率 16.7%。gated ≈ fixed4，真实。
- **局限（关键）**：
  1. **「同预算击败固定深度」从未被实测**。原假设 H1 是「同预算下自适应 ≥ 固定 k」，但实验里 gated 平均只用 ~6 帧，对照是 16 帧的 fixed16——**拿 6 帧方法和 16 帧方法比，然后说 6 帧方法差，这是平凡结论**。缺 `fixed6/fixed8`（同预算）臂，才能检验「门控是否在同预算下优于固定深度」。
  2. `DETAIL_TYPES` 的字符串是否与 parquet 的 `task_type` 精确匹配未验证（Video-MME 标准任务名含 "Counting Problem" 但 OCR 常记作 "OCR" 而非 "OCR Problems"）；下钻率 16.7% 说明至少部分命中，但匹配不全会系统性低估门控能力，需核对。
  3. n=60 无 CI。
- **可保留的窄结论**：「题型（计数/OCR）作为『该下钻』的代理，只覆盖了 16.7% 的样本，不足以选出那 20 分的差距」——真实。但这是「这个门控信号弱」，**不是「门控不可行」**。

### 2.3 V2（自一致性门控）— PASS_WITH_LIMITATIONS

- **实现**：`gated_sc` 用 4 帧 ×3 次采样（temperature=0.7）看答案是否一致，不一致下钻 16 帧；`oracle` 用 gold 判定 4 帧是否答错再下钻。oracle 作为上界合理，无泄漏（oracle 仅诊断用）。
- **raw 观察**（n=40）：fixed4 32.5% / fixed16 60.0% / gated_sc 35.0%（下钻率 10%）/ oracle 65.0%（下钻率 67.5%）。
- **可保留的机制发现**：「4 帧下模型『自信地错』（自一致率高但答案错），故自一致性不是『需要更多视觉』的代理」——这是本轮最有价值的真实发现，**方向可信**。
- **局限（关键）**：
  1. n=40，无 CI。**「oracle 上界仅 65%（比 fixed16 高 5 分）」= 40 题里 26 vs 24 正确，差 2 题，绝不显著**。把它写成「门控上限有限」是过度声称。
  2. V2 的 fixed4/fixed16（32.5%/60.0%）与 V1（41.7%/61.7%）数值对不上——因为 V2 取前 40 题、V1 取前 60 题，**样本集不同**。因此「三轮一致负结果」只是定性说法，**不是干净复现**（前 40 题恰好更难）。
- **结论**：机制发现可保留；「oracle 上限有限」必须撤回或改为「方向性迹象，n=40 未显著」。

### 2.4 H005 最终结论 — REVISION_REQUIRED

`CURRENT_STATUS.md` 与 `NEGATIVE_RESULTS.md N002` 的最终结论「**规则门控无法同预算击败固定深度；帧预算的本质是『帧不够』而非『分配不当』**」是**过度声称**：

1. **「同预算」从未实测**（§2.2-1）——最接近的公平对照（gated vs 同帧数 fixed-N）不存在。
2. **「无法击败」**基于两个极弱的规则信号（题型命中率 16.7%、自一致性下钻率 10%）+ oracle 上界 n=40 不显著。**没测「学习/校准的停止策略」**（作者自己在 N002 也承认需训练），却得出「门控不可行」的全称结论。
3. **「帧预算本质是帧不够而非分配不当」**是从单一 4B 模型、单一 Video-MME、2 个规则门控信号外推到普适命题，与 RESEARCH_PROTOCOL_V2 明令禁止的「Uniform 最强」过度泛化同类。
4. **成立且应保留的部分**：4→16 帧带来 +20（V1）/+27.5（V2）分的**大幅稳定提升**是真实的、n=40/60 也足够测出（效应量远大于噪声）。所以「**更多帧显著有用**」成立；「**分配不当无法补救**」不成立、未充分测。

---

## 3. H006（I06）— REVISION_REQUIRED

- **实现**：`locate_segment` 用 3+ 字母单词重叠匹配问题与字幕段，取重叠最多的段中点，在 ±30s（width=60s）窗口内抽 16 帧；对照是全视频均匀 16 帧。
- **关键实现缺陷（非配对比较）**：`subtitle_loc` 只在 `center is not None`（有关键词命中）时 `append`，**命中失败的样本被跳过**；`uniform` 则对所有 60 题都算。`summary` 对两臂**各自**求 acc，因此 headline「uniform 70.0% > subtitle_loc 61.7%」可能是**在两组不同样本集上算的**。`summary["n_located"]` 虽被记录，但**没有写入 RUN_REGISTRY**——所以 61.7% 的分母到底是 60 还是更小，**无法确认**。若 n_located < 60，则 −8.3 被样本构成差异混淆，两臂不可比。
- **概念缺陷（定位 vs 覆盖被混淆）**：subtitle_loc 把 16 帧全塞进 60s 窗口，对照却是全视频 16 帧——**这测的是「窄窗口 vs 全覆盖」的信息量差，不是「定位准不准」**。作者的「收窄时间窗口、丢失上下文」正是这个平凡解释；它等价于 CI001 的「覆盖 > 选择」，几乎不可能反超。真正检验「定位」的公平对照应是：同 16 帧、同 60s 窗口，仅把窗口中心从「关键词命中段」换成「随机段/视频中点」——**该对照缺失**。
- **统计**：n=60 无 CI，−8.3 ≈ 5 题差，McNemar 大概率 p≈0.1–0.2（不显著）。`NEGATIVE_RESULTS.md N004` 已诚实标注「欠功效、方向一致但未显著」，但 `CURRENT_STATUS.md` 仍写「FALSIFIED」+「结论：字幕定位不比均匀覆盖强」。
- **结论**：方向（关键词定位 ≤ 均匀）真实且与 H005-V0（字幕弱）一致，但「字幕定位不如均匀」作为**否证**不成立——非配对 + 欠功效 + 定位与覆盖混淆。需：落盘 n_located、在相同样本集上重算配对差、补「随机段/中点窗口」对照。

---

## 4. H010（I10）— REVISION_REQUIRED

- **实现**：三臂 `recent`（最后 8）、`old_latest`（最早 4 + 最晚 4）、`uniform`（linspace 8）都从同一个 16 帧前缀池 `extract_prefix_frames(..., t_q, 16)` 里选——**前缀因果正确（无未来泄漏）、臂内同池公平**，实现过关。
- **raw 观察**（n=60，仅 CT 计数子集）：uniform 43.3% / recent 36.7% / old_latest 35.0%。
- **统计**：uniform−old_latest = −8.3（≈5 题）、uniform−recent = −6.6（≈4 题），n=60、无 CI。**三臂准确率 35–43%，距 chance（25%）仅 10–18 分，处于地板区**——这正是 `WHY_UNIFORM_FLOOR_ANALYSIS.md` 承认「地板效应吞没 selection 差异」的场景（该文件甚至把 H010 单列为「低准确率却有 −8.3 大效应」的反例，说明它**不足以定论**）。n=60 下 5 题差极可能不显著。
- **范围局限**：只测了 `ct[:60]`（前 60 个 Counting 题），**不是 I10 的核心（MCU/ACU 状态核验）**，核心因视频缺失仍 BLOCKED（`IDEA_ITERATION_MATRIX.json`）。`CURRENT_STATUS.md` 却把结论推广为「证据组合（端点）不如均匀覆盖；强化元发现 CI001」。
- **抽样非独立**：`ct[:60]` 是顺序取前 60 题，StreamingBench 按 sample 聚簇，同视频多题相邻 → 未按视频聚类，也未做聚类 bootstrap。
- **结论**：「端点组合（旧 4+新 4）在 CT 子集上方向性低于 uniform」真实，但**「FALSIFIED / 不如均匀覆盖 / 强化 CI001」是过度声称**——欠功效 + 地板效应 + 非核心子集 + 非独立抽样。需：更强 reader（8B/32B）或更大 n、聚类 bootstrap、并补 MCU/ACU 核心后再判 I10。

---

## 5. 结论分拣

### 5.1 可信（可保留，需去掉强措辞）

1. **更多帧大幅有效**：H005 V1/V2 中 4→16 帧 +20/+27.5 分，效应量远大于 n=40/60 的噪声带，成立且与 H001 一致。
2. **「题型（计数/OCR）作为下钻代理太弱」（H005 V1）**与**「4 帧下模型自一致率高但仍错，故自一致性不是下钻代理」（H005 V2）**：机制发现方向可信，是三条里最有价值的部分。
3. **纯字幕单独作答远弱于视觉（H005 V0）**：真实但平凡（无视觉 vs 有视觉）。
4. **「关键词定位/端点组合在已测配置下未超过均匀」的窄观察**：方向真实，但只能是「方向性迹象」，不是「否证」。

### 5.2 过度声称（必须撤回/降级）

1. **H005「规则门控无法同预算击败固定深度」**：「同预算」从未实测；「无法击败」基于 2 个弱信号 + n=40 不显著的 oracle 上界。
2. **H005「帧预算本质是『帧不够』而非『分配不当』」**：单一 4B/单基准/2 信号外推到普适命题。
3. **H005 V2「oracle 上界仅 65%（门控上限有限）」**：n=40 差 2 题，不显著。
4. **H005 V0「字幕弱（显著）」**：CI 无代码来源、无法复核，且「显著」测的是平凡的无视觉 vs 有视觉。
5. **H006「字幕定位不如均匀（否证/FALSIFIED）」**：非配对比较（两臂样本集可能不同）+ 欠功效 + 定位与覆盖混淆。
6. **H010「端点组合不如均匀（否证/FALSIFIED，强化 CI001）」**：欠功效 + 地板效应 + 非核心 CT 子集 + 非独立抽样。
7. **三处 `CURRENT_STATUS.md` 的「FALSIFIED」标签**：应改为「负方向迹象，未显著，欠功效」；`NEGATIVE_RESULTS.md N002/N004/N005` 的「科学假设错误」措辞同步降级（N004 已部分诚实）。

### 5.3 需补什么（按优先级）

1. **逐样本落盘**（`predictions.jsonl` / `per_sample_results.jsonl`）——三条全部没有，是任何结论的前提（违反 LAB_CHARTER §212）。
2. **配对 bootstrap 95% CI + McNemar**：把 `mcq_eval.paired_bootstrap`（现为死代码）真正接上。
3. **H005：加同预算对照**（gated vs `fixed6/fixed8`），核对 `DETAIL_TYPES` 字符串匹配；oracle 上界用 ≥ n=90 重测。
4. **H006：落盘 `n_located`，在相同样本集上重算配对差；加「随机段/中点 60s 窗口」对照以分离「定位」与「覆盖」**。
5. **H010：更强 reader（8B/32B）或 n≥150 提升功效；按视频聚类/聚类 bootstrap；补 MCU/ACU 核心子集**。
6. **地板效应显式处理**：低准确率（距 chance < 20 分）任务的 null 结果一律标注「可能为地板伪 null」，不得写成「否证」。

---

## 6. 逐项状态汇总

| 项 | 判定 |
|---|---|
| 同 reader / 同 prompt / temperature=0 口径 | PASS |
| H010 前缀因果（[0,t_q] 无未来泄漏） | PASS |
| H005 V1 nested 采样（fixed4 ⊂ fixed16） | PASS |
| H005 V2 oracle 诊断上界（无泄漏） | PASS |
| H005 V0 字幕臂 = 纯文本（模态缺失混淆） | PASS_WITH_LIMITATIONS |
| H005「同预算」对照（fixed6/8） | 缺失（REVISION_REQUIRED） |
| H006 两臂相同样本集（配对） | REVISION_REQUIRED（非配对，n_located 未入库） |
| H006 定位 vs 覆盖分离对照（随机段窗口） | 缺失（REVISION_REQUIRED） |
| H010 按视频聚类抽样/聚类 bootstrap | REVISION_REQUIRED |
| 逐样本落盘 + 配对 bootstrap CI（三条） | REVISION_REQUIRED（`paired_bootstrap` 死代码） |
| n 与功效（H005-V2 n=40、H006/H010 n=60 欠功效） | REVISION_REQUIRED |
| 地板效应披露（低准确率任务） | REVISION_REQUIRED（WHY_UNIFORM 已指出但未传导到 STATUS） |
| 「FALSIFIED / 否证 / 科学假设错误」措辞 | REVISION_REQUIRED（过度声称） |
| 「更多帧显著有效」（4→16 帧 +20~27 分） | PASS（可保留的稳健正信号） |

**最终状态**：
- H005（整体）**REVISION_REQUIRED**（V0/V1/V2 各自的 raw 观察可保留为 PASS_WITH_LIMITATIONS，最终「无法击败固定深度/帧不够 vs 分配不当」结论过度声称）
- H006 **REVISION_REQUIRED**（非配对比较 + 欠功效 + 「FALSIFIED」过度声称）
- H010 **REVISION_REQUIRED**（欠功效 + 地板效应 + 非核心子集 + 「FALSIFIED」过度声称）

均非 INVALID——实现大体正确、raw 观察真实、方向与 H001 一致；问题集中在**统计支撑缺失**与**「否证」级措辞的过度声称**。
