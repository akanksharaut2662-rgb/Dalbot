# data_collector/file_processing/chunker.py
DEFAULT_CHUNK_SIZE = 500


def chunk_text(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE):
    words = text.split()
    chunks = []
    for i in range(0, len(words), chunk_size):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
    return chunks


def token_count(text: str) -> int:
    return len(text.split())
