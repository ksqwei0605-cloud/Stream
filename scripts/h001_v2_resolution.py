"""H001 V2(空间)：分辨率（patch 预算）vs QA。

补全 CI001 元发现的**空间维度**检验：固定 16 帧（时间覆盖），改变空间分辨率（patch 数），
看「更多空间细节」是否显著帮助 QA。若低分辨率即可 → 空间冗余高，可进一步压缩。
数据：Video-MME（离线）。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pyarrow.parquet as pq
from PIL import Image

from core.evaluation import mcq_eval
from core.models.vlm_runner import Qwen3VLRunner

VIDEOMME_ROOT = "/root/autodl-tmp/benchmarks/Video-MME"
PARQUET = os.path.join(VIDEOMME_ROOT, "data", "videomme", "test-00000-of-00001.parquet")
VIDEO_DIR = os.path.join(VIDEOMME_ROOT, "videos", "data")


def extract_frames(video_path, n):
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


def resize_frames(frames, long_side):
    return [f.copy() for f in _resize_gen(frames, long_side)]


def _resize_gen(frames, long_side):
    for f in frames:
        w, h = f.size
        if max(w, h) <= long_side:
            yield f
            continue
        scale = long_side / max(w, h)
        yield f.resize((int(w * scale), int(h * scale)), Image.BILINEAR)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--max-samples", type=int, default=60)
    ap.add_argument("--num-frames", type=int, default=16)
    ap.add_argument("--resolutions", default="256,512,768")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    resolutions = [int(x) for x in args.resolutions.split(",")]

    t = pq.read_table(PARQUET)
    cols = {c: t.column(c).to_pylist() for c in t.column_names}
    subset = list(range(min(args.max_samples, t.num_rows)))
    print(f"[h001-res] {len(subset)} 题, 分辨率 {resolutions}", flush=True)

    runner = Qwen3VLRunner(args.model)
    res = {f"res{rd}": [] for rd in resolutions}
    for idx in subset:
        qid = cols["question_id"][idx]
        vid = cols["videoID"][idx]
        q = cols["question"][idx]
        opts = cols["options"][idx]
        gold = cols["answer"][idx]
        vpath = os.path.join(VIDEO_DIR, f"{vid}.mp4")
        frames = extract_frames(vpath, args.num_frames)
        for rd in resolutions:
            fr = resize_frames(frames, rd)
            r = runner.answer_mcq(qid, q, opts, fr)
            res[f"res{rd}"].append({"pred": r.pred, "gold": gold, "correct": mcq_eval.exact_match(r.pred, gold)})
        print(f"[h001-res] {qid} " + " ".join(f"res{rd}={res[f'res{rd}'][-1]['pred']}" for rd in resolutions) + f" gold={gold}", flush=True)

    summary = {k: mcq_eval.summarize([{"pred": it["pred"], "gold": it["gold"], "task_type": ""} for it in res[k]])["overall"] for k in res}
    print("\n=== H001 分辨率 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "results": res, "summary": summary}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
