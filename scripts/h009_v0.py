"""H009 (I09) V0：模态贡献阶梯——视觉/音频/文本 谁不可替代。

六臂：V(仅帧) / A(仅音频) / T(仅ASR文本) / V+A / V+T / V+A+T。
主读者 Qwen3-Omni（音视频），T 用 Qwen3-ASR 转写前缀。数据 StreamingBench Omni-Source。
H0：模态阶梯随题型非均匀——ER(情绪)/SD(说话人) 音频独有，SCU 视觉独有。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("USE_HUB_KERNELS", "NO")

import numpy as np
import torch
from PIL import Image

VIDEOMME_ROOT = "/root/autodl-tmp/benchmarks/StreamingBench"
OMNI_CSV = os.path.join(VIDEOMME_ROOT, "data", "StreamingBench", "Omni_Source_Understanding.csv")
OMNI_VIDEO = os.path.join(VIDEOMME_ROOT, "videos", "omni")


def ts2sec(ts):
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def parse_options(s):
    import ast
    return ast.literal_eval(s)


def extract_audio(video_path, t_q, out_wav):
    if t_q <= 0:
        return None
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-t", f"{t_q:.2f}", "-i", video_path,
                    "-ar", "16000", "-ac", "1", out_wav], check=True)
    return out_wav


def extract_frames(video_path, t_q, n):
    if t_q <= 0 or not os.path.exists(video_path):
        return []
    with tempfile.TemporaryDirectory() as tmp:
        pattern = os.path.join(tmp, "f_%04d.jpg")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-t", f"{t_q:.2f}", "-i", video_path,
                        "-vf", f"fps={n / t_q:.4f}", "-frames:v", str(n), pattern], check=True)
        frames = [Image.open(os.path.join(tmp, p)).convert("RGB")
                  for p in sorted(os.listdir(tmp)) if p.endswith(".jpg")]
        return [f.copy() for f in frames[:n]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--omni", default="/root/autodl-tmp/models/Qwen3-Omni-30B-A3B-Instruct")
    ap.add_argument("--asr", default="/root/autodl-tmp/models/Qwen3-ASR-1.7B")
    ap.add_argument("--max-samples", type=int, default=20)
    ap.add_argument("--num-frames", type=int, default=8)
    ap.add_argument("--audio-secs", type=float, default=8.0)
    ap.add_argument("--out", default="runs/h009_v0_20q.json")
    args = ap.parse_args()

    from transformers import Qwen3OmniMoeForConditionalGeneration, Qwen3OmniMoeProcessor, AutoProcessor, AutoModelForSpeechSeq2Seq

    print("[h009-v0] 加载 Omni", flush=True)
    proc = Qwen3OmniMoeProcessor.from_pretrained(args.omni, trust_remote_code=True)
    model = Qwen3OmniMoeForConditionalGeneration.from_pretrained(
        args.omni, torch_dtype=torch.bfloat16, device_map="auto", trust_remote_code=True, use_kernels=False)
    model.eval()
    print("[h009-v0] 加载 ASR", flush=True)
    try:
        asr_proc = AutoProcessor.from_pretrained(args.asr, trust_remote_code=True)
        asr_model = AutoModelForSpeechSeq2Seq.from_pretrained(args.asr, torch_dtype=torch.bfloat16, device_map="cuda", trust_remote_code=True, use_kernels=False)
        asr_model.eval()
    except Exception as e:
        print(f"[h009-v0] ASR加载失败(transformers 4.57 不支持 qwen3_asr)，T臂降级为空: {type(e).__name__}", flush=True)
        asr_proc = asr_model = None

    rows = list(csv.DictReader(open(OMNI_CSV, encoding="utf-8")))
    subset = rows[: args.max_samples]
    print(f"[h009-v0] {len(subset)} 题", flush=True)

    def asr_transcribe(wav):
        if asr_model is None:
            return ""
        import soundfile as sf
        audio_data, sr = sf.read(wav, dtype="float32")
        if audio_data.ndim > 1:
            audio_data = audio_data.mean(axis=1)
        inputs = asr_proc(text="", audio=audio_data, sampling_rate=sr, return_tensors="pt").to("cuda")
        with torch.no_grad():
            ids = asr_model.generate(**inputs, max_new_tokens=256)
        return asr_proc.batch_decode(ids, skip_special_tokens=True)[0].strip()

    def answer_omni(qid, question, options, frames=None, audio=None, text_ctx=None, max_tokens=32):
        prompt = f"Answer the multiple-choice question.\nQuestion: {question}\n" + "\n".join(options) + "\nReply with ONLY the letter."
        if text_ctx:
            prompt = f"Transcript: {text_ctx}\n\n" + prompt
        content = []
        if frames:
            for f in frames:
                content.append({"type": "image", "image": f})
        if audio:
            content.append({"type": "audio", "audio": audio})
        content.append({"type": "text", "text": prompt})
        messages = [{"role": "user", "content": content}]
        text = proc.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        try:
            kw = {"text": [text], "return_tensors": "pt"}
            if frames:
                kw["images"] = [frames]
            if audio:
                kw["audio"] = [audio]
            inputs = proc(**kw)
        except Exception as e:
            return "", f"ERR:{e}"
        inputs = {k: v.to(model.device) if isinstance(v, torch.Tensor) else v for k, v in inputs.items()}
        with torch.inference_mode():
            out = model.generate(**inputs, max_new_tokens=max_tokens, do_sample=False)
        if isinstance(out, tuple):
            out = out[0]
        seqs = getattr(out, "sequences", None)
        if seqs is None:
            seqs = out[0] if isinstance(out, (tuple, list)) else out
        gen = seqs[:, inputs["input_ids"].shape[1]:]
        raw = proc.batch_decode(gen, skip_special_tokens=True)[0].strip()
        m = re.search(r"\b([A-D])\b", raw.upper())
        return (m.group(1) if m else ""), raw

    arms = ["V", "A", "T", "V+A", "V+T", "V+A+T"]
    res = {a: [] for a in arms}
    for r in subset:
        qid = r["question_id"]
        question = r["question"]
        opts = parse_options(r["options"])
        gold = r["answer"]
        task = r["task_type"]
        t_q = ts2sec(r["time_stamp"])
        m = re.search(r"sample_(\d+)", qid)
        vpath = os.path.join(OMNI_VIDEO, f"sample_{m.group(1)}", "video.mp4") if m else None
        frames = extract_frames(vpath, t_q, args.num_frames) if vpath else []
        wav = os.path.join(tempfile.mkdtemp(), "a.wav")
        audio = extract_audio(vpath, min(t_q, args.audio_secs), wav) if vpath else None
        try:
            transcript = asr_transcribe(wav) if audio else ""
        except Exception as e:
            print(f"  [asr-fallback] {qid} ASR失败降级为空: {type(e).__name__}", flush=True)
            transcript = ""

        for arm in arms:
            f = frames if "V" in arm else None
            a = audio if "A" in arm else None
            tctx = transcript if "T" in arm else None
            pred, raw = answer_omni(qid, question, opts, frames=f, audio=a, text_ctx=tctx)
            res[arm].append({"pred": pred, "gold": gold, "correct": pred == gold.strip().upper(), "task": task, "raw": raw[:50]})
        print(f"[h009-v0] {qid} {task[:20]} " + " ".join(f"{a}={res[a][-1]['pred']}" for a in arms) + f" gold={gold}", flush=True)

    summary = {}
    for a in arms:
        items = res[a]
        summary[a] = {"n": len(items), "acc": round(sum(i["correct"] for i in items) / len(items), 3)}
        # 分题型
        by_task = {}
        for i in items:
            by_task.setdefault(i["task"], []).append(i["correct"])
        summary[a + "_by_task"] = {t: round(sum(c) / len(c), 3) for t, c in by_task.items()}
    print("\n=== H009 V0 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"config": vars(args), "summary": summary, "results": res}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
