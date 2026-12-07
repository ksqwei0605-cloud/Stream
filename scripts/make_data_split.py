"""建立 StreamingBench 数据划分（按视频，不按题，避免同视频多题泄漏）。

- test（封存）：100 视频，本轮探索阶段不访问，全量评测时才用。
- dev：100 视频，Stage1 探索 + 调参。
- rest：300 视频，扩量/稳健性。

确定性（seed 固定），输出 configs/data_split.json。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.datasets import streamingbench


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-videos", type=int, default=100)
    ap.add_argument("--dev-videos", type=int, default=100)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    questions = streamingbench.load_questions()
    # 按视频分组
    from collections import defaultdict
    by_video = defaultdict(list)
    for q in questions:
        by_video[streamingbench.parse_question_id(q["question_id"])].append(q)

    videos = sorted(by_video.keys())
    import random
    rng = random.Random(args.seed)
    rng.shuffle(videos)

    test = videos[: args.test_videos]
    dev = videos[args.test_videos: args.test_videos + args.dev_videos]
    rest = videos[args.test_videos + args.dev_videos:]

    split = {
        "seed": args.seed,
        "total_videos": len(videos),
        "total_questions": len(questions),
        "test_videos": test,
        "dev_videos": dev,
        "rest_videos": rest,
        "counts": {
            "test": {"videos": len(test), "questions": sum(len(by_video[v]) for v in test)},
            "dev": {"videos": len(dev), "questions": sum(len(by_video[v]) for v in dev)},
            "rest": {"videos": len(rest), "questions": sum(len(by_video[v]) for v in rest)},
        },
    }

    out = args.out or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "configs", "data_split.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(split, f, ensure_ascii=False, indent=2)
    print(json.dumps(split["counts"], ensure_ascii=False, indent=2))
    print(f"\n[split] 已写入 {out}")


if __name__ == "__main__":
    main()
