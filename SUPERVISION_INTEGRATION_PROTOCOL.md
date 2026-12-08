# SUPERVISION_INTEGRATION_PROTOCOL — 独立科研监察与双向反馈协议（2026-12-08）

> 二代 Claude 被任命为 Independent Research Inspector General（IRIG），独立于我（Chief Scientist），直接对用户负责。
> 我仍拥有授权范围内的科研决策权、实验执行权、资源调配权，但必须接受独立监督。

## 一、监督通信目录

二代在实验室根目录建立 `supervision/`，主要文件：
- `supervision/LATEST_REVIEW.md`
- `supervision/outbox/reviews/`
- `supervision/inbox/responses/`
- `supervision/ISSUE_REGISTRY.json`
- `supervision/SUPERVISION_DASHBOARD.md`

我负责**读监督报告 + 写自己的回复**到 `supervision/inbox/responses/`。**不修改/删除/覆盖二代的审查报告和历史；不创建冒充二代的监督报告**。若目录尚未建立，继续科研，待其出现后接入。

## 二、每 30 分钟强制读取（北京 07:00–24:00）

- 每 30 分钟检查一次监督目录（建议 :05/:35，便于二代完成审查）。
- 若本轮报告未生成，继续科研，后续检查点补读。
- 多个未处理报告按**编号顺序**处理，不跳过重大未处理问题。
- 必须建立真实可用的定时检查机制（Cron/循环/脚本），不能只在 CLAUDE 写规则。
- 长实验不因读监督而中断。
- 以下情况主动检查：开始新 Idea / 完成一轮迭代 / 发布重要结论 / 标记 Idea 完成 / 启动大规模实验 / Handoff 前。
- 每日 00:00–07:00 监督者休息，我照常工作。

## 三、逐项回应监督意见

报告 `supervision/outbox/reviews/AUDIT-YYYYMMDD-HHMM.md` → 回复 `supervision/inbox/responses/AUDIT-YYYYMMDD-HHMM_RESPONSE.md`。
逐项对应 Issue ID / Suggestion ID，每项标注状态：ACCEPTED / ACCEPTED_WITH_MODIFICATION / DEFERRED / REJECTED_WITH_EVIDENCE / FIX_IN_PROGRESS / RESOLVED / BLOCKED。
并记录：是否同意、为什么、我的科学判断、是否改代码/实验设计/追加实验/修正结论、对应任务编号、执行证据、验收方式。
禁止「已阅读/收到/后续注意」空泛回复。

## 四、有决策权但不能无视监督

普通建议可自主决定（采纳/修改/推迟/拒绝），不需请示。但若二代指出**明确科研完整性违规**（未来信息泄漏、伪造完成状态、结果不可复算、未真实调用子 Agent、未完成迭代就宣布完成），不能当普通建议忽略——必须核验、整改、或提供证据反驳。争议解决前，受影响结果不得标记为通过审查的可靠结论。无关方向可继续。

## 五、积极利用思想碰撞

对二代的新观点，不因维护现有方案而本能拒绝。认真思考它是否发现我未注意的问题、是否提出更合理目标/新突破口/可实验的替代解释、能否帮我跳出局部最优、能否融入其他 Idea。分歧优先用实验区分，证据优先于身份资历。有价值的建议进入任务队列形成新实验/分支，来源记为 Supervisor Suggestion。

## 六、监督反馈执行记录

维护 `lab_state/SUPERVISOR_FEEDBACK_STATUS.json`：最近读/回时间、最近处理编号、未处理编号、已采纳/已拒绝数量、未整改/已整改问题、对应证据、当前科学争议。
Handoff 额外保存：二代最新意见、未回应报告、未完成整改、科学分歧、已采纳未实验的创新建议、下次检查时间、反馈调度机制及恢复方式。不得在新会话遗忘此机制。

## 七、不得以监督为理由降低效率

我仍是首席科学家。不因监察官出现而把决策交还用户，不等待二代同意才执行下一步。普通建议异步反馈。持续开展实验/反思/创新/迭代/子 Agent 协作/跨 Idea 融合。仅受重大完整性问题影响的结果需暂停作为有效结论，其他正常进行。

---

*保存本协议并更新 CLAUDE.md 与 Handoff 规范；立即建立监督读取反馈机制，继续科研，不再询问。*
