import chromadb

_client = None  # module-level singleton, so we don't reconnect on every call


def get_client():
    global _client
    if _client is None:
        _client = chromadb.Client()
    return _client


def get_or_create_collection(collection_name: str):
    """
    A 'collection' in ChromaDB is like a table — one per repo scan,
    named after repo_id, so different repos don't mix their chunks together.
    """
    client = get_client()
    return client.get_or_create_collection(collection_name)


def add_chunks(collection, ids, embeddings, documents, metadatas):
    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas,
    )