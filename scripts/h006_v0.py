"""H006 (I06) V0：字幕定位 vs 均匀抽帧。

在 Video-MME（离线）上，给定问题，用关键词匹配字幕找到对应时间段，
在该时间段附近抽帧 vs 均匀抽帧，比较 QA 准确率。
检验「字幕定位」能否比「均匀覆盖」更好地找到答案所在帧。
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


def parse_srt(path: str) -> list[tuple[float, float, str]]:
    """返回 [(start_sec, end_sec, text), ...]"""
    if not os.path.exists(path):
        return []
    segs = []
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    i = 0
    while i < len(lines):
        l = lines[i].strip()
        m = re.match(r"(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)", l)
        if m:
            start = ts2sec(m.group(1)); end = ts2sec(m.group(2))
            texts = []
            i += 1
            while i < len(lines) and lines[i].strip():
                texts.append(lines[i].strip()); i += 1
            segs.append((start, end, " ".join(texts)))
        else:
            i += 1
    return segs


def ts2sec(ts: str) -> float:
    ts = ts.replace(",", ".")
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def keyword_overlap(question: str, text: str) -> int:
    qw = set(re.findall(r"[a-zA-Z]{3,}", question.lower()))
    tw = set(re.findall(r"[a-zA-Z]{3,}", text.lower()))
    return len(qw & tw)


def locate_segment(question: str, segs: list[tuple[float, float, str]]) -> float:
    """返回问题最相关的字幕段中点时间；无字幕则返回 None。"""
    if not segs:
        return None
    best = max(range(len(segs)), key=lambda i: keyword_overlap(question, segs[i][2]))
    if keyword_overlap(question, segs[best][2]) == 0:
        return None
    s, e, _ = segs[best]
    return (s + e) / 2


def extract_frames_at(video_path: str, n: int, center: float, width: float = 60.0) -> list[Image.Image]:
    """在 [center-width, center+width] 内抽 n 帧（按需截断到视频内）。"""
    if not os.path.exists(video_path):
        return []
    lo = max(0.0, center - width / 2)
    with tempfile.TemporaryDirectory() as tmp:
        pattern = os.path.join(tmp, "f_%04d.jpg")
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{lo:.2f}", "-i", video_path,
               "-vf", f"fps={n / width:.4f}", "-frames:v", str(n), pattern]
        subprocess.run(cmd, check=True)
        frames = [Image.open(os.path.join(tmp, p)).convert("RGB")
                  for p in sorted(os.listdir(tmp)) if p.endswith(".jpg")]
        return [f.copy() for f in frames[:n]]


def extract_frames_uniform(video_path: str, n: int) -> list[Image.Image]:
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
    ap.add_argument("--num-frames", type=int, default=16)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    t = pq.read_table(PARQUET)
    cols = {c: t.column(c).to_pylist() for c in t.column_names}
    # 只取有字幕的视频
    subset = []
    for i in range(t.num_rows):
        vid = cols["videoID"][i]
        if os.path.exists(os.path.join(SUB_DIR, f"{vid}.srt")):
            subset.append(i)
        if len(subset) >= args.max_samples:
            break
    print(f"[h006] {len(subset)} 题（均有字幕）", flush=True)

    runner = Qwen3VLRunner(args.model)
    res = {"uniform": [], "subtitle_loc": []}
    n_loc = 0
    for idx in subset:
        qid = cols["question_id"][idx]
        vid = cols["videoID"][idx]
        q = cols["question"][idx]
        opts = cols["options"][idx]
        gold = cols["answer"][idx]
        vpath = os.path.join(VIDEO_DIR, f"{vid}.mp4")
        spath = os.path.join(SUB_DIR, f"{vid}.srt")
        segs = parse_srt(spath)

        # uniform
        fu = extract_frames_uniform(vpath, args.num_frames)
        ru = runner.answer_mcq(qid, q, opts, fu)
        res["uniform"].append({"pred": ru.pred, "gold": gold, "correct": mcq_eval.exact_match(ru.pred, gold)})

        # subtitle 定位
        center = locate_segment(q, segs)
        if center is not None:
            fl = extract_frames_at(vpath, args.num_frames, center)
            rl = runner.answer_mcq(qid, q, opts, fl)
            res["subtitle_loc"].append({"pred": rl.pred, "gold": gold, "correct": mcq_eval.exact_match(rl.pred, gold)})
            n_loc += 1
            print(f"[h006] {qid} uniform={ru.pred} loc={rl.pred} gold={gold}", flush=True)
        else:
            print(f"[h006] {qid} uniform={ru.pred} loc=SKIP(无匹配) gold={gold}", flush=True)

    summary = {a: mcq_eval.summarize([{"pred": it["pred"], "gold": it["gold"], "task_type": ""} for it in res[a]])["overall"] for a in res}
    summary["n_located"] = n_loc
    summary["n_uniform"] = len(res["uniform"])
    print("\n=== H006 V0 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "results": res, "summary": summary}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
