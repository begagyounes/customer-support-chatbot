"""Baseline 1: BM25 keyword retrieval instead of bge-m3 (retrieval metrics only, instant)."""
import csv, json, re
from rank_bm25 import BM25Okapi
chunks = [json.loads(l) for l in open("data/processed/chunks.jsonl", encoding="utf-8")]
def fname(c):
    return (c.get("metadata") or {}).get("file") or c.get("file", "")
tok = lambda t: re.findall(r"\w+", t.lower())
bm = BM25Okapi([tok(c["text"]) for c in chunks])
Q = list(csv.DictReader(open("evaluation/test_questions.csv", encoding="utf-8-sig")))
ins = [q for q in Q if q["expected_files"]]
h1 = h5 = 0; mrr = 0.0; per = {}
for q in ins:
    sc = bm.get_scores(tok(q["question"]))
    order = sorted(range(len(sc)), key=lambda i: -sc[i])[:5]
    files = [fname(chunks[i]) for i in order]
    exp = q["expected_files"].split("|")
    pos = [k for k, f in enumerate(files) if f in exp]
    L = per.setdefault(q["language"], [0, 0])
    L[1] += 1
    if pos:
        h5 += 1; mrr += 1 / (pos[0] + 1); L[0] += 1
        if pos[0] == 0: h1 += 1
n = len(ins)
print(f"BM25 on {n} answerable questions: hit@1={h1/n:.2f}  hit@5={h5/n:.2f}  MRR={mrr/n:.2f}")
for k, (a, b) in per.items(): print(f"  {k}: hit@5 = {a}/{b}")