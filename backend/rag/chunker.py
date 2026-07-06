def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """
    Splits text into overlapping chunks of roughly `chunk_size` characters.

    Overlap exists so that context isn't lost at chunk boundaries — e.g. a
    function definition that starts near the end of one chunk still has
    some of its body visible in the next chunk.
    """
    if not text or not text.strip():
        return []

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap  # step back by `overlap` so chunks share some text

    return chunks