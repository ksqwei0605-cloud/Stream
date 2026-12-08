"""H015 向量侧记忆压缩：分析 M3-Agent 记忆图的向量可压缩性。

结论（bedroom_01）：3072 维文本向量 PCA→512 维保留 96.4% 方差、256 维 90.3%、1024 维 99.4%。
即 6-12 倍压缩仅损失 4-10% 方差。另发现 voice/img 节点向量维度不一致（数据质量问题）。
"""
import os
import pickle
import sys
from collections import defaultdict

import numpy as np

BASE = r"D:\ObsidianNote\Note\10_Projects\M3Agent\1.project\dayan-midterm\M3agent"
PKL = os.path.join(BASE, "data", "memory_graphs", "robot_fixed", "bedroom_01.pkl")


def main():
    os.chdir(BASE)
    sys.path.insert(0, BASE)
    from mmagent.videograph import VideoGraph

    with open(PKL, "rb") as f:
        g = pickle.load(f)

    groups = defaultdict(list)
    for n in g.nodes.values():
        if n.embeddings is not None:
            a = np.asarray(n.embeddings).reshape(-1)
            if a.size > 0:
                groups[(n.type, a.shape[0])].append(a)

    print("=== 向量分组 (type, dim) -> 数量 ===")
    for (t, d), arrs in sorted(groups.items()):
        print(f"  {t:10s} dim={d:5d} 数量={len(arrs):5d}")

    main = [a for (t, d), arrs in groups.items() for a in arrs if d == 3072]
    X = np.stack(main)
    print(f"\n=== 3072 维文本向量 {X.shape} ({X.nbytes/1e6:.2f} MB) ===")
    Xc = X - X.mean(0, keepdims=True)
    _, S, _ = np.linalg.svd(Xc, full_matrices=False)
    cum = np.cumsum(S ** 2) / np.sum(S ** 2)
    for d in [64, 128, 256, 512, 1024, 1536]:
        print(f"  PCA→{d}维 保留方差 {cum[d-1]*100:.2f}%")


if __name__ == "__main__":
    main()
