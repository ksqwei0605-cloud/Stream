"""H005 (I05) V0：粗到细——字幕粗答 vs 抽帧细答 vs 两者。

在 Video-MME（离线长视频）上验证「字幕(粗) 够不够、何时需要帧(细)」，
为门控（自适应深度）打基础。smoke 规模小，不算科研结论。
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
SUB_DIR = os.path.join(VIDEOMME_ROOT, "subtitles", "subtitle")


def srt_to_text(path: str) -> str:
    texts = []
    for l in open(path, encoding="utf-8", errors="replace").read().splitlines():
        l = l.strip()
        if not l or "-->" in l or l.isdigit():
            continue
        texts.append(l)
    return " ".join(texts)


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
    ap.add_argument("--max-samples", type=int, default=12)
    ap.add_argument("--duration", default=None, help="short/medium/long；None=全部")
    ap.add_argument("--num-frames", type=int, default=16)
    ap.add_argument("--arms", default="subtitle,frame,both")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    arms = [a.strip() for a in args.arms.split(",")]

    t = pq.read_table(PARQUET)
    cols = {c: t.column(c).to_pylist() for c in t.column_names}
    subset = []
    for i in range(t.num_rows):
        if args.duration and cols["duration"][i] != args.duration:
            continue
        subset.append(i)
        if len(subset) >= args.max_samples:
            break
    print(f"[h005] {len(subset)} 题, 臂 {arms}", flush=True)

    runner = Qwen3VLRunner(args.model)
    per_arm = {a: [] for a in arms}
    for idx in subset:
        qid = cols["question_id"][idx]
        vid = cols["videoID"][idx]
        question = cols["question"][idx]
        options = cols["options"][idx]
        gold = cols["answer"][idx]
        vpath = os.path.join(VIDEO_DIR, f"{vid}.mp4")
        spath = os.path.join(SUB_DIR, f"{vid}.srt")
        subtitle = srt_to_text(spath) if os.path.exists(spath) else ""
        frames = extract_frames(vpath, args.num_frames) if "frame" in "".join(arms) or "both" in arms else []

        for arm in arms:
            t0 = time.time()
            if arm == "subtitle":
                r = runner.answer_mcq_text(qid, question, options, subtitle)
            elif arm == "frame":
                r = runner.answer_mcq(qid, question, options, frames)
            else:  # both: 帧 + 字幕上下文
                r = runner.answer_mcq(qid, question, options, frames, context_text=subtitle)
            per_arm[arm].append({"pred": r.pred, "gold": gold, "correct": mcq_eval.exact_match(r.pred, gold),
                                 "latency_s": round(time.time() - t0, 2)})
            print(f"[h005] {qid} {arm:9s} pred={r.pred} gold={gold} "
                  f"correct={per_arm[arm][-1]['correct']} ({per_arm[arm][-1]['latency_s']}s)", flush=True)

    summary = {a: mcq_eval.summarize([{"pred": r["pred"], "gold": r["gold"], "task_type": ""} for r in per_arm[a]])["overall"] for a in arms}
    print("\n=== H005 V0 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "per_arm": per_arm, "summary": summary}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
