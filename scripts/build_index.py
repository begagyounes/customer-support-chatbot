import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import chromadb
from src.retrieval.embedder import embed

CHUNKS = Path("data/processed/chunks.jsonl")
INDEX_DIR = "data/index"
COLLECTION = "ita_support"


def main():
    with CHUNKS.open(encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]
    print(f"{len(chunks)} chunks to embed")

    t0 = time.time()
    vectors = embed([c["text"] for c in chunks])

    client = chromadb.PersistentClient(path=INDEX_DIR)
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    col = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})
    col.add(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        embeddings=vectors,
        metadatas=[c["metadata"] for c in chunks],
    )
    print(f"Indexed {col.count()} chunks in {time.time() - t0:.0f}s -> {INDEX_DIR}")


if __name__ == "__main__":
    main()
