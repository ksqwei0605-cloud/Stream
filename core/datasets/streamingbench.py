"""StreamingBench 数据加载器（H001 主数据：Real-Time Visual Understanding）。

提供：读 CSV → 映射 video 路径 → 按查询时刻 t_q 抽取前缀帧 [0, t_q]。
前缀因果：只抽取 [0, t_q] 内的帧，未来帧不可见。
"""
from __future__ import annotations

import csv
import os
import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

# 服务器上的基准根目录（可被环境变量覆盖）
BENCHMARK_ROOT = os.environ.get("STREAMINGBENCH_ROOT", "/root/autodl-tmp/benchmarks/StreamingBench")
REAL_TIME_CSV = os.path.join(BENCHMARK_ROOT, "data", "StreamingBench", "Real_Time_Visual_Understanding.csv")
VIDEO_ROOT_REAL = os.path.join(BENCHMARK_ROOT, "videos", "real")

_SAMPLE_RE = re.compile(r"sample_(\d+)")


def parse_question_id(question_id: str) -> str:
    """从 question_id 抽取 sample id。例 'Real-Time Visual Understanding_sample_1_1' -> 'sample_1'。"""
    m = _SAMPLE_RE.search(question_id)
    if not m:
        raise ValueError(f"无法从 question_id 解析 sample: {question_id!r}")
    return f"sample_{m.group(1)}"


def video_path_for(question_id: str, video_root: str = VIDEO_ROOT_REAL) -> str:
    """question_id -> video.mp4 路径。"""
    return os.path.join(video_root, parse_question_id(question_id), "video.mp4")


def parse_timestamp(ts: str) -> float:
    """'00:00:04' -> 4.0 秒。支持 'HH:MM:SS' 与 'MM:SS'。"""
    parts = [float(x) for x in ts.strip().split(":")]
    if len(parts) == 3:
        h, m, s = parts
        return h * 3600 + m * 60 + s
    if len(parts) == 2:
        m, s = parts
        return m * 60 + s
    return parts[0]


def parse_options(options: str) -> list[str]:
    """'[\"A. x\", \"B. y\"]' -> ['A. x', 'B. y']。兼容单引号/双引号。"""
    import ast
    return ast.literal_eval(options)


def load_questions(csv_path: str = REAL_TIME_CSV) -> list[dict]:
    """读 Real_Time_Visual_Understanding.csv，返回 question 字典列表。"""
    rows = []
    with open(csv_path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["time_seconds"] = parse_timestamp(r["time_stamp"])
            r["options_list"] = parse_options(r["options"])
            r["video_path"] = video_path_for(r["question_id"])
            rows.append(r)
    return rows


def extract_prefix_frames(video_path: str, t_q: float, num_frames: int) -> list[Image.Image]:
    """抽取 [0, t_q] 前缀内均匀分布的 num_frames 帧（PIL 图像列表）。

    用 ffmpeg 按 fps = num_frames / t_q 抽样到临时目录，再读入 PIL。
    若 t_q 过小（<=0），返回空列表。
    """
    if t_q <= 0 or num_frames <= 0:
        return []
    if not os.path.exists(video_path):
        raise FileNotFoundError(video_path)

    fps = num_frames / t_q
    with tempfile.TemporaryDirectory() as tmpdir:
        pattern = os.path.join(tmpdir, "frame_%04d.jpg")
        cmd = [
            "ffmpeg", "-loglevel", "error", "-y",
            "-t", f"{t_q:.3f}",
            "-i", video_path,
            "-vf", f"fps={fps:.4f}",
            pattern,
        ]
        subprocess.run(cmd, check=True)
        frames = []
        for p in sorted(Path(tmpdir).glob("frame_*.jpg")):
            frames.append(Image.open(p).convert("RGB"))
        # 精确控制数量：ffmpeg fps 可能多/少 1 帧
        frames = frames[:num_frames]
        # 返回已加载到内存的副本（临时目录即将被清理）
        return [f.copy() for f in frames]
