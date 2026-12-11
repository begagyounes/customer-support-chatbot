# Customer Support Chatbot with Knowledge Base (ITA Airways RAG)

Multilingual (EN/FR/AR) retrieval-augmented chatbot for ITA Airways support pages, with source
citations and escalation to a human agent.

Project 8, LLM course, Ferhat Abbas University Setif 1.
Author: Begag Younes (student ID 212235467110), individual project.
Supervisor: Prof. Abdelouahab Moussaoui.

## Pipeline
Saved ITA pages (PDF) -> cleaning + chunking (232 chunks) -> BGE-M3 embeddings (Ollama) -> Chroma index
-> top-k search -> Qwen3-4B-Instruct (Ollama, temperature 0) with numbered excerpts
-> answer with citations, or escalation to a human agent when:
1. the best similarity score is below the threshold (0.5),
2. the model answers "I do not know", or
3. a prompt-injection pattern is detected.

## Requirements
- Python 3.12
- Ollama running locally (CPU is enough)
- `ollama pull bge-m3`
- `ollama pull qwen3:4b-instruct`
- `pip install -r requirements.txt`

## Setup and run
1. Put the saved ITA pages (PDF) in `data/raw/` (not included, copyrighted; titles and URLs in `docs/sources_map.csv`).
2. `python scripts/run_ingestion.py`  (clean + chunk -> `data/processed/chunks.jsonl`)
3. `python scripts/build_index.py`    (embed + build the Chroma index in `data/index`)
4. `python -m src.api.app`            (Gradio chat at http://127.0.0.1:7860)

Command-line alternative: `python scripts/ask.py "How heavy can my hand luggage be?"`

## Evaluation (50 questions in `evaluation/test_questions.csv`)
- `python scripts/run_eval.py`        (generates answers once; slow on CPU)
- `python scripts/analyze_final.py`   (score-only vs all escalation rules)
- `python scripts/baseline_bm25.py`   (baseline 1: BM25 retrieval)
- `python scripts/baseline_norag.py`  (baseline 2: Qwen without retrieval)

(`scripts/analyze_eval.py` gives the retrieval metrics and the threshold table.)

## Main results
- Retrieval: hit@5 = 1.00 (BM25 baseline: 0.79).
- In-scope answer accuracy: 39/40 with RAG vs 17/40 without retrieval.
- Escalation: 8/8 questions that must be escalated are escalated.
- Selected similarity threshold: 0.5.

## Limits
Small self-written test set (50 questions), escalation rules tuned on the same set, partial answers in
Arabic, knowledge base limited to 15 saved pages. See the final report for details.

## Tools Used
Claude and Claude Code (Anthropic) assisted with code and report writing (declared AI use);
Qwen3-4B-Instruct (generation) and BGE-M3 (embeddings), both run locally through Ollama.
