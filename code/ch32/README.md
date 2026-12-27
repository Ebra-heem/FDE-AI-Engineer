# অধ্যায় ৩২: Hallucination কমানো

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Customer-কে বুঝিয়ে বলতে পারবেন, hallucination কেন শূন্য হয় না, কিন্তু ক্ষতি কেন কমানো যায়।
- Answer-কে direct, inferred আর absent, এই তিন ভাগে ভাগ করতে পারবেন।
- Model নিজের answer নিয়ে যা দাবি করে, code দিয়ে তার অনেকটা মিলিয়ে নিতে পারবেন।
- ফাঁদ-প্রশ্ন বানিয়ে abstain rate মাপতে পারবেন।
- “ভুল answer” আর “অকারণ না”, এই দুইয়ের দরদাম customer-এর সামনে সংখ্যায় রাখতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`assistant.py`](assistant.py) | Front desk that may say "I do not know". Usage: python assistant.py "question" |
| [`measure.py`](measure.py) | Ask every question in three ways and keep the raw replies. |
| [`model.py`](model.py) | One small function between our code and the model. |
| [`score.py`](score.py) | Count what visitors would have seen. |
| [`support.py`](support.py) | Check what the model claims about its own answer, then choose what to show. |
| [`test_ch32.py`](test_ch32.py) | Test |
| [`log.sql`](log.sql), [`new_questions.jsonl`](new_questions.jsonl), [`passages.json`](passages.json), [`questions.jsonl`](questions.jsonl), [`requirements.txt`](requirements.txt), [`verdicts.json`](verdicts.json), [`weekly.sql`](weekly.sql) | Data, prompt বা configuration |
| [`results/claims.jsonl`](results/claims.jsonl), [`results/first.jsonl`](results/first.jsonl), [`results/memory.jsonl`](results/memory.jsonl), [`results/new.jsonl`](results/new.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch32
python -m pip install -r requirements.txt
python -m pytest -q                      # no model needed
python score.py                          # no model needed
export OPENAI_API_KEY=... MODEL=...
python assistant.py "MRI korte koto taka lage?"
```

```bash
python measure.py questions.jsonl results/first.jsonl
python measure.py new_questions.jsonl results/new.jsonl
python score.py
```

## শুধু test

```bash
python run_tests.py ch32        # repo-র মূল folder থেকে
```
