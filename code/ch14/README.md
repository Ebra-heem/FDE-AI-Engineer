# অধ্যায় ১৪: Vector search

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- একটি vector record-এ কী কী থাকা দরকার, ঠিক করতে পারবেন।
- Top-k ও ন্যূনতম score বাছতে পারবেন, নিজের data-তে মেপে।
- JSON file, PostgreSQL আর আলাদা vector database-এর মধ্যে বেছে নিতে পারবেন।
- pgvector দিয়ে filter-সহ search চালাতে পারবেন।
- Exact ও approximate search-এর পার্থক্য recall দিয়ে মাপতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`benchmark.py`](benchmark.py) | Compare exact and approximate search on the loaded notices. |
| [`campus.py`](campus.py) | Load the handbook into PostgreSQL, or search it. |
| [`embedder.py`](embedder.py) | Turn texts into unit vectors, with a local model or an API. |
| [`floor.py`](floor.py) | What does each minimum score cost? Try several on labelled questions. |
| [`make_notices.py`](make_notices.py) | Print invented university notices as JSON lines. |
| [`store.py`](store.py) | Keep passages and their vectors in PostgreSQL with pgvector. |
| [`test_ch14.py`](test_ch14.py) | Test |
| [`compose.yaml`](compose.yaml), [`handbook.jsonl`](handbook.jsonl), [`questions.jsonl`](questions.jsonl), [`requirements.txt`](requirements.txt), [`schema.sql`](schema.sql) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> এই অধ্যায়ের কিছু ধাপে database লাগে। Docker না চালালে সংশ্লিষ্ট test নিজে থেকে skip হবে।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

```bash
cd code/ch14
python -m pip install -r requirements.txt
docker compose up -d
export DATABASE_URL="postgresql://postgres:<password>@127.0.0.1:5432/campus"
```

```bash
python campus.py load handbook.jsonl
python campus.py load handbook.jsonl
python campus.py ask "When does the library close?"
```

```bash
createdb -h 127.0.0.1 -U postgres bench     # or: CREATE DATABASE bench;
export DATABASE_URL="postgresql://postgres:<password>@127.0.0.1:5432/bench"
python make_notices.py 20000 > notices.jsonl
python campus.py load notices.jsonl
```

```bash
python benchmark.py
```

```bash
createdb -h 127.0.0.1 -U postgres campus_test
export TEST_DATABASE_URL="postgresql://postgres:<password>@127.0.0.1:5432/campus_test"
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch14        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 04-hospital-search](../../projects/04-hospital-search/)-এ।
