import requests

OLLAMA_URL = "http://localhost:11434"
MODEL = "bge-m3"


def embed(texts, batch_size=16):
    """Return one embedding vector (list of floats) per input text."""
    vectors = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        r = requests.post(
            f"{OLLAMA_URL}/api/embed",
            json={"model": MODEL, "input": batch},
            timeout=600,
        )
        r.raise_for_status()
        vectors.extend(r.json()["embeddings"])
        print(f"  embedded {min(i + batch_size, len(texts))}/{len(texts)}")
    return vectors
