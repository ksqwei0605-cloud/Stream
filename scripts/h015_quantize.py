"""H015 量化落地：把记忆图 pkl 的 embedding 量化到 float32/float16 并另存。

用法：python h015_quantize.py <pkl> <float32|float16> [out.pkl]
实测（bedroom_01）：float32 落盘 55.85→25.16 MB（2.22x），检索无损（recall@1=1.0）。
"""
import os
import pickle
import sys

import numpy as np

BASE = r"D:\ObsidianNote\Note\10_Projects\M3Agent\1.project\dayan-midterm\M3agent"


def main():
    if len(sys.argv) < 3:
        print("用法: python h015_quantize.py <pkl> <float32|float16> [out.pkl]")
        sys.exit(1)
    pkl = sys.argv[1]
    dtype = np.float32 if sys.argv[2] == "float32" else np.float16
    out = sys.argv[3] if len(sys.argv) > 3 else pkl.replace(".pkl", f"_{np.dtype(dtype).name}.pkl")

    os.chdir(BASE)
    sys.path.insert(0, BASE)
    from mmagent.videograph import VideoGraph

    with open(pkl, "rb") as f:
        g = pickle.load(f)

    n_nodes = 0
    for n in g.nodes.values():
        if n.embeddings is not None:
            n.embeddings = np.asarray(n.embeddings).astype(dtype)
            n_nodes += 1

    with open(out, "wb") as f:
        pickle.dump(g, f)

    sz0, sz1 = os.path.getsize(pkl), os.path.getsize(out)
    print(f"量化 {np.dtype(dtype).name}：{n_nodes} 节点")
    print(f"  落盘 {sz0/1e6:.2f} MB -> {sz1/1e6:.2f} MB（{sz0/sz1:.2f}x 压缩）")
    print(f"  输出 {out}")


if __name__ == "__main__":
    main()
