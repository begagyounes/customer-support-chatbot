import sys, os
sys.path.insert(0, os.getcwd())
from src.retrieval.search import search
q = "Which credit cards can I use to pay on the ITA Airways website?"
for i, h in enumerate(search(q, k=30), 1):
    if "UATP" in h["text"]:
        print("UATP chunk is at rank", i, "| score", round(h["score"], 3), "| length", len(h["text"]), "chars")
        print(h["text"][:500].replace("\n", " "))
        break
else:
    print("UATP chunk not in top 30")