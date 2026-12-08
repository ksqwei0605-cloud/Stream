"""H010 (I10) V0：状态核验——「最近帧 vs 旧+最新 vs 均匀」在计数题上的对比。

计数题需要区分「现在有几个」vs「刚才有几个」，测试旧证据(早) + 新证据(晚) 的组合
是否比只看最近、或均匀覆盖更好。数据：StreamingBench Real-Time CT(Counting)。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.datasets import streamingbench
from core.evaluation import mcq_eval
from core.models.vlm_runner import Qwen3VLRunner


def select_old_latest(frames, k):
    """k 帧：最早 k//2 + 最晚 k//2。"""
    if k >= len(frames):
        return list(frames)
    half = k // 2
    return list(frames[:half]) + list(frames[-half:])


def select_recent(frames, k):
    return list(frames[-k:]) if k < len(frames) else list(frames)


def select_uniform(frames, k):
    import numpy as np
    if k >= len(frames):
        return list(frames)
    idx = np.linspace(0, len(frames) - 1, k).astype(int)
    return [frames[i] for i in idx]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--max-samples", type=int, default=60)
    ap.add_argument("--pool", type=int, default=16)
    ap.add_argument("--keep", type=int, default=8)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    questions = streamingbench.load_questions()
    ct = [q for q in questions if q["task_type"] == "Counting"]
    subset = ct[: args.max_samples]
    print(f"[h010] {len(subset)} 题（Counting）", flush=True)

    runner = Qwen3VLRunner(args.model)
    res = {"recent": [], "old_latest": [], "uniform": []}
    for q in subset:
        pool = streamingbench.extract_prefix_frames(q["video_path"], q["time_seconds"], args.pool)
        for arm, sel in [
            ("recent", select_recent(pool, args.keep)),
            ("old_latest", select_old_latest(pool, args.keep)),
            ("uniform", select_uniform(pool, args.keep)),
        ]:
            r = runner.answer_mcq(q["question_id"], q["question"], q["options_list"], sel)
            res[arm].append({"pred": r.pred, "gold": q["answer"], "correct": mcq_eval.exact_match(r.pred, q["answer"])})
        print(f"[h010] {q['question_id']} recent={res['recent'][-1]['pred']} "
              f"old_latest={res['old_latest'][-1]['pred']} uniform={res['uniform'][-1]['pred']} "
              f"gold={q['answer']}", flush=True)

    summary = {a: mcq_eval.summarize([{"pred": it["pred"], "gold": it["gold"], "task_type": ""} for it in res[a]])["overall"] for a in res}
    print("\n=== H010 V0 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "results": res, "summary": summary}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
