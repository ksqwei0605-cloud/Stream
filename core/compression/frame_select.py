"""帧级选择策略（H001 V1 退化版）。

科学问题：固定帧预算 K 下，预算该给「变化 / 均匀 / 最近 / 随机」哪一类？
这是 I01 §3.4 的「帧级退化」路径；patch 级 token 选择留待 V2（需 hook 视觉塔）。
"""
from __future__ import annotations

import random

import numpy as np
from PIL import Image


def to_small_gray(img: Image.Image, size: int = 64) -> np.ndarray:
    """下采样到小尺寸灰度图，用于快速差异计算。"""
    return np.asarray(img.convert("L").resize((size, size), Image.BILINEAR), dtype=np.float32)


def diff_scores(frames: list[Image.Image]) -> list[float]:
    """相邻帧差异分数（temporal novelty）。帧 i 的分数 = |frame_i - frame_{i-1}| 均值。"""
    g = [to_small_gray(f) for f in frames]
    scores = [0.0] * len(g)
    for i in range(1, len(g)):
        scores[i] = float(np.abs(g[i] - g[i - 1]).mean())
    return scores


def _by_index(frames, idx):
    return [frames[i] for i in sorted(idx)]


def select_uniform(frames: list[Image.Image], k: int) -> list[Image.Image]:
    """均匀采样 k 帧。"""
    if k >= len(frames):
        return list(frames)
    idx = np.linspace(0, len(frames) - 1, k).astype(int)
    return _by_index(frames, idx)


def select_recent(frames: list[Image.Image], k: int) -> list[Image.Image]:
    """取最近 k 帧。"""
    return list(frames[-k:]) if k < len(frames) else list(frames)


def select_diff(frames: list[Image.Image], k: int) -> list[Image.Image]:
    """取相邻差异最大的 k 帧（时间新颖度优先）。"""
    if k >= len(frames):
        return list(frames)
    scores = diff_scores(frames)
    idx = sorted(range(len(frames)), key=lambda i: -scores[i])[:k]
    return _by_index(frames, idx)


def select_random(frames: list[Image.Image], k: int, seed: int = 0) -> list[Image.Image]:
    """随机 k 帧。"""
    if k >= len(frames):
        return list(frames)
    rng = random.Random(seed)
    return _by_index(frames, rng.sample(range(len(frames)), k))


STRATEGIES = {
    "uniform": select_uniform,
    "recent": select_recent,
    "diff": select_diff,
    "random": select_random,
}
