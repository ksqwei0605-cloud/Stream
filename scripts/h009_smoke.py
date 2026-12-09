"""H009 (I09) Gate 0 smoke：验证 Qwen3-Omni 音频真的进模型（canary 探针）。

创新科学家 H5（强制）：若音频没真进模型，不得下「音频无用」结论。
本 smoke 只验证：① Omni 能加载；② 音频能被处理成输入；③ canary：喂已知音频问「听到什么」，看模型是否真的「听」到。
结果不算科研结论。
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("USE_HUB_KERNELS", "NO")

import numpy as np


def extract_audio(video_path, t_q, out_wav):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-t", f"{t_q:.2f}", "-i", video_path,
                    "-ar", "16000", "-ac", "1", out_wav], check=True)


def main():
    model_path = "/root/autodl-tmp/models/Qwen3-Omni-30B-A3B-Instruct"
    # 用 StreamingBench Omni 一个视频（含音频）
    video = "/root/autodl-tmp/benchmarks/StreamingBench/videos/omni/sample_1/video.mp4"

    import torch
    from transformers import Qwen3OmniMoeForConditionalGeneration, Qwen3OmniMoeProcessor

    print("[h009-smoke] 加载 processor", flush=True)
    processor = Qwen3OmniMoeProcessor.from_pretrained(model_path, trust_remote_code=True)
    print("[h009-smoke] 加载模型", flush=True)
    model = Qwen3OmniMoeForConditionalGeneration.from_pretrained(
        model_path, torch_dtype=torch.bfloat16, device_map="auto", trust_remote_code=True, use_kernels=False)
    model.eval()

    # 抽音频
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        wav = f.name
    extract_audio(video, t_q=8.0, out_wav=wav)

    # canary：问一个明确需要「听」才能答的问题
    question = "What word or sound do you hear in the audio? Reply with the single most salient word you hear."
    messages = [{"role": "user", "content": [
        {"type": "audio", "audio": wav},
        {"type": "text", "text": question},
    ]}]
    text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    try:
        inputs = processor(text=[text], audio=[wav], return_tensors="pt")
    except Exception as e:
        print(f"[h009-smoke] processor 处理音频失败: {type(e).__name__}: {e}", flush=True)
        return
    inputs = {k: v.to(model.device) for k, v in inputs.items()}
    print(f"[h009-smoke] 输入 keys: {list(inputs.keys())}", flush=True)
    # 打印音频相关张量形状（确认音频真的进了 input）
    for k, v in inputs.items():
        if isinstance(v, torch.Tensor) and ("audio" in k.lower() or "feature" in k.lower() or "spectr" in k.lower() or "mel" in k.lower()):
            print(f"  音频张量 {k}: shape={tuple(v.shape)}", flush=True)

    with torch.inference_mode():
        out = model.generate(**inputs, max_new_tokens=32, do_sample=False)
    if isinstance(out, tuple):
        out = out[0]
    gen_ids = out[:, inputs["input_ids"].shape[1]:]
    ans = processor.batch_decode(gen_ids, skip_special_tokens=True)[0].strip()
    print(f"\n[h009-smoke] canary 回答: {ans}", flush=True)
    print("[h009-smoke] 若回答是一个合理的词/声音 → 音频进了模型；若胡言乱语 → 音频没进模型，需查 harness", flush=True)


if __name__ == "__main__":
    main()
