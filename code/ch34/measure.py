"""First word, first complete sentence and whole answer, in seconds.

Environment: OPENAI_API_KEY, MODEL, optionally OPENAI_BASE_URL
"""

import os
import re
import time
from pathlib import Path

import openai

RULES = Path("rules.txt").read_text("utf-8")
QUESTIONS = [
    "Do you deliver on Friday?",
    "What happens if the receiver refuses the parcel?",
    "৩ কেজির একটা parcel Khulna পাঠাতে কত লাগবে?",
    "Explain step by step how I open a merchant account and send my first COD parcel.",
    "bhanga parcel peyechi, ekhon ki korbo?",
]
client = openai.OpenAI(timeout=120, max_retries=0)
print(f"{'word':>6}{'sentence':>10}{'all':>7}{'letters':>9}  question")
for question in QUESTIONS:
    started, text, first, sentence = time.monotonic(), "", 0.0, 0.0
    stream = client.chat.completions.create(
        model=os.environ["MODEL"],
        messages=[
            {"role": "system", "content": RULES},
            {"role": "user", "content": question},
        ],
        stream=True,
    )
    for chunk in stream:
        text += (chunk.choices[0].delta.content or "") if chunk.choices else ""
        passed = time.monotonic() - started
        first = first or (passed if text else 0.0)
        sentence = sentence or (passed if re.search(r"[.!?।]\s", text) else 0.0)
    total = time.monotonic() - started
    sentence = sentence or total  # an answer of one sentence
    print(f"{first:>6.1f}{sentence:>10.1f}{total:>7.1f}{len(text):>9}  {question}")
