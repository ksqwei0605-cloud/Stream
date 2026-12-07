"""语义重要度帧选择（H001 语义臂，query-independent）。

用 Qwen3-VL-Embedding-2B 把每帧编码，与固定通用问题库算 max cosine 相似度，取 top-K。
固定问题库来自 I01 §3.2（沿用 P006 通用问题思路），不使用实际查询，保证 query-independent。
"""
from __future__ import annotations

import numpy as np
from PIL import Image

# 覆盖主要题型的通用问题库（对象/动作/人/文字/计数/空间/属性/事件）
FIXED_QUESTIONS = [
    "What objects are visible in the scene?",
    "What actions or events are happening?",
    "What are the people doing?",
    "Read any text shown on screen.",
    "Count how many people or objects are present.",
    "Describe the spatial relationship between objects.",
    "What attributes do the objects or people have?",
    "What is the overall context or setting of the scene?",
]


class SemanticSelector:
    """加载 embedding 模型，对帧打分（与固定问题库的 max 相似度），取 top-K。"""

    def __init__(self, model_path: str, device: str = "cuda"):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_path, trust_remote_code=True, device=device)
        self.q_emb = self.model.encode(FIXED_QUESTIONS, normalize_embeddings=True)

    def scores(self, frames: list[Image.Image]) -> list[float]:
        if not frames:
            return []
        f_emb = self.model.encode(frames, normalize_embeddings=True)
        sim = f_emb @ self.q_emb.T  # (n_frames, n_questions)
        return sim.max(axis=1).tolist()

    def select(self, frames: list[Image.Image], k: int) -> list[Image.Image]:
        if k >= len(frames):
            return list(frames)
        s = self.scores(frames)
        idx = sorted(range(len(frames)), key=lambda i: -s[i])[:k]
        return [frames[i] for i in sorted(idx)]
