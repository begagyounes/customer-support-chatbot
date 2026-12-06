import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.retrieval.search import search

question = " ".join(sys.argv[1:])
print(f"\nQUESTION: {question}\n")
for i, r in enumerate(search(question, k=5), start=1):
    m = r["metadata"]
    preview = r["text"].replace("\n", " ")[:220]
    print(f"{i}. score {r['score']:.3f} | {m['file']} | {m['section']}")
    print(f"   {preview}...\n")
