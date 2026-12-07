"""H001 V1：帧级选择策略对比（uniform / recent / diff / random）。

同一池 M 帧 → 各策略选 K 帧 → 同一 Qwen3-VL reader 答题 → 配对比较。
Stage 1 探索性评测的前置 smoke：先小样本验证四种策略跑通，再扩量。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.datasets import streamingbench
from core.compression.frame_select import STRATEGIES
from core.compression.semantic import SemanticSelector
from core.evaluation import mcq_eval
from core.models.vlm_runner import Qwen3VLRunner


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--semantic-model", default="/root/autodl-tmp/models/Qwen3-VL-Embedding-2B")
    ap.add_argument("--pool-frames", type=int, default=32, help="候选池帧数 M")
    ap.add_argument("--keep-frames", type=int, default=16, help="每策略保留帧数 K")
    ap.add_argument("--strategies", default="uniform,recent,diff,random")
    ap.add_argument("--max-samples", type=int, default=12)
    ap.add_argument("--max-videos", type=int, default=4)
    ap.add_argument("--split", default=None, help="dev/rest/test；None=不按划分过滤")
    ap.add_argument("--out", default=None)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    strategies = [s.strip() for s in args.strategies.split(",")]

    questions = streamingbench.load_questions()
    if args.split:
        import json
        split_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "configs", "data_split.json")
        with open(split_path) as f:
            split = json.load(f)
        allowed = set(split[f"{args.split}_videos"])
        questions = [q for q in questions if streamingbench.parse_question_id(q["question_id"]) in allowed]
        print(f"[v1] 划分过滤到 {args.split}: {len(questions)} 题", flush=True)
    seen = []
    subset = []
    for q in questions:
        vid = streamingbench.parse_question_id(q["question_id"])
        if vid not in seen:
            seen.append(vid)
        if len(seen) > args.max_videos:
            break
        subset.append(q)
    subset = subset[: args.max_samples]
    print(f"[v1] {len(subset)} 题 / {len(seen[:args.max_videos])} 视频，策略 {strategies}", flush=True)

    runner = Qwen3VLRunner(args.model)
    semantic = SemanticSelector(args.semantic_model) if "semantic" in strategies else None

    per_strategy = {s: [] for s in strategies}
    for i, q in enumerate(subset):
        pool = streamingbench.extract_prefix_frames(q["video_path"], q["time_seconds"], args.pool_frames)
        for s in strategies:
            if s == "semantic":
                sel = semantic.select(pool, args.keep_frames)
            else:
                sel = STRATEGIES[s](pool, args.keep_frames) if s != "random" else STRATEGIES[s](pool, args.keep_frames, args.seed)
            t0 = time.time()
            r = runner.answer_mcq(q["question_id"], q["question"], q["options_list"], sel)
            per_strategy[s].append({
                "question_id": q["question_id"], "task_type": q["task_type"],
                "pred": r.pred, "gold": q["answer"],
                "correct": mcq_eval.exact_match(r.pred, q["answer"]),
                "latency_s": round(time.time() - t0, 2),
            })
            print(f"[v1] {i+1}/{len(subset)} {s:8s} {q['question_id']} "
                  f"pred={r.pred} gold={q['answer']} ({per_strategy[s][-1]['latency_s']}s)", flush=True)

    summary = {}
    for s in strategies:
        summary[s] = mcq_eval.summarize([
            {"pred": r["pred"], "gold": r["gold"], "task_type": r["task_type"]}
            for r in per_strategy[s]
        ])["overall"]

    print("\n=== V1 汇总（各策略 overall）===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "per_strategy": per_strategy, "summary": summary}, f, ensure_ascii=False, indent=2)
        print(f"\n[v1] 结果写入 {args.out}")


if __name__ == "__main__":
    main()
