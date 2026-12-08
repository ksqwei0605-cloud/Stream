"""H001 V2a：patch 级信号诊断（新颖度 + 主导度）。

目的：回答「patch 级 token 选择是否有信号」——提取视觉塔 patch 特征，
计算相邻帧差分(novelty)和 norm(dominance)，检验二者的分布/相关性/空间结构。
不跑 QA，纯诊断；结果供 Chief Scientist 判断 V2b(re-injection) 是否值得。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("USE_HUB_KERNELS", "NO")

from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--video", default="/root/autodl-tmp/benchmarks/StreamingBench/videos/real/sample_1/video.mp4")
    ap.add_argument("--n-frames", type=int, default=4)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    import torch
    from transformers import Qwen3VLForConditionalGeneration, AutoProcessor

    print("[v2a] 加载模型", flush=True)
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        args.model, torch_dtype=torch.bfloat16, device_map="cuda", use_kernels=False)
    processor = AutoProcessor.from_pretrained(args.model)

    # 抽 n 帧（均匀）
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(args.n_frames):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(i * 2 + 1),
                            "-i", args.video, "-frames:v", "1", os.path.join(tmp, f"f{i}.jpg")], check=True)
        frames = [Image.open(os.path.join(tmp, f"f{i}.jpg")).convert("RGB") for i in range(args.n_frames)]

    # 逐帧 forward 视觉塔拿 patch 特征
    print("[v2a] 提取 patch 特征", flush=True)
    patch_feats = []
    with torch.inference_mode():
        for i, img in enumerate(frames):
            inputs = processor(images=[img], return_tensors="pt")
            pv = inputs["pixel_values"].to("cuda")
            gtw = inputs["image_grid_thw"].to("cuda")
            out = model.model.visual(pv, gtw)
            last = out.last_hidden_state  # (num_patches, hidden_dim)
            patch_feats.append(last.float().cpu().numpy())
            if i == 0:
                print(f"  frame0 patch feature shape: {last.shape}", flush=True)

    # 信号计算
    print("[v2a] 计算新颖度 + 主导度", flush=True)
    stats = {"frame_patch_shapes": [p.shape for p in patch_feats]}
    # 归一化
    norms = [np.linalg.norm(p, axis=1) for p in patch_feats]
    dominance = norms  # 主导度 = patch L2 norm
    # 新颖度 = 与前一帧同位置 patch 的余弦距离（需要 patch 数相同）
    novelty = []
    for t in range(1, len(patch_feats)):
        a, b = patch_feats[t], patch_feats[t - 1]
        n = min(a.shape[0], b.shape[0])
        a, b = a[:n], b[:n]
        a = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-8)
        b = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-8)
        cos = (a * b).sum(axis=1)
        novelty.append(1.0 - cos)  # 余弦距离

    dom = np.concatenate(dominance)
    stats["dominance"] = {"mean": float(dom.mean()), "std": float(dom.std()),
                          "min": float(dom.min()), "max": float(dom.max()),
                          "cv": float(dom.std() / (dom.mean() + 1e-8))}
    nov = np.concatenate(novelty) if novelty else np.array([0.0])
    stats["novelty"] = {"mean": float(nov.mean()), "std": float(nov.std()),
                        "min": float(nov.min()), "max": float(nov.max())}
    # 新颖度与主导度的相关性（同帧内）
    corrs = []
    for t in range(1, len(patch_feats)):
        n = min(patch_feats[t].shape[0], patch_feats[t - 1].shape[0])
        corrs.append(float(np.corrcoef(novelty[t - 1][:n], dominance[t][:n])[0, 1]))
    stats["corr_novelty_dominance_per_frame"] = corrs
    stats["corr_mean"] = float(np.mean(corrs)) if corrs else None

    print(json.dumps(stats, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
        print(f"[v2a] 结果写入 {args.out}")


if __name__ == "__main__":
    main()
