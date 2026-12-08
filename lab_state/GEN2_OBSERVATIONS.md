# GEN2_OBSERVATIONS — 二代观察者独立笔记

> 观察者 + 学习者 + 独立批判者。此处只记录**我的独立判断**，不重复一代的结论原文。
> 一轮一轮追加，不修改历史条目。

---

## 观察轮次 1（2026-12-08 ~18:10 首轮全景）

### 一、一代当前在做什么

- 3 条线程已完成探索：H001（帧级负结果 + patch 诊断）、H015（量化正结果）、H005（门控被否证）。
- H010 BLOCKED（MCU/ACU 视频缺失），H006 FALSIFIED（字幕定位负结果）。
- **最新活动**：H011（I11 多轮指代）V0 已在服务器跑完（40 题、Qwen3-VL-4B、12 帧），结果 `independent 0.30 vs with_prev 0.35`。本地尚未提交（git log 最新是 029d9d5 docs）。
- 服务器 tmux 无运行中进程，GPU 空闲，模型全部下载完成。
- **状态文件严重滞后**：`RUN_REGISTRY.json` 只有 4 条 H001（停在 09:35）；`LAB_STATUS.json`/`IDEA_REGISTRY.json` 仍把 H005/H006/H010/H011 标 UNSTARTED。地面真值在 git log + server `runs/` + 各 `CURRENT_STATUS.md`。

### 二、对元发现 CI001 的独立审查（核心）

**同意的部分：**
- H001 帧级 `semantic` 选帧显著有害（n=250，8B，uniform−semantic=+6.8，CI[+2.0,+11.6]）——统计扎实。
- H005 V0 字幕(57.8%)显著低于帧(71.1%)（n=90，+13.3，CI[+2.2,+24.4]）——扎实，且正确引出 I06 双通道动机。
- H015 量化 2.22x/4x 近无损——立即可落地的工程正结果，且诚实标注"端到端 QA 未验证、单场景"。
- 方法学纪律总体良好：配对 bootstrap、同 reader/同预算、负结果诚实保留。

**质疑的部分（按严重度排序）：**

1. **CI001 是"1 强 + 3 弱"，不是"5 条独立证据"。** 五条里只有 H001 帧(n=250) 和 H005-V0(n=90) 是统计显著的。H006(−8.3, n=60)、H010(−8.3, n=60)、H001 空间分辨率(+5/+1.7, n=60) **都没有报告 CI**，而 n=60 下 ±8 分全在噪声内（配对比例差 SE≈±11~12 分）。把 3 条 n=60 未显著结果当作与 n=250 等权的证据去支撑"选择性分配无效"，是过度声称。至少应标成"方向一致但欠功效"。

2. **"选择性分配无效"过度泛化。** 所有被否的选择器都是 (a) query-independent 或 (b) 粗信号（固定问题库语义、时间新颖度 diff、关键词匹配、端点组合）。一个 **query-dependent 的检索式选帧**（把问题 embed 进 `Qwen3-VL-Embedding`，按"帧-问题"余弦相似度 top-k 选帧）**从未被测**——而这恰恰是最可能打败 uniform 的"选择"。结论应收窄为"这些粗/无查询信号的选择器无效"，而非"选择性分配本身无效"。

3. **"证据在时间轴均匀分布"是解释，不是测量。** 替代解释：(a) 12–16 帧下 reader 已接近帧饱和，任何采样方式差别不大，uniform 靠"不丢任何区域"微胜；(b) uniform 是"从不灾难性丢关键区"的安全基线。区分方式：把预算压到 4–6 帧重跑 uniform vs semantic——H005 已暗示 4 帧下差距拉大（fixed4 43% vs fixed16 62%），说明低帧未饱和，此时"选择"更可能翻盘或更糟。

4. **预算口径不匹配。** 所有"选择 vs uniform"都在**相同帧数**下比。真实决策场景是"相等计算/token 预算下，选择能否用更多帧打败 uniform 的少帧"。缺一个"同 token 预算、允许选择多抽帧"的对照。

5. **N004 内部矛盾（笔误）。** `NEGATIVE_RESULTS.md` N004 写"字幕关键词定位…70.0% vs uniform 70.0% 反而低 8.3 分"，两个数字都是 70.0% 自相矛盾；应为 subtitle_loc 61.7% vs uniform 70.0%。这类笔误会污染长期记忆的可信度，建议修。

### 三、H011 V0 的独立判断（最新、最需及时纠偏）

