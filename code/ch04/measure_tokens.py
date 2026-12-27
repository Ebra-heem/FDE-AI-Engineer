"""Compare token counts of the same meaning in English and Bangla.

Usage: python measure_tokens.py samples.json [encoding ...]
Needs: tiktoken. The first run downloads each encoding file.
"""
import json
import sys
from pathlib import Path

import tiktoken

DEFAULT_ENCODINGS = ["cl100k_base", "o200k_base"]


def count(encoding, text):
    # Treat text such as "<|endoftext|>" as plain text, not as a special token
    return len(encoding.encode(text, disallowed_special=()))


def totals(encoding, samples, language):
    texts = [sample[language] for sample in samples]
    characters = sum(len(text) for text in texts)
    return characters, sum(count(encoding, text) for text in texts)


def main(argv):
    if len(argv) < 2:
        print("Usage: python measure_tokens.py <samples.json> [encoding ...]",
              file=sys.stderr)
        return 2
    samples = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    print(f"{'encoding':<12} {'lang':<5} {'chars':>5} {'chars/4':>8} "
          f"{'tokens':>7} {'chars/token':>12}")
    for name in argv[2:] or DEFAULT_ENCODINGS:
        encoding = tiktoken.get_encoding(name)
        result = {}
        for language in ("en", "bn"):
            characters, tokens = totals(encoding, samples, language)
            result[language] = tokens
            print(f"{name:<12} {language:<5} {characters:>5} "
                  f"{characters / 4:>8.0f} {tokens:>7} {characters / tokens:>12.2f}")
        print(f"{name:<12} Bangla/English token ratio: "
              f"{result['bn'] / result['en']:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
