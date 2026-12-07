"""MCQ 评估：字母精确匹配 + 分项汇总。

负责计算准确率、按 task_type 分层、以及配对差的 bootstrap 置信区间。
"""
from __future__ import annotations

from collections import defaultdict


def exact_match(pred: str, gold: str) -> bool:
    """字母精确匹配（大小写不敏感，两侧去空白）。"""
    return pred.strip().upper() == gold.strip().upper()


def summarize(results: list[dict], key="task_type") -> dict:
    """按指定 key 分层汇总准确率。results 每项含 pred/gold/key。"""
    buckets: dict[str, list[bool]] = defaultdict(list)
    for r in results:
        buckets[r.get(key, "unknown")].append(exact_match(r["pred"], r["gold"]))

    per = {k: {"n": len(v), "acc": sum(v) / len(v) if v else 0.0} for k, v in buckets.items()}
    all_correct = sum(1 for r in results if exact_match(r["pred"], r["gold"]))
    total = len(results)
    return {
        "overall": {"n": total, "acc": all_correct / total if total else 0.0},
        "by_key": per,
    }


def paired_bootstrap(diff: list[int], n_boot: int = 10000, seed: int = 0) -> tuple[float, float]:
    """配对差 (method_a - method_b) 的 bootstrap 95% CI。diff 元素取值 0/1/-1。"""
    import random
    rng = random.Random(seed)
    n = len(diff)
    if n == 0:
        return (0.0, 0.0)
    means = []
    for _ in range(n_boot):
        s = [diff[rng.randrange(n)] for _ in range(n)]
        means.append(sum(s) / n)
    means.sort()
    lo = means[int(0.025 * n_boot)]
    hi = means[int(0.975 * n_boot)]
    return (lo, hi)
