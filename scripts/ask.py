import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.generation.answer import answer, THRESHOLD

question = " ".join(sys.argv[1:])
res = answer(question)
print(f"\nQUESTION: {question}\n")
print(res["answer"])
status = "ESCALATED to a human" if res["escalated"] else "answered"
print(f"\nCONFIDENCE (top-1 similarity): {res['confidence']:.3f} | threshold {THRESHOLD} | {status}")
print("\nSOURCES:")
for i, h in enumerate(res["hits"], start=1):
    m = h["metadata"]
    print(f"[{i}] {m['title']} | {m['file']} | {m.get('url') or '(no url)'} | score {h['score']:.3f}")
