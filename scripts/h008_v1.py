"""H008 V1：目标裁剪——加「中心裁剪」对照 + 落盘逐样本 + 配对 bootstrap。

回应审稿人 REVISION_REQUIRED：
- 加 center（同面积中心裁）臂，区分「分辨率多样性/双面板布局」vs「目标定位」。
- 落盘 predictions.jsonl（逐样本 pred/gold），配对 bootstrap CI。
- 若 center ≈ random ≈ crop（都只涨布局），则机制是「双面板分辨率多样性」，定位无贡献。
"""
from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("USE_HUB_KERNELS", "NO")

import numpy as np
import pyarrow.parquet as pq
import torch
from PIL import Image

from core.evaluation import mcq_eval
from core.models.vlm_runner import Qwen3VLRunner

VIDEOMME_ROOT = "/root/autodl-tmp/benchmarks/Video-MME"
PARQUET = os.path.join(VIDEOMME_ROOT, "data", "videomme", "test-00000-of-00001.parquet")
VIDEO_DIR = os.path.join(VIDEOMME_ROOT, "videos", "data")
TARGET_TASKS = {"Spatial Perception", "Object Recognition", "Attribute Perception", "OCR Problems"}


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
        return [Image.open(os.path.join(tmp, p)).convert("RGB")
                for p in sorted(os.listdir(tmp)) if p.endswith(".jpg")][:n]


class Detector:
    def __init__(self, path, device="cuda"):
        from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
        self.processor = AutoProcessor.from_pretrained(path)
        self.model = AutoModelForZeroShotObjectDetection.from_pretrained(path).to(device)
        self.model.eval()
        self.device = device

    def detect(self, image, phrase):
        inputs = self.processor(images=image, text=phrase, return_tensors="pt").to(self.device)
        with torch.no_grad():
            outputs = self.model(**inputs)
        res = self.processor.post_process_grounded_object_detection(
            outputs, inputs.input_ids, threshold=0.25, text_threshold=0.2,
            target_sizes=[image.size[::-1]])[0]
        if len(res["boxes"]) == 0:
            return None, 0.0
        i = int(res["scores"].argmax())
        return res["boxes"][i].tolist(), float(res["scores"][i])


def _clip_box(frame, box):
    x1, y1, x2, y2 = [max(0, int(v)) for v in box]
    x2, y2 = max(x1 + 1, min(frame.width, x2)), max(y1 + 1, min(frame.height, y2))
    return x1, y1, x2, y2


def build_full(frame, size=512):
    return frame.resize((size, size), Image.BILINEAR)


def build_half_local(frame, box, size=512):
    half = size // 2
    left = frame.resize((half, size), Image.BILINEAR)
    x1, y1, x2, y2 = _clip_box(frame, box)
    crop = frame.crop((x1, y1, x2, y2)).resize((half, size), Image.BILINEAR)
    canvas = Image.new("RGB", (size, size))
    canvas.paste(left, (0, 0)); canvas.paste(crop, (half, 0))
    return canvas


def build_half_random(frame, box, size=512, seed=0):
    rng = random.Random(seed)
    bw, bh = int(box[2] - box[0]), int(box[3] - box[1])
    bw, bh = max(1, min(bw, frame.width)), max(1, min(bh, frame.height))
    x1 = rng.randint(0, frame.width - bw); y1 = rng.randint(0, frame.height - bh)
    return build_half_local(frame, (x1, y1, x1 + bw, y1 + bh), size)


def build_half_center(frame, box, size=512):
    bw, bh = int(box[2] - box[0]), int(box[3] - box[1])
    bw, bh = max(1, min(bw, frame.width)), max(1, min(bh, frame.height))
    x1 = (frame.width - bw) // 2; y1 = (frame.height - bh) // 2
    return build_half_local(frame, (x1, y1, x1 + bw, y1 + bh), size)


def paired_boot(a_correct, b_correct, nboot=20000, seed=0):
    n = len(a_correct)
    diffs = [int(a_correct[i]) - int(b_correct[i]) for i in range(n)]
    rng = random.Random(seed)
    means = []
    for _ in range(nboot):
        means.append(sum(diffs[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    return sum(diffs) / n, means[int(0.025 * nboot)], means[int(0.975 * nboot)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--dino", default="/root/autodl-tmp/models/grounding-dino-base")
    ap.add_argument("--max-samples", type=int, default=100)
    ap.add_argument("--num-frames", type=int, default=8)
    ap.add_argument("--out", default="runs/h008_v1_100q.json")
    args = ap.parse_args()

    t = pq.read_table(PARQUET)
    cols = {c: t.column(c).to_pylist() for c in t.column_names}
    subset = [i for i in range(t.num_rows) if cols["task_type"][i] in TARGET_TASKS][: args.max_samples]
    print(f"[h008-v1] {len(subset)} 题", flush=True)

    det = Detector(args.dino)
    runner = Qwen3VLRunner(args.model)
    arms = ["full", "crop", "random", "center"]
    res = {a: [] for a in arms}
    preds = []  # 逐样本
    for idx in subset:
        qid = cols["question_id"][idx]
        vid = cols["videoID"][idx]
        q = cols["question"][idx]
        opts = cols["options"][idx]
        gold = cols["answer"][idx]
        vpath = os.path.join(VIDEO_DIR, f"{vid}.mp4")
        frames = extract_frames(vpath, args.num_frames)
        if not frames:
            continue
        mid = frames[len(frames) // 2]
        box, score = det.detect(mid, q)

        full_f = [build_full(f) for f in frames]
        crop_f = [build_half_local(f, box) for f in frames] if box else full_f
        rand_f = [build_half_random(f, box, seed=idx) for f in frames] if box else full_f
        cent_f = [build_half_center(f, box) for f in frames] if box else full_f

        row = {"qid": qid, "gold": gold}
        for arm, fr in [("full", full_f), ("crop", crop_f), ("random", rand_f), ("center", cent_f)]:
            r = runner.answer_mcq(qid, q, opts, fr)
            res[arm].append({"pred": r.pred, "gold": gold, "correct": mcq_eval.exact_match(r.pred, gold), "task": cols["task_type"][idx]})
            row[arm] = r.pred
        preds.append(row)
        print(f"[h008-v1] {qid} full={row['full']} crop={row['crop']} rand={row['random']} center={row['center']} gold={gold}", flush=True)

    summary = {}
    for a in arms:
        summary[a] = mcq_eval.summarize([{"pred": it["pred"], "gold": it["gold"], "task_type": ""} for it in res[a]])["overall"]
    # 配对 bootstrap
    for a, b in [("crop", "full"), ("random", "full"), ("center", "full"), ("random", "crop"), ("center", "crop")]:
        m, lo, hi = paired_boot([it["correct"] for it in res[a]], [it["correct"] for it in res[b]])
        summary[f"{a}_vs_{b}_paired"] = {"mean": round(m, 3), "ci": [round(lo, 3), round(hi, 3)]}
    print("\n=== H008 V1 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "summary": summary, "predictions": preds}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