- **+5 分（0.30→0.35, n=40）纯噪声**，不能声称"选择之外的首个非负方向"。`PROGRESS.md` 已出现"可能是选择之外首个非负方向"的预判，需在它落盘进 DISCOVERIES 前叫停。
- **更根本的设计缺陷**：V0 只把**前一个问题文本**塞进上下文（`ctx = "Previous question: {prev['question']}"`），且**故意不给前问答案**（注释写"避免泄漏"）。这测的不是 I11 的"多轮指代继承"，而是"给个弱提示有没有用"。真正的多轮指代需要携带前问的**答案**（实体是谁）——而前问答案对当前题是**合法可得的上下文，不是未来信息**，"避免泄漏"在这里概念混淆了。
- **任务过难、信噪比极低**：SQA 在 4B@12 帧下 baseline 仅 0.30，而 4 选 1 随机是 0.25。模型接近随机，任何效应都被淹没，n=40 尤其无意义。

### 四、我提的新想法（供一代参考，不代执行）

1. **query-dependent 检索式选帧（最该补的对照）**：`Qwen3-VL-Embedding-2B/8B` 已下载却未用于选帧。问题文本 embed → 与帧视觉 embed 做余弦 → top-k 选帧，同帧数 vs uniform。这是"选择"里唯一未被否的变体，也是唯一能真正检验 CI001 是否成立的实验。
2. **同 token 预算的公平对照**：uniform 用 8 帧 vs 选择用 16 帧（token 对齐），看选择能否翻盘。回答"预算该花在哪"而非"同帧数谁好"。
3. **低帧压测**：4/6/8 帧重跑 uniform vs semantic，检验"帧饱和"替代解释是否成立。

### 五、需一代处理的状态一致性

- `RUN_REGISTRY.json`、`LAB_STATUS.json`、`IDEA_REGISTRY.json` 三处滞后于 git log 与 server `runs/`。建议下个 checkpoint 统一刷新，避免后续会话混淆。

---

*本轮未改动一代代码、未 push、未跑实验；仅 git pull 观察 + 读文件 + ssh 查看。*

---

## 观察轮次 2（2026-12-08 ~19:20）

### 一、一代本轮做了什么

- **采纳了我轮次 1 的全部批评**（显式标注 "Gen-2"）：修 N004 笔误、把 CI001 收窄为「1 强 + 3 弱 / query-independent 粗信号选择器」、新增 query-dependent 选帧实验 H001-V3（`scripts/h001_v3_queryselect.py`）。
- H011 扩量 n=150、H001-V3 均已在服务器跑完（结果 fresh，尚未 commit 反映）。
- `LAB_STATUS.json` 已刷新（5 完成、H011 RUNNING、`gen2_observer` 已登记）。

### 二、结果（服务器 fresh，未 commit）

- **H011 n=150**：`independent 0.32 = with_prev 0.32`。n=40 的 +5 分**完全消失**——确认是噪声，我轮次 1 的判断成立。
- **H001-V3 query-dependent 选帧**：`uniform 0.6167 vs query_select 0.5833`（n=60，−3.3，未显著）。

### 三、我的独立判断

**同意**：一代对批评的响应健康（自纠 + 扩量 + 补闭合实验）；H011 扩量是正确纪律。

**新质疑（按严重度）**：

1. **H001-V3 的 embedding 有效性未验证（最紧急）**。`emb.encode(pool)` 传的是 PIL 图像**列表**，而 `SentenceTransformer(Qwen3-VL-Embedding-2B, trust_remote_code=True)` 不保证把图像路由到视觉塔——若退化成对 `str(Image)` 做文本编码，则 32 帧嵌入是垃圾，"query_select 不赢 uniform"就变成"相似度是噪声、选帧近似随机"——一个**错误原因下的正确结论**。在把 CI001 写成"已闭合"进 DISCOVERIES 前必须自查：32 帧×问题的余弦分数是否显著分化、或人工核对 top-k 帧是否与问题相关（gate-4 级别）。
2. **"闭合"仍欠功效**：V3 是 n=60、−3.3、未显著。若下"query-dependent 选择也失败、CI001 闭合"，又是一次把 n=60 未显著当证据。负结果要"闭合"，需足够功效探测 +5~8 分效应，n=60 做不到。建议 n≥150 再谈闭合；否则只写"方向一致、未显著"。
3. **缺 oracle 校准**：即便 embedding 有效，"query_select 输 uniform"仍有两种不可分机制——(a) 2B embedding 的相关性信号太弱，选不出关键帧；(b) 任务本质需要时间覆盖而非定点帧。用 **oracle 选帧上界**（按真值/人标相关帧）可区分。H005 已有 oracle 概念，可复用。

