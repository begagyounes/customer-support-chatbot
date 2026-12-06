import chromadb

from src.retrieval.embedder import embed

_client = chromadb.PersistentClient(path="data/index")
_col = _client.get_collection("ita_support")


def search(query, k=5):
    """Return the k chunks closest in meaning to the query."""
    qv = embed([query])[0]
    res = _col.query(query_embeddings=[qv], n_results=k)
    results = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        results.append({"text": doc, "metadata": meta, "score": 1 - dist})
    return results
