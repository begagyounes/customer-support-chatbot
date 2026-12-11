"""Stage 1: run the 50 test questions through the RAG pipeline (resumable).
Saves one JSON line per question in data/eval/results.jsonl.
Generation is forced (threshold=0) so thresholds can be compared later without re-running Qwen."""
import csv, json, os, sys, time
sys.path.insert(0, os.getcwd())
from src.generation.answer import answer

Q = list(csv.DictReader(open("evaluation/test_questions.csv", encoding="utf-8-sig")))
os.makedirs("data/eval", exist_ok=True)
OUT = "data/eval/results.jsonl"
done = set()
if os.path.exists(OUT):
    done = {json.loads(l)["id"] for l in open(OUT, encoding="utf-8")}

for q in Q:
    if q["id"] in done:
        continue
    t = time.time()
    r = answer(q["question"], k=5, threshold=0.0, generate=True)
    row = {
        "id": q["id"],
        "answer": r["answer"],
        "confidence": r["confidence"],
        "hits": [{"file": h["metadata"].get("file", ""), "score": h["score"]} for h in r["hits"]],
        "seconds": round(time.time() - t, 1),
    }
    with open(OUT, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(q["id"], f"conf={row['confidence']:.3f}", f"{row['seconds']}s", flush=True)
print("DONE")