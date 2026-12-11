import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import gradio as gr

from src.generation.answer import THRESHOLD, answer

LOG = Path("data/logs/queries.jsonl")


def log_query(question, res):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "question": question,
        "confidence": round(res["confidence"], 3),
        "escalated": res["escalated"],
    }
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def respond(message, history):
    res = answer(message)
    log_query(message, res)
    text = res["answer"]
    if res["escalated"]:
        text += f"\n\n*Case summary for the agent:* the customer asked: \"{message}\""
    else:
        seen, lines = set(), []
        for i, h in enumerate(res["hits"], start=1):
            m = h["metadata"]
            if m["file"] in seen:
                continue
            seen.add(m["file"])
            label = f"[{m['title']}]({m['url']})" if m.get("url") else m["title"]
            lines.append(f"- [{i}] {label}")
        text += "\n\n**Sources:**\n" + "\n".join(lines)
    text += f"\n\n*Confidence: {res['confidence']:.2f} (threshold {THRESHOLD})*"
    return text


demo = gr.ChatInterface(
    respond,
    title="ITA Airways Support Assistant (RAG)",
    description="Ask in English, French or Arabic. Answers come only from ITA Airways pages; low-confidence questions are escalated to a human. You are chatting with an automated AI assistant, not a person; the official ITA Airways pages and conditions of carriage prevail.",
)

if __name__ == "__main__":
    demo.launch()
