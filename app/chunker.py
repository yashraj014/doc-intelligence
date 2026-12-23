DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " "]


def pack(pieces: list[str], joiner: str, max_size: int) -> list[str]:
    """Combine neighboring pieces without going over max_size."""
    chunks: list[str] = []
    current = ""

    for piece in pieces:
        if not piece:
            continue
        candidate = f"{current}{joiner}{piece}" if current else piece
        if len(candidate) <= max_size:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = piece

    if current:
        chunks.append(current)

    return chunks


def split_text(text: str, max_size: int, separators: list[str]) -> list[str]:
    if len(text) <= max_size:
        return [text]

    if not separators:
        return [text[i : i + max_size] for i in range(0, len(text), max_size)]

    sep = separators[0]
    rest = separators[1:]

    output: list[str] = []
    small_parts: list[str] = []

    for part in text.split(sep):
        if len(part) <= max_size:
            small_parts.append(part)
        else:
            if small_parts:
                output.extend(pack(small_parts, sep, max_size))
                small_parts = []
            output.extend(split_text(part, max_size, rest))

    if small_parts:
        output.extend(pack(small_parts, sep, max_size))

    return output


def chunk_pages(pages: list[dict], max_size: int = 1000) -> list[dict]:
    """Chunk each page separately so page numbers stay accurate."""
    results: list[dict] = []
    for page in pages:
        chunks = split_text(page["text"], max_size, DEFAULT_SEPARATORS)
        for index, chunk in enumerate(chunks):
            results.append({
                "page": page["page"],
                "chunk_index": index,
                "text": chunk,
            })
    return results