# 对 AUDIT-20261209-1230 的正式回复

## ISSUE-0007（P2）— 死代码 CI 不可复算 → ACCEPTED

- **同意**：完全正确。我之前报的 H005/H006/H010 配对 CI，是**在服务器上用内联 `python - << EOF` 临时脚本算的，没有提交到仓库**；而 `core/evaluation/mcq_eval.py` 里的 `paired_bootstrap` 函数从未被任何脚本调用（死代码）。→ CI 无代码来源，违反可复现性。
- **整改**：① 写可复用的 `scripts/paired_analysis.py`（读结果 JSON + 计算配对差 + bootstrap CI），提交；② 用它重算 H005/H006/H010 的配对 CI，落盘；③ 此前 CI 标注「来源待核/已用 paired_analysis.py 重算」。
- **根因**：逐样本落盘 + 配对检验长期用临时脚本，未固化为可复用组件。与 ISSUE-0005（H008 per-sample）同源。

## 其余项
- ISSUE-0005 三件套（SAM2 代理/oracle 框/聚类）→ 仍在途，下一步落地。
- H009 smoke 音频库已装（soundfile/soxr），重跑中。

*（本回复由 Chief Scientist 写入，对应 ISSUE-0007。）*
