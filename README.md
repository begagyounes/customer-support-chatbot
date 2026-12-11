# Customer Support Chatbot with Knowledge Base (ITA Airways RAG)

Multilingual (EN/FR/AR) retrieval-augmented chatbot for ITA Airways support pages, with source citations and
escalation to a human agent. Final project, LLM course 2026-2027, Ferhat Abbas University Setif 1.
Author: Begag Younes (individual project).

## Pipeline
PDF pages -> cleaning + chunking (232 chunks) -> BGE-M3 embeddings (Ollama) -> Chroma index ->
top-k search -> Qwen3-4B-Instruct (Ollama) with numbered excerpts -> answer with citations,
or escalation (similarity < 0.5, "I do not know" answer, or prompt-injection pattern).

## Requirements
- Python 3.12, Ollama running locally (CPU is enough)
- `ollama pull bge-m3` and `ollama pull qwen3:4b-instruct`
- `pip install -r requirements.txt`

## Run
1. Put the saved ITA pages (PDF) in `data/raw/` (not included: see `docs/sources_map.csv` for titles and URLs).
2. `python scripts/run_ingestion.py`  (clean + chunk -> data/processed/chunks.jsonl)
3. `python scripts/build_index.py`    (embed + build the Chroma index in data/index)
4. `python scripts/ask.py "How heavy can my hand luggage be?"`   (command line)
5. `python src/api/app.py`            (Gradio chat at http://127.0.0.1:7860)

## Evaluation (50 questions in evaluation/test_questions.csv)
- `python scripts/run_eval.py`        (generates answers once, about 50 min on CPU)
- `python scripts/analyze_eval.py`    (retrieval metrics, threshold table)
- `python scripts/analyze_final.py`   (score-only vs all escalation rules)
- `python scripts/baseline_bm25.py`   (baseline 1: BM25 retrieval)
- `python scripts/baseline_norag.py`  (baseline 2: Qwen without retrieval)

## Main results
Retrieval hit@5: 1.00 (BM25: 0.79). In-scope accuracy: 39/40 with RAG vs 17/40 without retrieval.
All 8 questions that must be escalated are escalated. Selected threshold: 0.5.
See the final report for limits (small self-written test set, rules tuned on it).

## Tools used
Parts of the code and the report were written with help from Claude (Anthropic); declared in the report.