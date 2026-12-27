# অধ্যায় ৩৩: খরচ নিয়ন্ত্রণ

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Provider-এর limit আর আপনার budget কেন এক জিনিস না, বুঝিয়ে বলতে পারবেন।
- একসঙ্গে অনেক worker চললেও ভাঙে না, Redis দিয়ে এমন একটা daily limit বানাতে পারবেন।
- Router বসানোর আগে হিসাব করে বলতে পারবেন, লাভ হবে কি না।
- Cache-এর key-তে কী কী থাকতে হবে, আর কোন answer কখনো cache করা যাবে না, ঠিক করতে পারবেন।
- Prompt-এর ক্রম বদলে input-এর খরচ কমাতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`budget.py`](budget.py) | A daily spending limit that many workers share. |
| [`cache.py`](cache.py) | Keep an answer and give it again, but only to someone who may see it. |
| [`desk.py`](desk.py) | Courier help desk with a budget, a router and a cache. |
| [`model.py`](model.py) | One call to the model, with the token counts that the bill is made from. |
| [`money.py`](money.py) | Prices in, whole micro-dollars out. |
| [`prefix.py`](prefix.py) | The same words, rules first or question first. |
| [`race.py`](race.py) | 40 workers, one small budget. |
| [`router.py`](router.py) | Small model or large model? A short question to the small one decides. |
| [`run_router.py`](run_router.py) | Try the router on labelled questions. |
| [`savings.py`](savings.py) | Does a router pay for itself? Usage: python savings.py SHARE_SENT_TO_SMALL |
| [`similar.py`](similar.py) | Would "similar enough" be safe as a cache key? Uses embedder.py from chapter 14. |
| [`test_ch33.py`](test_ch33.py) | Test |
| [`compose.yaml`](compose.yaml), [`pairs.jsonl`](pairs.jsonl), [`prices.json`](prices.json), [`requirements.txt`](requirements.txt), [`route.jsonl`](route.jsonl), [`rules.txt`](rules.txt) | Data, prompt বা configuration |
| [`results/prefix.txt`](results/prefix.txt), [`results/race.txt`](results/race.txt), [`results/router.txt`](results/router.txt), [`results/similar.txt`](results/similar.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch33
docker compose up -d                     # Redis 8
python -m pip install -r requirements.txt
python -m pytest -q                      # Redis yes, model no
python race.py
export OPENAI_API_KEY=... SMALL_MODEL=... LARGE_MODEL=...
python desk.py "Do you deliver on Friday?"
```

```bash
python savings.py 0.57
```

## শুধু test

```bash
python run_tests.py ch33        # repo-র মূল folder থেকে
```
