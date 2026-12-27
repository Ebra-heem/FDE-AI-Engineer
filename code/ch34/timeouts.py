"""What does timeout=2 really mean? Start slow_model.py first."""

import time

import openai

ASK = [{"role": "user", "content": "How long does delivery take?"}]


def run(label: str, model: str, stream: bool = False, **options) -> None:
    client = openai.OpenAI(
        base_url="http://127.0.0.1:8100/v1", api_key="x", **options
    )
    started, first = time.monotonic(), None
    try:
        reply = client.chat.completions.create(
            model=model, messages=ASK, stream=stream
        )
        for _ in reply if stream else ():
            first = first or time.monotonic() - started
        result = "ok"
    except TimeoutError:
        result = "TimeoutError"
    except openai.APITimeoutError:
        result = "openai.APITimeoutError"
    except Exception as err:
        result = f"{type(err).__module__}.{type(err).__name__}"
    total = time.monotonic() - started
    shown = f"{first:.1f}" if first else "-"
    print(f"{label:34}{shown:>6}{total:>7.1f}  {result}")


if __name__ == "__main__":
    print(f"{'':34}{'first':>6}{'total':>7}  seconds")
    run("good, no streaming", "good")
    run("good, streaming", "good", stream=True)
    run("dead, timeout=2", "dead", timeout=2)
    run("dead, timeout=2, no retries", "dead", timeout=2, max_retries=0)
    run("drips, streaming, timeout=2", "drips", stream=True, timeout=2, max_retries=0)
    run(
        "stalls, streaming, timeout=2",
        "stalls",
        stream=True,
        timeout=2,
        max_retries=0,
    )
