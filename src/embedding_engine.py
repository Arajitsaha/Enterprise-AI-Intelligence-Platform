# The model is downloaded from Hugging Face on first use.
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_model = None

def get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer  # heavy import: only when first needed
        _model = SentenceTransformer(MODEL_NAME)
    return _model

def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    vectors = get_model().encode(
        texts, normalize_embeddings=True, show_progress_bar=False
    )
    return vectors.tolist()

def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
