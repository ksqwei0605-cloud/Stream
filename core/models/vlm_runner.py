"""统一 VLM 调用器：Qwen3-VL（本地）MCQ 答题。

固定 prompt、temperature=0、贪婪解码，保证同一 reader 口径可复现。
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any

# transformers 5.x 的 hub-kernels 特性会从 huggingface.co 下载优化内核，
# 服务器无法直连 hf，必须禁用（否则加载模型时触发 trust/下载失败）。
os.environ.setdefault("USE_HUB_KERNELS", "NO")

import torch
from PIL import Image


@dataclass
class MCQResult:
    question_id: str
    pred: str          # 预测的选项字母，如 "A"（无法解析则为 ""）
    raw: str           # 模型原始输出文本
    tokens: int        # 生成 token 数
    ok: bool           # 是否成功


MCQ_PROMPT_TEMPLATE = (
    "Answer the following multiple-choice question about the video frames.\n"
    "Question: {question}\n"
    "{options}\n"
    "Reply with ONLY the letter of the correct option (e.g. A)."
)


class Qwen3VLRunner:
    """本地 Qwen3-VL reader，输入一列帧图像 + 问题 + 选项，输出选项字母。"""

    def __init__(self, model_path: str, device: str = "cuda", torch_dtype=torch.bfloat16):
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self.model_path = model_path
        self.processor = AutoProcessor.from_pretrained(model_path, trust_remote_code=True)
        self.model = AutoModelForImageTextToText.from_pretrained(
            model_path,
            torch_dtype=torch_dtype,
            device_map="auto",
            trust_remote_code=True,
            use_kernels=False,
        )
        self.model.eval()
        self.device = device

    def _build_prompt(self, question: str, options: list[str]) -> str:
        opts = "\n".join(options)
        return MCQ_PROMPT_TEMPLATE.format(question=question, options=opts)

    def answer_mcq(self, question_id: str, question: str, options: list[str],
                   frames: list[Image.Image], max_new_tokens: int = 32,
                   context_text: str | None = None, temperature: float | None = None) -> MCQResult:
        prompt = self._build_prompt(question, options)
        if context_text:
            prompt = f"Context:\n{context_text}\n\n{prompt}"
        # Qwen3-VL chat 模板：一条 user 消息，多张图 + 文本
        content: list[dict[str, Any]] = []
        for img in frames:
            content.append({"type": "image", "image": img})
        content.append({"type": "text", "text": prompt})
        messages = [{"role": "user", "content": content}]

        text = self.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.processor(text=[text], images=[frames], return_tensors="pt")
        inputs = {k: v.to(self.model.device) for k, v in inputs.items()}

        gen_kwargs = {"max_new_tokens": max_new_tokens, "do_sample": temperature is not None}
        if temperature is not None:
            gen_kwargs["temperature"] = temperature
        with torch.inference_mode():
            out = self.model.generate(**inputs, **gen_kwargs)

        # 去掉 prompt 部分，只取生成 token
        gen_ids = out[:, inputs["input_ids"].shape[1]:]
        raw = self.processor.batch_decode(gen_ids, skip_special_tokens=True)[0].strip()
        pred = self._parse_letter(raw)
        return MCQResult(question_id=question_id, pred=pred, raw=raw,
                         tokens=gen_ids.shape[1], ok=True)

    @staticmethod
    def _parse_letter(text: str) -> str:
        m = re.search(r"\b([A-D])\b", text.upper())
        return m.group(1) if m else ""

    def answer_mcq_text(self, question_id: str, question: str, options: list[str],
                        context_text: str, max_new_tokens: int = 32) -> MCQResult:
        """文本上下文的 MCQ 答题（无图像），用于 I05 的「字幕粗答」臂。"""
        prompt = self._build_prompt(question, options)
        full = f"Context:\n{context_text}\n\n{prompt}"
        messages = [{"role": "user", "content": [{"type": "text", "text": full}]}]
        text = self.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.processor(text=[text], return_tensors="pt")
        inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
        with torch.inference_mode():
            out = self.model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        gen_ids = out[:, inputs["input_ids"].shape[1]:]
        raw = self.processor.batch_decode(gen_ids, skip_special_tokens=True)[0].strip()
        pred = self._parse_letter(raw)
        return MCQResult(question_id=question_id, pred=pred, raw=raw, tokens=gen_ids.shape[1], ok=True)
