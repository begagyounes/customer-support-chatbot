import sys, os
sys.path.insert(0, os.getcwd())
from src.retrieval.search import search
q = "Which credit cards can I use to pay on the ITA Airways website?"
hits = search(q, k=5)
for i, h in enumerate(hits, 1):
    t = h["text"]
    print(f"--- rank {i} | score {h['score']:.3f} | {len(t)} chars | contains UATP: {'UATP' in t} | contains Mastercard: {'Mastercard' in t}")
    print(t[:350].replace("\n", " "))
    print()