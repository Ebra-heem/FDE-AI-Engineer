# অধ্যায় ২: একটা engagement শুরু থেকে শেষ

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- চারটা stage-এর কোনটা কেন আছে, বোঝাতে পারবেন।
- প্রতিটা stage-এর জন্য এমন exit test লিখতে পারবেন যেটা হ্যাঁ বা না দিয়ে answer দেওয়া যায়।
- Handoff-এর দিন থেকে উল্টো হিসাব করে plan বানাতে পারবেন।
- Pilot-এর result দেখে ঠিক করতে পারবেন সামনে যাবেন, ঠিক করবেন, নাকি থামবেন।
- কেউ stage বাদ দিতে চাপ দিলে তর্ক না করে answer দিতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`stage_gate.py`](stage_gate.py) | Check whether an engagement may move to its next stage. |
| [`test_stage_gate.py`](test_stage_gate.py) | Test |
| [`engagement.json`](engagement.json) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch02
python3 stage_gate.py engagement.json
echo "exit=$?"
```

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pytest
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch02        # repo-র মূল folder থেকে
```
