# অধ্যায় ৭: কোন model নেবেন

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- কাজটা দেখে লিখতে পারবেন model-এর কাছে ঠিক কী চাই।
- Quality, latency আর খরচের টানাটানিটা customer-কে বোঝাতে পারবেন।
- একই ২০টা example-এ দুই model পাশাপাশি রেখে তুলনা করতে পারবেন।
- অল্প কয়টা example-এর result কতটা অনিশ্চিত, সংখ্যায় দেখাতে পারবেন।
- বাংলা আর Banglish-এ model আলাদা করে মাপতে পারবেন।
- Hosted নাকি open-weight, যুক্তি দিয়ে বাছতে পারবেন।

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
