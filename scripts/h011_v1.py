"""H011 V1：多轮指代——传「前问答案」而非仅前问题目（修正 V0 设计缺陷）。

V0 只给前问题目文本，Gen-2 指出真正的多轮指代需传前问答案（合法上下文，非未来信息）。
本 V1 检验核心问题：知道正确的指代（前问 gold 答案）是否帮助后续题。
臂：independent（无历史） vs frozen_gold（前问 + 前问 gold 答案）。8B reader。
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
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-8B-Instruct")
    ap.add_argument("--max-samples", type=int, default=80)
    ap.add_argument("--num-frames", type=int, default=12)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    rows = list(csv.DictReader(open(SQA_CSV, encoding="utf-8")))
    by_video = {}
    for r in rows:
        m = re.search(r"sample_(\d+)_(\d+)", r["question_id"])
        if not m:
            continue
        vid = f"sample_{m.group(1)}"
        r["_seq"] = int(m.group(2)); r["_vid"] = vid
        by_video.setdefault(vid, []).append(r)
    for v in by_video:
        by_video[v].sort(key=lambda r: r["_seq"])

    subset = []
    for v, qs in sorted(by_video.items()):
        for i in range(1, len(qs)):
            subset.append((qs[i], qs[i - 1]))
    subset = subset[: args.max_samples]
    print(f"[h011-v1] {len(subset)} 后续题, 8B reader", flush=True)

    runner = Qwen3VLRunner(args.model)
    res = {"independent": [], "frozen_gold": []}
    for cur, prev in subset:
        vpath = os.path.join(SQA_VIDEO, cur["_vid"], "video.mp4")
        frames = extract_frames(vpath, ts2sec(cur["time_stamp"]), args.num_frames)
        opts = parse_options(cur["options"])

        r1 = runner.answer_mcq(cur["question_id"], cur["question"], opts, frames)
        res["independent"].append({"pred": r1.pred, "gold": cur["answer"], "correct": mcq_eval.exact_match(r1.pred, cur["answer"])})

        import ast
        prev_answer_text = ast.literal_eval(prev["options"])[ord(prev["answer"]) - 65]
        ctx = f"Previous question: {prev['question']}\nPrevious answer: {prev_answer_text}"
        r2 = runner.answer_mcq(cur["question_id"], cur["question"], opts, frames, context_text=ctx)
        res["frozen_gold"].append({"pred": r2.pred, "gold": cur["answer"], "correct": mcq_eval.exact_match(r2.pred, cur["answer"])})

        print(f"[h011-v1] {cur['question_id']} indep={r1.pred} frozen={r2.pred} gold={cur['answer']}", flush=True)

    summary = {a: mcq_eval.summarize([{"pred": it["pred"], "gold": it["gold"], "task_type": ""} for it in res[a]])["overall"] for a in res}
    print("\n=== H011 V1 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "results": res, "summary": summary}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
