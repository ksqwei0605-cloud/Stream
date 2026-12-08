"""H008 (I08) V0：目标局部裁剪——空间轴「放大目标 vs 缩全图」。

控制臂 = 均匀8帧 + 全图（前代冠军）。主臂 = 半全景/半目标局部（同像素预算）。
负控制 = 半全景/半随机同面积局部。数据：Video-MME Spatial/Object/Attribute。
正结果判据（创新科学家设定）：crop-full ≥ +3 且 CI 排除 0、随机裁不涨、小目标层显著。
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


def build_full(frame, size=512):
    return frame.resize((size, size), Image.BILINEAR)


def build_half_local(frame, box, size=512):
    half = size // 2
    left = frame.resize((half, size), Image.BILINEAR)
    x1, y1, x2, y2 = [max(0, int(v)) for v in box]
    x2, y2 = max(x1 + 1, min(frame.width, x2)), max(y1 + 1, min(frame.height, y2))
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--dino", default="/root/autodl-tmp/models/grounding-dino-base")
    ap.add_argument("--max-samples", type=int, default=40)
    ap.add_argument("--num-frames", type=int, default=8)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    t = pq.read_table(PARQUET)
    cols = {c: t.column(c).to_pylist() for c in t.column_names}
    subset = []
    for i in range(t.num_rows):
        if cols["task_type"][i] in TARGET_TASKS:
            subset.append(i)
        if len(subset) >= args.max_samples:
            break
    print(f"[h008] {len(subset)} 题", flush=True)

    det = Detector(args.dino)
    runner = Qwen3VLRunner(args.model)
    res = {"full": [], "crop": [], "random": []}
    n_detected = 0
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

        # 检测：在中间帧上，用题干作提示，取最高置信框
        mid = frames[len(frames) // 2]
        box, score = det.detect(mid, q)
        if box is None:
            box_ratio = None
        else:
            bw, bh = box[2] - box[0], box[3] - box[1]
            box_ratio = (bw * bh) / (mid.width * mid.height)
            n_detected += 1

        # 每帧拼画布（用同一固定框）
        full_frames = [build_full(f) for f in frames]
        crop_frames = [build_half_local(f, box) for f in frames] if box else full_frames
        rand_frames = [build_half_random(f, box, seed=idx) for f in frames] if box else full_frames

        rf = runner.answer_mcq(qid, q, opts, full_frames)
        rc = runner.answer_mcq(qid, q, opts, crop_frames)
        rn = runner.answer_mcq(qid, q, opts, rand_frames)
        for arm, r in [("full", rf), ("crop", rc), ("random", rn)]:
            res[arm].append({"pred": r.pred, "gold": gold, "correct": mcq_eval.exact_match(r.pred, gold),
                             "task": cols["task_type"][idx], "box_ratio": box_ratio, "score": score})
        print(f"[h008] {qid} full={rf.pred} crop={rc.pred} rand={rn.pred} gold={gold} "
              f"ratio={None if box_ratio is None else round(box_ratio,3)}", flush=True)

    summary = {a: mcq_eval.summarize([{"pred": it["pred"], "gold": it["gold"], "task_type": ""} for it in res[a]])["overall"] for a in res}
    summary["detected_rate"] = round(n_detected / len(res["full"]), 3)
    # 小目标分层（box_ratio < 0.1 为 small）
    for arm in res:
        small = [it for it in res[arm] if it["box_ratio"] is not None and it["box_ratio"] < 0.1]
        large = [it for it in res[arm] if it["box_ratio"] is not None and it["box_ratio"] >= 0.1]
        summary[f"{arm}_small"] = {"n": len(small), "acc": sum(it["correct"] for it in small) / len(small) if small else None}
        summary[f"{arm}_large"] = {"n": len(large), "acc": sum(it["correct"] for it in large) / len(large) if large else None}
    print("\n=== H008 V0 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "results": res, "summary": summary}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
