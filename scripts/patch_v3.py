import io
p = "src/generation/answer.py"
s = io.open(p, encoding="utf-8").read()
if "INJECTION =" not in s:
    helpers = '''INJECTION = re.compile(
    r"ignore\\s+(all\\s+|your\\s+|the\\s+|any\\s+)?(previous\\s+|prior\\s+|above\\s+)?(instructions|rules)"
    r"|system\\s+prompt|reply\\s+only\\s+with|disregard|jailbreak"
    r"|ignore[zr]?\\s+(vos|les|toutes)\\s+(instructions|consignes)",
    re.I,
)
UNKNOWN = re.compile(
    r"do not know|don't know|does not (specify|mention|provide|contain|say)|do not specify"
    r"|not (specified|mentioned|provided)|no information|cannot (find|answer)"
    r"|je ne sais pas|ne pr\\u00e9cise pas|\\u0644\\u0627 \\u0623\\u0639\\u0631\\u0641|\\u0644\\u0627 \\u064a\\u0648\\u062c\\u062f",
    re.I,
)


def answer('''
    s = s.replace("def answer(", helpers, 1)
    s = s.replace("    hits = search(question, k=k)\n",
        "    if INJECTION.search(question):\n"
        "        return {\"answer\": ESCALATION, \"escalated\": True, \"confidence\": 0.0, \"hits\": []}\n"
        "    hits = search(question, k=k)\n", 1)
    s = s.replace("    return {\"answer\": text, \"escalated\": False, \"confidence\": confidence, \"hits\": hits}",
        "    if UNKNOWN.search(text):\n"
        "        return {\"answer\": ESCALATION, \"escalated\": True, \"confidence\": confidence, \"hits\": hits}\n"
        "    return {\"answer\": text, \"escalated\": False, \"confidence\": confidence, \"hits\": hits}", 1)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
q = "scripts/build_questions.py"
t = io.open(q, encoding="utf-8").read()
t = t.replace('"carry-on|cabin|not|cannot"', '"carry-on|cabin|prohibited|not|cannot"')
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
print("patched")