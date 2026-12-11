import csv, json
Q = {r["id"]: r for r in csv.DictReader(open("evaluation/test_questions.csv", encoding="utf-8-sig"))}
R = {}
for l in open("data/eval/results.jsonl", encoding="utf-8"):
    d = json.loads(l); R[d["id"]] = d
ids = ["Q01","Q03","Q08","Q10","Q13","Q17","Q22","Q27","Q28","Q29","Q34","Q36","Q38","Q40"]
with open("check_answers.txt", "w", encoding="utf-8") as f:
    for i in ids:
        f.write(f"=== {i} [{Q[i]['language']}] {Q[i]['question']}\n")
        f.write(f"EXPECTED: {Q[i]['expected_keywords']}   (source: {Q[i]['expected_files']})\n")
        f.write(f"ANSWER:   {R[i]['answer']}\n\n")
print("written check_answers.txt")