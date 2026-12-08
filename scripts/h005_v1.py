"""H005 V1：视觉粗层 + 题型门控下钻。

臂：
- fixed4：固定 4 帧。
- fixed16：固定 16 帧。
- gated：先 4 帧粗答；若 task_type 是「细节型」(Counting/OCR) 则下钻到 16 帧重答。
同视觉 token 预算视角下比较：门控能否逼近 fixed16 的准确率、又比 fixed16 省帧。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pyarrow.parquet as pq
from PIL import Image

from core.evaluation import mcq_eval
from core.models.vlm_runner import Qwen3VLRunner

VIDEOMME_ROOT = "/root/autodl-tmp/benchmarks/Video-MME"
PARQUET = os.path.join(VIDEOMME_ROOT, "data", "videomme", "test-00000-of-00001.parquet")
VIDEO_DIR = os.path.join(VIDEOMME_ROOT, "videos", "data")

# 细节型任务（需要多帧）
DETAIL_TYPES = {"Counting Problem", "OCR Problems"}


def extract_frames(video_path: str, n: int) -> list[Image.Image]:
    if not os.path.exists(video_path):
        return []
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", video_path], capture_output=True, text=True).stdout.strip()
    try:
        dur = float(dur) if dur else 60.0
    except ValueError:
        dur = 60.0
    fps = max(n / dur, 0.02)
    with tempfile.TemporaryDirectory() as tmp:
        pattern = os.path.join(tmp, "f_%04d.jpg")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", video_path,
                        "-vf", f"fps={fps:.4f}", "-frames:v", str(n), pattern], check=True)
        frames = [Image.open(os.path.join(tmp, p)).convert("RGB")
                  for p in sorted(os.listdir(tmp)) if p.endswith(".jpg")]
        return [f.copy() for f in frames[:n]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--max-samples", type=int, default=60)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    t = pq.read_table(PARQUET)
    cols = {c: t.column(c).to_pylist() for c in t.column_names}
    subset = list(range(min(args.max_samples, t.num_rows)))
    print(f"[h005-v1] {len(subset)} 题", flush=True)

    runner = Qwen3VLRunner(args.model)
    results = {"fixed4": [], "fixed16": [], "gated": []}
    for idx in subset:
        qid = cols["question_id"][idx]
        vid = cols["videoID"][idx]
        question = cols["question"][idx]
        options = cols["options"][idx]
        gold = cols["answer"][idx]
        task = cols["task_type"][idx]
        vpath = os.path.join(VIDEO_DIR, f"{vid}.mp4")
        frames16 = extract_frames(vpath, 16)
        frames4 = frames16[::4][:4] if frames16 else []

        # fixed4
        r4 = runner.answer_mcq(qid, question, options, frames4)
        results["fixed4"].append({"pred": r4.pred, "gold": gold, "correct": mcq_eval.exact_match(r4.pred, gold), "task": task})
        # fixed16
        r16 = runner.answer_mcq(qid, question, options, frames16)
        results["fixed16"].append({"pred": r16.pred, "gold": gold, "correct": mcq_eval.exact_match(r16.pred, gold), "task": task})
        # gated：细节型下钻到 16
        drill = task in DETAIL_TYPES
        rg = r16 if drill else r4
        results["gated"].append({"pred": rg.pred, "gold": gold, "correct": mcq_eval.exact_match(rg.pred, gold), "task": task, "drilled": drill})
        print(f"[h005-v1] {qid} {task[:22]:22s} drill={drill} "
              f"f4={r4.pred} f16={r16.pred} gated={rg.pred} gold={gold}", flush=True)

    summary = {}
    for arm in results:
        items = results[arm]
        summary[arm] = mcq_eval.summarize([{"pred": it["pred"], "gold": it["gold"], "task_type": ""} for it in items])["overall"]
    # 平均帧数（成本）
    summary["cost"] = {
        "fixed4": 4.0,
        "fixed16": 16.0,
        "gated_avg_frames": round(sum(4 if not it.get("drilled") else 16 for it in results["gated"]) / len(results["gated"]), 2),
        "gated_drill_rate": round(sum(1 for it in results["gated"] if it.get("drilled")) / len(results["gated"]), 3),
    }
    print("\n=== H005 V1 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "results": results, "summary": summary}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
