# অধ্যায় ১২: Conversation-এর memory আসলে কোথায় থাকে

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- বোঝাতে পারবেন কেন message list-টাই model-এর পুরো memory।
- Token কীভাবে বাড়ে, মেপে দেখাতে পারবেন।
- Sliding window আর rolling summary, দুটোই বানাতে পারবেন, আর কখন কোনটা লাগবে বলতে পারবেন।
- Tool call আর তার result-এর জোড়া না ভেঙে history ছোট করতে পারবেন।
- Redis-এ চলতি memory আর PostgreSQL-এ পুরো transcript রাখতে পারবেন।
- কত দিন থাকবে আর কীভাবে মুছবে, সেটা code-এ বসাতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`chat_turn.py`](chat_turn.py) | One turn of a conversation: load, answer, save, and shorten when needed. |
| [`history.py`](history.py) | Cut a message list without breaking it. |
| [`measure.py`](measure.py) | Measure input tokens of one long chat under three memory rules. |
| [`memory.py`](memory.py) | Rolling summary of old turns plus the newest turns word for word. |
| [`naive_demo.py`](naive_demo.py) | Show why cutting by message count breaks a tool conversation. |
| [`stores.py`](stores.py) | Working memory in Redis, permanent transcript in PostgreSQL. |
| [`test_ch12.py`](test_ch12.py) | Test |
| [`requirements.txt`](requirements.txt), [`schema.sql`](schema.sql) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> এই অধ্যায়ের কিছু ধাপে database লাগে। Docker না চালালে সংশ্লিষ্ট test নিজে থেকে skip হবে।

```bash
cd code/ch12
python -m pip install -r requirements.txt
docker run -d --name chat-redis -p 127.0.0.1:6379:6379 redis:8
docker run -d --name shop-db -e POSTGRES_PASSWORD=dev-only \
  -e POSTGRES_DB=shop -p 127.0.0.1:5432:5432 postgres:18
export PYTHONPATH=../ch06:../ch11
```

```bash
python measure.py
python naive_demo.py
export TEST_REDIS_URL="redis://127.0.0.1:6379/0"
export TEST_DATABASE_URL="postgresql://postgres:dev-only@127.0.0.1:5432/shop"
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch12        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 03-refund-desk](../../projects/03-refund-desk/)-এ।
