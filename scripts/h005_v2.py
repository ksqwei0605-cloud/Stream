"""H005 V2：自一致性门控下钻。

臂：
- fixed4 / fixed16（基线）。
- gated_sc：4 帧 × 3 次采样(temperature=0.7)；若答案不一致 → 下钻 16 帧重答。
- oracle：4 帧答错 → 下钻 16 帧（门控上界，答案需 gold，仅诊断用）。
检验自一致性是否比题型门控(H005 V1)更好地逼近 fixed16。
"""
from __future__ import annotations

import argparse
import json
import os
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--max-samples", type=int, default=40)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    t = pq.read_table(PARQUET)
    cols = {c: t.column(c).to_pylist() for c in t.column_names}
    subset = list(range(min(args.max_samples, t.num_rows)))
    print(f"[h005-v2] {len(subset)} 题", flush=True)

    runner = Qwen3VLRunner(args.model)
    res = {"fixed4": [], "fixed16": [], "gated_sc": [], "oracle": []}
    for idx in subset:
        qid = cols["question_id"][idx]
        vid = cols["videoID"][idx]
        q = cols["question"][idx]
        opts = cols["options"][idx]
        gold = cols["answer"][idx]
        vpath = os.path.join(VIDEO_DIR, f"{vid}.mp4")
        f16 = extract_frames(vpath, 16)
        f4 = f16[::4][:4] if f16 else []

        # fixed4 / fixed16
        r4 = runner.answer_mcq(qid, q, opts, f4)
        r16 = runner.answer_mcq(qid, q, opts, f16)
        res["fixed4"].append({"pred": r4.pred, "gold": gold, "correct": mcq_eval.exact_match(r4.pred, gold)})
        res["fixed16"].append({"pred": r16.pred, "gold": gold, "correct": mcq_eval.exact_match(r16.pred, gold)})

        # 自一致性：3 次采样
        preds = [runner.answer_mcq(qid, q, opts, f4, temperature=0.7).pred for _ in range(3)]
        consistent = len(set(preds)) == 1
        if consistent:
            rg = runner.answer_mcq(qid, q, opts, f4)
        else:
            rg = r16
        res["gated_sc"].append({"pred": rg.pred, "gold": gold, "correct": mcq_eval.exact_match(rg.pred, gold), "drilled": not consistent})

        # oracle 上界（4 帧答错则下钻）
        ro = r16 if not mcq_eval.exact_match(r4.pred, gold) else r4
        res["oracle"].append({"pred": ro.pred, "gold": gold, "correct": mcq_eval.exact_match(ro.pred, gold), "drilled": not mcq_eval.exact_match(r4.pred, gold)})

        print(f"[h005-v2] {qid} sc_drill={not consistent} f4={r4.pred} f16={r16.pred} sc={rg.pred} gold={gold}", flush=True)

    summary = {arm: mcq_eval.summarize([{"pred": it["pred"], "gold": it["gold"], "task_type": ""} for it in res[arm]])["overall"] for arm in res}
    summary["cost"] = {
        "fixed4": 4.0, "fixed16": 16.0,
        "gated_sc_avg_frames": round(sum(16 if it.get("drilled") else 4 for it in res["gated_sc"]) / len(res["gated_sc"]), 2),
        "gated_sc_drill_rate": round(sum(1 for it in res["gated_sc"] if it.get("drilled")) / len(res["gated_sc"]), 3),
        "oracle_avg_frames": round(sum(16 if it.get("drilled") else 4 for it in res["oracle"]) / len(res["oracle"]), 2),
        "oracle_drill_rate": round(sum(1 for it in res["oracle"] if it.get("drilled")) / len(res["oracle"]), 3),
    }
    print("\n=== H005 V2 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "results": res, "summary": summary}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
