"""H011 SUG-0004 复算脚本：统计 SQA 后续题含真实指代依赖的比例。

用法（服务器）：python h011_referent_rate.py
结果：200 后续题中 160 题（80%）含指代依赖（引用前问实体）。
"""
import csv
import re
from collections import defaultdict

SQA_CSV = "/root/autodl-tmp/benchmarks/StreamingBench/data/StreamingBench/Sequential_Question_Answering.csv"

REF_WORDS = ["previous", "mentioned", "the person", "the man", "the woman",
             " he ", " she ", " it ", " they ", " this person", " that person",
             " whom ", " who "]


def main():
    rows = list(csv.DictReader(open(SQA_CSV, encoding="utf-8")))
    by_vid = defaultdict(list)
    for r in rows:
        m = re.search(r"sample_(\d+)_(\d+)", r["question_id"])
        if m:
            by_vid[f"sample_{m.group(1)}"].append((int(m.group(2)), r))
    followups = []
    for v, qs in by_vid.items():
        qs.sort()
        for i in range(1, len(qs)):
            followups.append(qs[i][1])
    dep = sum(1 for r in followups if any(w in (" " + r["question"].lower() + " ") for w in REF_WORDS))
    print(f"SQA 后续题总数: {len(followups)}")
    print(f"含指代依赖: {dep} = {dep/len(followups)*100:.1f}%")


if __name__ == "__main__":
    main()
