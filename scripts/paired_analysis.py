"""可复用的配对显著性分析：读结果 JSON，算两臂配对差 + bootstrap 95% CI + McNemar。

用法（服务器）：python paired_analysis.py <result.json> <arm_a> <arm_b> [--key results]
假设 result.json 里 {"results": {arm: [{correct: bool}, ...]}} 或 {"per_arm": {...}}。
这是回应 IRIG ISSUE-0007 的固化版本——此前 CI 由内联临时脚本算出，不可复算。
"""
import argparse
import json
import random


def paired_boot(a_correct, b_correct, nboot=20000, seed=0):
    n = len(a_correct)
    diffs = [int(a_correct[i]) - int(b_correct[i]) for i in range(n)]
    rng = random.Random(seed)
    means = []
    for _ in range(nboot):
        means.append(sum(diffs[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    return sum(diffs) / n, means[int(0.025 * nboot)], means[int(0.975 * nboot)]


def mcnemar(a_correct, b_correct):
    # b_only, a_only 为不一致对
    a_only = sum(1 for i in range(len(a_correct)) if a_correct[i] and not b_correct[i])
    b_only = sum(1 for i in range(len(a_correct)) if b_correct[i] and not a_correct[i])
    return a_only, b_only


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("result_json")
    ap.add_argument("arm_a")
    ap.add_argument("arm_b")
    ap.add_argument("--key", default="results", help="results 或 per_arm")
    args = ap.parse_args()

    d = json.load(open(args.result_json, encoding="utf-8"))
    container = d[args.key]
    a = [it["correct"] for it in container[args.arm_a]]
    b = [it["correct"] for it in container[args.arm_b]]
    n = min(len(a), len(b))
    a, b = a[:n], b[:n]

    mean, lo, hi = paired_boot(a, b)
    a_only, b_only = mcnemar(a, b)
    print(f"{args.arm_a} - {args.arm_b}: n={n}")
    print(f"  配对差 mean={mean:+.3f}  95%CI=[{lo:+.3f}, {hi:+.3f}]")
    print(f"  McNemar: {args.arm_a}对{args.arm_b}错={a_only}, {args.arm_b}对{args.arm_a}错={b_only}")


if __name__ == "__main__":
    main()
