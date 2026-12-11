"""Baseline 2: the same Qwen model with NO retrieval (resumable)."""
import csv, json, os, requests
Q = list(csv.DictReader(open("evaluation/test_questions.csv", encoding="utf-8-sig")))
OUT = "data/eval/baseline_norag.jsonl"
done = {json.loads(l)["id"] for l in open(OUT, encoding="utf-8")} if os.path.exists(OUT) else set()
def anyin(t, spec): return any(k.strip().lower() in t.lower() for k in spec.split("|") if k.strip())
for q in Q:
    if q["id"] in done: continue
    r = requests.post("http://localhost:11434/api/chat", json={
        "model": "qwen3:4b-instruct", "stream": False, "keep_alive": "30m",
        "messages": [{"role": "system", "content": "You are a customer-support assistant for ITA Airways. Reply in the language of the question. Be short."},
                     {"role": "user", "content": q["question"]}],
        "options": {"temperature": 0, "num_ctx": 2048, "num_predict": 150}}, timeout=900)
    a = r.json()["message"]["content"].strip()
    with open(OUT, "a", encoding="utf-8") as f:
        f.write(json.dumps({"id": q["id"], "answer": a}, ensure_ascii=False) + "\n")
    print(q["id"], flush=True)
R = {json.loads(l)["id"]: json.loads(l)["answer"] for l in open(OUT, encoding="utf-8")}
ins = [q for q in Q if q["type"] == "in_scope"]
ok = sum(anyin(R[q["id"]], q["expected_keywords"]) for q in ins)
oos = [q for q in Q if q["expected_escalate"] == "1"]
print(f"NO-RAG accuracy on in-scope: {ok}/{len(ins)} = {ok/len(ins):.2f}")
print(f"NO-RAG escalation on the {len(oos)} questions that should escalate: 0/{len(oos)} (no retrieval, no confidence score)")