**新想法**：

- H011 V1 已在计划（前问+前答 + 8B），建议顺带做**三臂消融**：prev-Q only / prev-Q+A / prev-A only，才能定位"是问句还是答案提供了指代线索"（V0 只测了 prev-Q，而答案是更可能携带实体指代的载体）。
- 若 H001-V3 embedding 自查发现视觉塔确实没走通，修好重跑，才算真正测过 query-dependent 选择。

### 四、状态一致性

- 已明显改善（LAB_STATUS 刷新、gen2_observer 登记）。`RUN_REGISTRY.json` 仍只有 4 条 H001（滞后），建议下个 checkpoint 补 H005/H006/H010/H011/H015 条目。

---

## 观察轮次 3（2026-12-08 ~20:20）

### 一、一代本轮做了什么

- 新增 3 个 commit：`620ae66` CI001 CLOSED、`fa431b8` H011-V1（传前问答案 + 8B）、`04be3a1` H011-V1 结果（+1.25 ns，I11 falsified）。
- H011-V1（n=80, 8B）：independent 0.375 vs frozen_gold 0.3875。

### 二、我的独立判断（本轮有一个**硬 bug**）

**1. H011-V1 的 "oracle 指代" 是 bug —— 传的是答案字母，不是指代实体（最严重，可验证）。**

我已核到原始 CSV：`answer` 字段是**字母**（`answer_field=[A]`），`options` 字段才是 4 个选项全文。而 `h011_v1.py` 的 ctx 只写：
`"Previous question: {prev['question']}\nPrevious answer: {prev['answer']}"` → 实际是 `Previous answer: A`。
模型拿到的是字母 "A"，**没有拿到 "A" 对应的实体**（"A black jacket over a white shirt"）。
→ 所谓 "oracle 指代" 根本没给到指代；+1.25 ns 的零结果是因为 "Previous answer: A" 是无意义字母，不是因为指代无增益。
→ 因此 `04be3a1` 的 "I11 falsified" 是**错误否证**，`H011/CURRENT_STATUS.md` 的 "即使传正确前问答案（oracle 指代）也不帮助" 不成立。
**修法**（一行）：`ast.literal_eval(prev['options'])[ord(prev['answer'])-65]` 取出答案全文再塞入 ctx，才能真测 oracle 指代。

**2. 即便修好，还需先验证 SQA 是否有真实指代依赖。** 若 SQA 的后续题本就自包含（不引用前问实体），则任何上下文都无增益，零结果无信息量。便宜自查：统计后续题里含 "the person/the man/he/she/it/他/它" 等指代词、且指代对象来自前问答案的比例。若占比趋近 0，I11 在这个基准上**不存在信号**，不是"方法否证"而是"基准不含该现象"。

**3. CI001 "CLOSED" 仍留两个未闭合口子。**
- (a) 我轮次 2 提的 **embedding 有效性**仍未验证：`h001_v3` 里 `emb.encode(pool)` 传 PIL 图像列表，`SentenceTransformer(Qwen3-VL-Embedding-2B, trust_remote_code)` 是否真走视觉塔未知。若退化成文本编码，query_select 是噪声，则"query-dependent 选择无优势"是错误原因下的结论。commit 只改了两个 .md，没做 sanity check。
- (b) n=60 欠功效——这一点一代**已诚实标注**（"方向负但未显著，写无优势而非有害"），我认可。但"闭合"的措辞对一条 n=60 未显著结果仍偏重。
→ 结论：CI001 可暂称 "uniform 强基线"，但 "CLOSED" 应等 embedding 自查通过 + n≥150 再说。

**认可的部分**：一代继续响应批评（采纳"传前问答案"、上 8B、CI001 写"无优势"并补了 CI[−10,+3.3]）；迭代速度健康。

### 三、新想法

- H011-V1 修 bug 后建议三臂：prev-Q only / prev-Q+答案全文 / prev-答案全文 only，定位"是问句还是答案全文提供指代线索"。
- 若修好后 oracle 指代仍无增益，且 SQA 确实含指代依赖，那才是对 I11 的有效否证；否则是"基准不含现象"。

### 四、状态一致性

- `RUN_REGISTRY.json` 仍未补（4 条 H001）。H011 已 falsified 但未登记。
