"""H001 V3：query-dependent 检索式选帧 vs uniform。

这是 CI001 元发现里「唯一未测的选择变体」（Gen-2 指出）：用 Qwen3-VL-Embedding-2B
把问题文本 embed，与每帧视觉 embed 做余弦相似度，取 top-k 帧，对比 uniform。
若 query-dependent 选择仍不赢 uniform，则 CI001「覆盖 > 选择」真正闭合。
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
os.environ.setdefault("USE_HUB_KERNELS", "NO")

import numpy as np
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


def uniform_select(frames, k):
    if k >= len(frames):
        return frames
    idx = np.linspace(0, len(frames) - 1, k).astype(int)
    return [frames[i] for i in idx]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--emb-model", default="/root/autodl-tmp/models/Qwen3-VL-Embedding-2B")
    ap.add_argument("--max-samples", type=int, default=60)
    ap.add_argument("--pool", type=int, default=32)
    ap.add_argument("--keep", type=int, default=16)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    from sentence_transformers import SentenceTransformer
    print("[v3] 加载 embedding 模型", flush=True)
    emb = SentenceTransformer(args.emb_model, trust_remote_code=True, device="cuda")

    t = pq.read_table(PARQUET)
    cols = {c: t.column(c).to_pylist() for c in t.column_names}
    subset = list(range(min(args.max_samples, t.num_rows)))
    print(f"[v3] {len(subset)} 题", flush=True)

    runner = Qwen3VLRunner(args.model)
    res = {"uniform": [], "query_select": []}
    for idx in subset:
        qid = cols["question_id"][idx]
        vid = cols["videoID"][idx]
        q = cols["question"][idx]
        opts = cols["options"][idx]
        gold = cols["answer"][idx]
        vpath = os.path.join(VIDEO_DIR, f"{vid}.mp4")
        pool = extract_frames(vpath, args.pool)
        if len(pool) < args.keep:
            continue

        # uniform
        fu = uniform_select(pool, args.keep)
        ru = runner.answer_mcq(qid, q, opts, fu)
        res["uniform"].append({"pred": ru.pred, "gold": gold, "correct": mcq_eval.exact_match(ru.pred, gold)})

        # query-dependent 选择：问题 embed vs 帧 embed 余弦 top-k
        q_emb = emb.encode([q], normalize_embeddings=True)
        f_emb = emb.encode(pool, normalize_embeddings=True)
        scores = (f_emb @ q_emb.T).flatten()
        top_idx = np.argsort(-scores)[: args.keep]
        fq = [pool[i] for i in sorted(top_idx)]
        rq = runner.answer_mcq(qid, q, opts, fq)
        res["query_select"].append({"pred": rq.pred, "gold": gold, "correct": mcq_eval.exact_match(rq.pred, gold)})

        print(f"[v3] {qid} uniform={ru.pred} query_select={rq.pred} gold={gold}", flush=True)

    summary = {a: mcq_eval.summarize([{"pred": it["pred"], "gold": it["gold"], "task_type": ""} for it in res[a]])["overall"] for a in res}
    print("\n=== H001 V3 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "results": res, "summary": summary}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
