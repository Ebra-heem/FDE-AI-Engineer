def count_tokens(text: str) -> int:
    """A rough estimate for planning. Chapter 4 shows how to measure the real number."""
    return len(text.encode("utf-8")) // 4 + 1
