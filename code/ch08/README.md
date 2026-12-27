# অধ্যায় ৮: Prompt লেখা শেখা, একদম গোড়া থেকে

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- একটা ঘোলাটে prompt দেখে বলতে পারবেন কোন কোন decision সেখানে লেখা হয়নি।
- ফাঁকা, আজেবাজে আর মেশানো ভাষার input এলে কী হবে, তার নিয়ম লিখতে পারবেন।
- কখন few-shot example লাগবে আর কোন example নেবেন, ঠিক করতে পারবেন।
- Output-এর একটা fixed template দিয়ে parser-এ check করতে পারবেন।
- ভুল answer এলে একবার ঠিক করতে বলবেন, তারপরও না হলে মানুষের কাছে পাঠাবেন, এই রাস্তাটা বানাতে পারবেন।
- জীবনের প্রথম ছোট test set-টা লিখতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`classifier.py`](classifier.py) | Classify one customer message with a prompt, a strict parser and one retry. |
| [`evaluate.py`](evaluate.py) | Run the classifier on a labelled test set. |
| [`mock_server.py`](mock_server.py) | A keyword matcher that pretends to be a model. |
| [`parse_demo.py`](parse_demo.py) | Hand-written replies that look fine to a person but break a program. |
| [`test_classifier.py`](test_classifier.py) | Test |
| [`prompts/classify_v1.txt`](prompts/classify_v1.txt) | Data, prompt বা configuration |
| [`test_set.jsonl`](test_set.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch08
export PYTHONPATH=../ch06
python parse_demo.py
```

```bash
python mock_server.py        # first terminal

export OPENAI_BASE_URL="http://127.0.0.1:8091/v1"   # second terminal
export OPENAI_API_KEY="not-a-real-key"
export MODEL="mock"
export PYTHONPATH=../ch06
python evaluate.py test_set.jsonl
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch08        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 02-cheap-router](../../projects/02-cheap-router/)-এ।
