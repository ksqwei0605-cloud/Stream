"""H002 (I02) V0：静态锚点——diff-only 是否系统性丢失静态证据，anchor 能否救回。

在「静态/计数/物体」题上比较：uniform vs diff(只留变化) vs anchor+diff(静态锚点+变化)。
若 anchor+diff 显著优于 diff-only，则证实「差分压缩丢静态证据」+ 锚点有效。
数据：StreamingBench Real-Time 的 CT(Counting)/OP(Object)/ATP(Attribute)。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np

from core.datasets import streamingbench
from core.compression.frame_select import diff_scores
from core.evaluation import mcq_eval
from core.models.vlm_runner import Qwen3VLRunner


def select_uniform(frames, k):
    if k >= len(frames):
        return frames
    idx = np.linspace(0, len(frames) - 1, k).astype(int)
    return [frames[i] for i in sorted(idx)]


def select_diff(frames, k):
    if k >= len(frames):
        return frames
    s = diff_scores(frames)
    idx = sorted(range(len(frames)), key=lambda i: -s[i])[:k]
    return [frames[i] for i in sorted(idx)]


def select_anchor_diff(frames, k, anchor_frac=0.5):
    """anchor = 低时间新颖度（静态）的帧；diff = 高新颖度的帧。各占一半。"""
    if k >= len(frames):
        return frames
    s = diff_scores(frames)
    n_anchor = int(k * anchor_frac)
    n_diff = k - n_anchor
    # 静态 = diff 分最低的；但首帧 diff=0（无前帧），会全进 anchor，需排除首帧做 anchor 会退化为首帧
    anchor_idx = sorted(range(len(frames)), key=lambda i: s[i])[:n_anchor]
    diff_idx = sorted(range(len(frames)), key=lambda i: -s[i])[:n_diff]
    return [frames[i] for i in sorted(set(anchor_idx) | set(diff_idx))][:k]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--max-samples", type=int, default=60)
    ap.add_argument("--pool", type=int, default=16)
    ap.add_argument("--keep", type=int, default=8)
    ap.add_argument("--tasks", default="Counting,Object Recognition,Attribute Recognition")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    tasks = set(t.strip() for t in args.tasks.split(","))

    questions = [q for q in streamingbench.load_questions() if q["task_type"] in tasks]
    subset = questions[: args.max_samples]
    print(f"[h002] {len(subset)} 题（静态/计数/物体/属性）", flush=True)

    runner = Qwen3VLRunner(args.model)
    res = {"uniform": [], "diff": [], "anchor_diff": []}
    for q in subset:
        pool = streamingbench.extract_prefix_frames(q["video_path"], q["time_seconds"], args.pool)
        for arm, sel in [
            ("uniform", select_uniform(pool, args.keep)),
            ("diff", select_diff(pool, args.keep)),
            ("anchor_diff", select_anchor_diff(pool, args.keep)),
        ]:
            r = runner.answer_mcq(q["question_id"], q["question"], q["options_list"], sel)
            res[arm].append({"pred": r.pred, "gold": q["answer"], "correct": mcq_eval.exact_match(r.pred, q["answer"]), "task": q["task_type"]})
        print(f"[h002] {q['question_id']} uniform={res['uniform'][-1]['pred']} diff={res['diff'][-1]['pred']} "
              f"anchor_diff={res['anchor_diff'][-1]['pred']} gold={q['answer']}", flush=True)

    summary = {a: mcq_eval.summarize([{"pred": it["pred"], "gold": it["gold"], "task_type": ""} for it in res[a]])["overall"] for a in res}
    print("\n=== H002 V0 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "results": res, "summary": summary}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
