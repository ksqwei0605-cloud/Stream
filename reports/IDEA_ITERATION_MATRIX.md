# IDEA 迭代验收矩阵（诚实审计，2026-12-08 纠偏后）

> 协议：RESEARCH_PROTOCOL_V2。V0 不计入五轮；每轮需 8 项证据才算有效迭代。
> 状态：done=有证据完成；partial=部分/快速改版；none=未做。

| Idea | 源 | 名称 | V0 | V1 | V2 | V3 | V4 | V5 | 真实Agent调用 | 审查状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| H001 | I01 | 四信号Token压缩 | done | partial | partial(分辨率,非机制) | none | none | none | 0 | REVIEW_PENDING |
| H002 | I02 | 静态锚点 | done | none | none | none | none | none | 0 | REVIEW_PENDING |
| H005 | I05 | 粗到细门控 | done | partial | partial | none | none | none | 0 | REVIEW_PENDING |
| H006 | I06 | 字幕双通道定位 | done | none | none | none | none | none | 0 | REVIEW_PENDING |
| H010 | I10 | 状态核验 | partial(仅CT) | none | none | none | none | none | 0 | BLOCKED(MCU/ACU缺失) |
| H011 | I11 | 多轮指代 | done | partial | none | none | none | none | 0 | REVIEW_PENDING |
| H015 | 衍生 | 向量侧压缩 | done | partial | none | none | none | none | 0 | REVIEW_PENDING |
| H008 | I08 | 目标裁剪 | in_progress | none | none | none | none | none | 1(创新科学家已调用) | IN_PROGRESS |
| H003/H004/H007/H009/H012/H013/H014 | — | 其余6+1 | none | none | none | none | none | none | 0 | UNSTARTED |

**结论（诚实）**：**没有任何 Idea 完成 V0-V5 五轮迭代**。此前八个 Idea 均停在 V0（个别 V1/V2 快速改版），无独立审稿，无真实子 Agent 调用（协议 V2 后 H008 是第一个）。此前「已闭合/已否证/探索完成」的标记全部**虚高，已撤销**。

**整改承诺**：此后每个 Idea 按 V0-V5 + 真实多 Agent 完整闭环执行；本矩阵逐轮更新，Agent 调用记录写入 AGENT_EXECUTION_LEDGER.jsonl。
