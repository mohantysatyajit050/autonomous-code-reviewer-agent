from rag.vectorstore import get_or_create_collection
from agents.nodes.embed_codebase import get_model  # reuse the same loaded model


def retrieve_related_chunks(collection_name: str, query_text: str, top_k: int = 3) -> list[str]:
    """
    Given a piece of code, finds the most similar chunks already stored
    in the vectorstore — i.e. related code elsewhere in the same repo.

    Returns a list of chunk texts (empty list if nothing found or on failure).
    """
    if not collection_name or not query_text.strip():
        return []

    try:
        model = get_model()
        collection = get_or_create_collection(collection_name)

        query_embedding = model.encode([query_text]).tolist()

        results = collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
        )

        documents = results.get("documents", [[]])[0]
        return documents

    except Exception as e:
        print(f"   Retriever failed (non-fatal, continuing without context): {e}")
        return []