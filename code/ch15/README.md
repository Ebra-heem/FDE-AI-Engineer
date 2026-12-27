# অধ্যায় ১৫: RAG pipeline

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- RAG কখন লাগে আর কখন লাগে না, বুঝিয়ে বলতে পারবেন।
- Ingest, retrieve, augment আর generate, এই ধাপগুলো code-এ জুড়তে পারবেন।
- “Document-এ নেই” answer-টাকে একটা স্বাভাবিক result হিসেবে সামলাতে পারবেন।
- “আর দেরি হলে?” ধরনের পরের প্রশ্নকে search-এর উপযোগী করতে পারবেন।
- Retrieval log দেখে কোন ধাপের দোষ, বের করতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`ask.py`](ask.py) | Ask the handbook one question, or hold a short conversation. |
| [`diagnose.py`](diagnose.py) | Find the stage that broke, working backwards from a wrong answer. |
| [`followups.py`](followups.py) | How much does rewriting a follow-up help the search? Rewrites here are by hand. |
| [`mock_server.py`](mock_server.py) | A stand-in for a model API. It contains no model: every reply follows a fixed rule. |
| [`rag.py`](rag.py) | Retrieve, augment, generate: answer a question from stored passages only. |
| [`test_ch15.py`](test_ch15.py) | Test |
| [`answer_prompt.txt`](answer_prompt.txt), [`followups.jsonl`](followups.jsonl), [`rewrite_prompt.txt`](rewrite_prompt.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> এই অধ্যায়ের কিছু ধাপে database লাগে। Docker না চালালে সংশ্লিষ্ট test নিজে থেকে skip হবে।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

```bash
cd code/ch15
export PYTHONPATH="../ch14:../ch06"
export DATABASE_URL="postgresql://postgres:<password>@127.0.0.1:5432/campus"
python ../ch14/campus.py load ../ch14/handbook.jsonl
```

```bash
export OPENAI_BASE_URL="http://127.0.0.1:8089/v1" OPENAI_API_KEY="local"
MODEL=mock-first python ask.py "When does the library close?"
MODEL=mock-none python ask.py "Is there a swimming pool on campus?"
MODEL=mock-invent python ask.py "What happens if I pay my fees late?"
```

```bash
python diagnose.py "How do I get my marksheet for a job application?" \
    "Official transcripts" ../ch14/handbook.jsonl
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch15        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 04-hospital-search](../../projects/04-hospital-search/)-এ।
