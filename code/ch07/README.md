# অধ্যায় ৭: Model নির্বাচন

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- কাজের ধরন দেখে model-এর চাহিদা লিখতে পারবেন।
- মান, latency ও খরচের আপস গ্রাহককে বোঝাতে পারবেন।
- একই ২০টি উদাহরণে দুই model তুলনা করতে পারবেন।
- অল্প নমুনার ফল কতটা অনিশ্চিত, তা সংখ্যায় দেখাতে পারবেন।
- বাংলা ও Banglish-এ model যাচাই করতে পারবেন।
- Hosted ও open-weight model-এর মধ্যে যুক্তিসহ বাছতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`compare_models.py`](compare_models.py) | Run the same labelled examples on several models and compare them. |
| [`mock_models.py`](mock_models.py) | Two pretend models for practising the comparison without an API key. |
| [`test_compare_models.py`](test_compare_models.py) | Test |
| [`complaints.jsonl`](complaints.jsonl), [`models.json`](models.json), [`results.jsonl`](results.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch07
python mock_models.py
```

```bash
cd code/ch07
export OPENAI_BASE_URL="http://127.0.0.1:8090/v1"
export OPENAI_API_KEY="not-a-real-key"
PYTHONPATH=../ch06 python compare_models.py complaints.jsonl models.json
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch07        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 02-cheap-router](../../projects/02-cheap-router/)-এ।
