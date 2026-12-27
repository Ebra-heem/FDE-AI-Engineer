"""A toy next-token predictor that shows the generation loop of an LLM.

Usage: python3 toy_lm.py
Words play the role of tokens, and counts play the role of learned weights.
"""
import math
import random
from collections import Counter, defaultdict

STOP = "<stop>"
MAX_CONTEXT = 3
CORPUS = (
    "the capital of bangladesh is dhaka",
    "the capital of france is paris",
    "the capital of japan is tokyo",
    "the capital of nepal is kathmandu",
    "the largest city of bangladesh is dhaka",
    "the busiest city of bangladesh is dhaka",
)


def train(sentences):
    """Count which token follows each context of 0 to MAX_CONTEXT tokens."""
    model = defaultdict(Counter)
    for sentence in sentences:
        tokens = sentence.split() + [STOP]
        for i, next_token in enumerate(tokens):
            for size in range(min(i, MAX_CONTEXT) + 1):
                model[tuple(tokens[i - size:i])][next_token] += 1
    return dict(model)


def next_token_probs(model, tokens):
    """Use the longest known context; fall back to shorter ones."""
    for size in range(min(len(tokens), MAX_CONTEXT), -1, -1):
        counts = model.get(tuple(tokens[len(tokens) - size:]))
        if counts:
            total = sum(counts.values())
            return {token: n / total for token, n in counts.items()}
    raise ValueError("the model has not been trained")


def apply_temperature(probs, temperature):
    """Below 1 sharpens the distribution, above 1 flattens it."""
    if temperature <= 0:
        raise ValueError("temperature must be above 0; use greedy decoding for 0")
    logits = {token: math.log(p) / temperature for token, p in probs.items()}
    highest = max(logits.values())
    weights = {token: math.exp(x - highest) for token, x in logits.items()}
    total = sum(weights.values())
    return {token: w / total for token, w in weights.items()}


def apply_top_p(probs, top_p):
    """Keep the smallest set of likely tokens whose total reaches top_p."""
    if not 0 < top_p <= 1:
        raise ValueError("top_p must be above 0 and at most 1")
    kept, running = {}, 0.0
    for token, p in sorted(probs.items(), key=lambda item: -item[1]):
        kept[token] = p
        running += p
        if running >= top_p - 1e-12:
            break
    return {token: p / running for token, p in kept.items()}


def choose(probs, temperature, top_p, rng):
    if temperature == 0:
        return max(probs, key=probs.get)
    probs = apply_top_p(apply_temperature(probs, temperature), top_p)
    return rng.choices(list(probs), weights=list(probs.values()))[0]


def generate(model, prompt, temperature=0, top_p=1.0, max_tokens=10, rng=None):
    """Return (new text, finish reason). The model itself never changes."""
    rng = rng or random.Random()
    tokens, new = prompt.split(), []
    while len(new) < max_tokens:
        token = choose(next_token_probs(model, tokens), temperature, top_p, rng)
        if token == STOP:
            return " ".join(new), "stop"
        tokens.append(token)
        new.append(token)
    return " ".join(new), "length"


def show(probs):
    return ", ".join(f"{token}={p:.2f}" for token, p in probs.items())


def main():
    model = train(CORPUS)

    print("1) Greedy decoding")
    for prompt in ("the capital of france is", "the capital of atlantis is"):
        text, reason = generate(model, prompt)
        print(f"   {prompt} -> {text} [{reason}]")

    print("2) Temperature changes the distribution")
    probs = next_token_probs(model, "the capital of atlantis is".split())
    for temperature in (0.5, 1.0, 2.0):
        print(f"   T={temperature}: {show(apply_temperature(probs, temperature))}")

    print("3) top_p removes the unlikely tail")
    print(f"   top_p=0.6: {show(apply_top_p(probs, 0.6))}")

    print("4) Same prompt, ten samples at T=1.0")
    rng = random.Random(7)
    samples = Counter(
        generate(model, "the capital of atlantis is", temperature=1.0, rng=rng)[0]
        for _ in range(10)
    )
    print(f"   {dict(samples)}")

    print("5) Output cap")
    print(f"   {generate(model, 'the capital', max_tokens=2)}")


if __name__ == "__main__":
    main()
