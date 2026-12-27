# অধ্যায় ১০: Structured output, মানে program পড়তে পারে এমন answer

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- একটা কাজের জন্য JSON-এ কী কী field থাকবে, কোন value চলবে, আর কখন `null`, ঠিক করতে পারবেন।
- Pydantic দিয়ে structure, আর সাধারণ Python দিয়ে তথ্যটা check করতে পারবেন।
- ঠিক কী ভুল হয়েছে জানিয়ে একবার ঠিক করতে বলবেন, না পারলে reject করবেন।
- API-এর নিজের structured output কখন কাজে লাগে, আর কোন জায়গায় সে কিছুই guarantee করে না, বলতে পারবেন।
- Message থেকে PostgreSQL পর্যন্ত এমন একটা pipeline বানাতে পারবেন, যেটা দুবার চালালেও দুটো row হয় না।

## File

| File | কাজ |
|---|---|
| [`extractor.py`](extractor.py) | Turn one message into a checked ReturnRequest, or a list of reasons why not. |
| [`mock_server.py`](mock_server.py) | Scripted replies that show typical extraction failures. |
| [`native.py`](native.py) | Let the API enforce the shape, then run our own fact checks anyway. |
| [`run_batch.py`](run_batch.py) | Extract return requests from a JSONL file into PostgreSQL. |
| [`schema.py`](schema.py) | The shape of one return request, and the checks a shape cannot express. |
| [`test_ch10.py`](test_ch10.py) | Test |
| [`extract_prompt.txt`](extract_prompt.txt), [`messages.jsonl`](messages.jsonl), [`requirements.txt`](requirements.txt), [`schema.sql`](schema.sql) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> এই অধ্যায়ের কিছু ধাপে database লাগে। Docker না চালালে সংশ্লিষ্ট test নিজে থেকে skip হবে।

```bash
cd code/ch10
python -m pip install -r requirements.txt
docker run -d --name shop-db -e POSTGRES_PASSWORD=dev-only \
  -e POSTGRES_DB=shop -p 127.0.0.1:5432:5432 postgres:18
export DATABASE_URL="postgresql://postgres:dev-only@127.0.0.1:5432/shop"
export PYTHONPATH=../ch06
```

```bash
python mock_server.py        # first terminal

export OPENAI_BASE_URL="http://127.0.0.1:8093/v1"   # second terminal
export OPENAI_API_KEY="not-a-real-key"
export MODEL="mock"
python run_batch.py messages.jsonl rejects.jsonl
```

```bash
python native.py "The lamp arrived cracked."
```

```bash
export TEST_DATABASE_URL="$DATABASE_URL"
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch10        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 03-refund-desk](../../projects/03-refund-desk/)-এ।
