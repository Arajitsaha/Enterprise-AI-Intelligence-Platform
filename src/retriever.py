from src.vector_store import search_chunks

def retrieve_context(question: str, top_k: int = 4, user_id: str | None = None) -> list[dict]:
    return search_chunks(question, top_k=top_k, user_id=user_id)
