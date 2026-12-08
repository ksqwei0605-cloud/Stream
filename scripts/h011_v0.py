"""H011 (I11) V0：多轮指代——独立答 vs 携带前问指代。

SQA 后续题常引用前问（如「前一个问题提到的人」）。测试：把前一个问题文本
作为上下文（指代线索）是否帮助回答后续题。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image

from core.evaluation import mcq_eval
from core.models.vlm_runner import Qwen3VLRunner

SQA_CSV = "/root/autodl-tmp/benchmarks/StreamingBench/data/StreamingBench/Sequential_Question_Answering.csv"
SQA_VIDEO = "/root/autodl-tmp/benchmarks/StreamingBench/videos/sqa"


def ts2sec(ts):
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def parse_options(s):
    import ast
    return ast.literal_eval(s)


def extract_frames(video_path, t_q, n):
    if not os.path.exists(video_path) or t_q <= 0:
        return []
    with tempfile.TemporaryDirectory() as tmp:
        pattern = os.path.join(tmp, "f_%04d.jpg")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-t", f"{t_q:.2f}", "-i", video_path,
                        "-vf", f"fps={n / t_q:.4f}", "-frames:v", str(n), pattern], check=True)
        frames = [Image.open(os.path.join(tmp, p)).convert("RGB")
                  for p in sorted(os.listdir(tmp)) if p.endswith(".jpg")]
        return [f.copy() for f in frames[:n]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--max-samples", type=int, default=40)
    ap.add_argument("--num-frames", type=int, default=12)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    rows = list(csv.DictReader(open(SQA_CSV, encoding="utf-8")))
    # 按视频分组，按 question_id 排序（_sample_N_M 的 M 是题序）
    by_video = {}
    for r in rows:
        m = re.search(r"sample_(\d+)_(\d+)", r["question_id"])
        if not m:
            continue
        vid = f"sample_{m.group(1)}"
        r["_seq"] = int(m.group(2))
        r["_vid"] = vid
        by_video.setdefault(vid, []).append(r)
    for v in by_video:
        by_video[v].sort(key=lambda r: r["_seq"])

    # 收集后续题（seq>=2）及其前一题
    subset = []
    for v, qs in sorted(by_video.items()):
        for i in range(1, len(qs)):
            subset.append((qs[i], qs[i - 1]))
        if len(subset) >= args.max_samples:
            break
    subset = subset[: args.max_samples]
    print(f"[h011] {len(subset)} 后续题", flush=True)

    runner = Qwen3VLRunner(args.model)
    res = {"independent": [], "with_prev": []}
    for cur, prev in subset:
        vpath = os.path.join(SQA_VIDEO, cur["_vid"], "video.mp4")
        t_q = ts2sec(cur["time_stamp"])
        frames = extract_frames(vpath, t_q, args.num_frames)
        opts = parse_options(cur["options"])
        # 独立
        r1 = runner.answer_mcq(cur["question_id"], cur["question"], opts, frames)
        res["independent"].append({"pred": r1.pred, "gold": cur["answer"], "correct": mcq_eval.exact_match(r1.pred, cur["answer"])})
        # 携带前问（只给前问题目文本，不给答案，避免泄漏）
        ctx = f"Previous question: {prev['question']}"
        r2 = runner.answer_mcq(cur["question_id"], cur["question"], opts, frames, context_text=ctx)
        res["with_prev"].append({"pred": r2.pred, "gold": cur["answer"], "correct": mcq_eval.exact_match(r2.pred, cur["answer"])})
        print(f"[h011] {cur['question_id']} indep={r1.pred} with_prev={r2.pred} gold={cur['answer']}", flush=True)

    summary = {a: mcq_eval.summarize([{"pred": it["pred"], "gold": it["gold"], "task_type": ""} for it in res[a]])["overall"] for a in res}
    print("\n=== H011 V0 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "results": res, "summary": summary}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
