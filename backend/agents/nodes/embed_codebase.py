from sentence_transformers import SentenceTransformer
from rag.chunker import chunk_text
from rag.vectorstore import get_or_create_collection, add_chunks

_model = None  # loaded once, reused across calls — loading is slow


def get_model():
    global _model
    if _model is None:
        print("   Loading embedding model (first run may take a moment)...")
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def embed_codebase_node(state: dict) -> dict:
    print("🔻 [3] embed_codebase_node running...")

    files = state.get("files", [])
    if not files:
        print("   No files to embed.")
        state["vectorstore"] = None
        state["chunks_indexed"] = 0
        return state

    try:
        model = get_model()
    except Exception as e:
        # Model failed to load entirely — nothing can be embedded, stop here
        print(f"   ❌ Failed to load embedding model: {e}")
        state["vectorstore"] = None
        state["chunks_indexed"] = 0
        return state

    all_chunks, all_ids, all_metadatas = [], [], []

    for file_path in files:
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except OSError as e:
            print(f"   Skipping unreadable file {file_path}: {e}")
            continue

        chunks = chunk_text(content)
        if not chunks:
            continue  # empty file — nothing to index, not an error

        for i, chunk in enumerate(chunks):
            all_chunks.append(chunk)
            all_ids.append(f"{file_path}::chunk{i}")
            all_metadatas.append({"file_path": file_path, "chunk_index": i})

    if not all_chunks:
        print("   No chunks generated (all files empty or unreadable).")
        state["vectorstore"] = None
        state["chunks_indexed"] = 0
        return state

    embeddings = model.encode(all_chunks).tolist()

    collection_name = state.get("repo_id", "default_repo")
    collection = get_or_create_collection(collection_name)
    add_chunks(collection, all_ids, embeddings, all_chunks, all_metadatas)

    # Store the collection NAME, not the object itself — state gets passed
    # around and potentially serialized; a live DB connection object doesn't
    # survive that cleanly. Any later node can reconnect using this name.
    state["vectorstore"] = collection_name
    state["chunks_indexed"] = len(all_chunks)

    print(f"   ✅ Indexed {len(all_chunks)} chunk(s) from {len(files)} file(s).")
    return state