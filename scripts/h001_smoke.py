"""H001 (I01) 首个 smoke test：uniform 帧采样的端到端 pipeline 验证。

只跑少量样本，验证：数据加载 → 前缀取帧 → VLM 答题 → MCQ 评估 全链路可用。
结果不能作为科研性能结论（Stage 0）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.datasets import streamingbench
from core.evaluation import mcq_eval
from core.models.vlm_runner import Qwen3VLRunner


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="/root/autodl-tmp/models/Qwen3-VL-4B-Instruct")
    ap.add_argument("--num-frames", type=int, default=16)
    ap.add_argument("--max-samples", type=int, default=8, help="最多跑多少题（smoke）")
    ap.add_argument("--max-videos", type=int, default=3, help="最多涉及多少视频")
    ap.add_argument("--out", default=None, help="结果 JSON 输出路径")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    print(f"[smoke] 加载数据 CSV: {streamingbench.REAL_TIME_CSV}", flush=True)
    questions = streamingbench.load_questions()

    # 选 max_videos 个视频的题，再截 max_samples
    seen_videos = []
    subset = []
    for q in questions:
        vid = streamingbench.parse_question_id(q["question_id"])
        if vid not in seen_videos:
            seen_videos.append(vid)
        if len(seen_videos) > args.max_videos:
            break
        subset.append(q)
    subset = subset[: args.max_samples]
    print(f"[smoke] 抽取 {len(subset)} 题，覆盖 {len(seen_videos[:args.max_videos])} 个视频", flush=True)

    print(f"[smoke] 加载模型 {args.model}", flush=True)
    runner = Qwen3VLRunner(args.model)

    results = []
    for i, q in enumerate(subset):
        t0 = time.time()
        try:
            frames = streamingbench.extract_prefix_frames(
                q["video_path"], q["time_seconds"], args.num_frames
            )
            r = runner.answer_mcq(
                q["question_id"], q["question"], q["options_list"], frames
            )
            results.append({
                "question_id": q["question_id"],
                "task_type": q["task_type"],
                "pred": r.pred,
                "gold": q["answer"],
                "raw": r.raw,
                "correct": mcq_eval.exact_match(r.pred, q["answer"]),
                "frames": len(frames),
                "tokens": r.tokens,
                "latency_s": round(time.time() - t0, 2),
            })
            print(f"[smoke] {i+1}/{len(subset)} {q['question_id']} "
                  f"pred={r.pred} gold={q['answer']} "
                  f"correct={results[-1]['correct']} ({results[-1]['latency_s']}s)", flush=True)
        except Exception as e:  # noqa: BLE001
            results.append({
                "question_id": q["question_id"], "task_type": q["task_type"],
                "pred": "", "gold": q["answer"], "raw": "", "correct": False,
                "error": f"{type(e).__name__}: {e}",
            })
            print(f"[smoke] {i+1}/{len(subset)} {q['question_id']} ERROR: {e}", flush=True)

    summary = mcq_eval.summarize([{"pred": r["pred"], "gold": r["gold"], "task_type": r["task_type"]} for r in results])
    print("\n=== SMOKE 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "results": results, "summary": summary}, f, ensure_ascii=False, indent=2)
        print(f"\n[smoke] 结果已写入 {args.out}")


if __name__ == "__main__":
    main()
