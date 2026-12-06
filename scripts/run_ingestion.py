import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingestion.chunker import chunk_documents
from src.ingestion.loader import load_documents

RAW = Path("data/raw")
OUT = Path("data/processed/chunks.jsonl")
TAGS = re.compile(r"</?(u|b|i|em|strong|span|mark)>", re.I)


def main():
    docs = load_documents(RAW)
    if not docs:
        sys.exit("No usable documents found in data/raw")
    chunks = chunk_documents(docs, max_chars=1200, overlap=200)
    for c in chunks:
        c["text"] = TAGS.sub("", c["text"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    lengths = [len(c["text"]) for c in chunks]
    langs = Counter(c["metadata"]["language"] for c in chunks)
    print(f"Documents: {len(docs)}")
    print(f"Chunks:    {len(chunks)}")
    print(f"Length:    min {min(lengths)}, avg {sum(lengths)//len(lengths)}, max {max(lengths)} chars")
    print(f"Languages: {dict(langs)}")
    print(f"Saved to:  {OUT}")


if __name__ == "__main__":
    main()
