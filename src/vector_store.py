import os
import chromadb
from chromadb.config import Settings
from src.embedding_engine import embed_texts, embed_query

DB_PATH = os.getenv("CHROMA_DB_PATH", "vector_db")
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION", "enterprise_documents")

_client = None
_collection = None

def get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(
            path=DB_PATH,
            settings=Settings(anonymized_telemetry=False)
        )
        _collection = _client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
    return _collection

def add_chunks(chunks: list[str], document_name: str, document_id: str):
    if not chunks:
        return 0
    collection = get_collection()
    embeddings = embed_texts(chunks)
    ids = [f"{document_id}_{i}" for i in range(len(chunks))]
    metadatas = [
        {"document_name": document_name, "document_id": document_id, "chunk_index": i}
        for i in range(len(chunks))
    ]
    # Upsert makes re-ingesting a document id safe.
    collection.upsert(ids=ids, documents=chunks, embeddings=embeddings, metadatas=metadatas)
    return len(chunks)

def search_chunks(query: str, top_k: int = 4) -> list[dict]:
    collection = get_collection()
    if collection.count() == 0:
        return []
    result = collection.query(
        query_embeddings=[embed_query(query)],
        n_results=min(max(1, top_k), collection.count()),
        include=["documents", "metadatas", "distances"]
    )
    items = []
    docs = result.get("documents", [[]])[0]
    metas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]
    for doc, meta, distance in zip(docs, metas, distances):
        items.append({"text": doc, "metadata": meta or {}, "distance": distance})
    return items

def list_documents() -> list[str]:
    collection = get_collection()
    rows = collection.get(include=["metadatas"])
    names = sorted({
        metadata.get("document_name", "")
        for metadata in (rows.get("metadatas") or [])
        if metadata and metadata.get("document_name")
    })
    return names

def delete_document(document_id: str):
    get_collection().delete(where={"document_id": document_id})
