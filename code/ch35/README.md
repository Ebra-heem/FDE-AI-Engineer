# অধ্যায় ৩৫: Observability

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- প্রতিটা request-এর প্রতিটা ধাপ এক line করে লিখে রাখতে পারবেন।
- একটা ভুল answer-এর trace শেষ দিক থেকে পড়ে আসল কারণ বের করতে পারবেন।
- `jq` দিয়ে দুই মিনিটে log থেকে answer বের করতে পারবেন।
- প্রশ্ন আর answer-এর লেখা রাখবেন কি না, রাখলে কোথায় আর কতদিন, ঠিক করতে পারবেন।
- একই trace OpenTelemetry-তে পাঠাতে, আর কাজের একটা alert বানাতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`forget.py`](forget.py) | Remove old texts, or every text of the given requests. |
| [`pipeline.py`](pipeline.py) | The courier help desk of chapter 33, with a trace of every step. |
| [`report.py`](report.py) | One day in numbers, and a warning when a number is strange. |
| [`telemetry.py`](telemetry.py) | Send the spans of tracing.py to a collector. |
| [`test_ch35.py`](test_ch35.py) | Test |
| [`tracing.py`](tracing.py) | One line in a file for every step of a request. |
| [`aliases.json`](aliases.json), [`new_questions.txt`](new_questions.txt), [`questions.txt`](questions.txt), [`requirements.txt`](requirements.txt), [`rules.jsonl`](rules.jsonl) | Data, prompt বা configuration |
| [`results/day1-rules.jsonl`](results/day1-rules.jsonl), [`results/day1-texts.jsonl`](results/day1-texts.jsonl), [`results/day1.jsonl`](results/day1.jsonl), [`results/day2-texts.jsonl`](results/day2-texts.jsonl), [`results/day2.jsonl`](results/day2.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch35
python -m pip install -r requirements.txt
python -m pytest -q
export OPENAI_API_KEY=... MODEL=...
python pipeline.py "question"            # writes trace.jsonl
```

```bash
python report.py results/day2.jsonl
```

## শুধু test

```bash
python run_tests.py ch35        # repo-র মূল folder থেকে
```
