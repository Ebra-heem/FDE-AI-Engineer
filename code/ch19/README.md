# অধ্যায় ১৯: Permission মেনে retrieval

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Index কেন তালা ছাড়া একটা copy, customer-কে বোঝাতে পারবেন।
- কে প্রশ্ন করছে, সেটা ঠিক জায়গা থেকে জেনে নিতে পারবেন।
- Score-এর আগেই filter বসাতে, আর তার লাভ মাপতে পারবেন।
- PostgreSQL Row-Level Security দিয়ে দ্বিতীয় একটা দেয়াল তুলতে পারবেন।
- Permission বদলালে সেটা index-এ কতক্ষণে পৌঁছাবে, control করতে পারবেন।
- “তথ্য ফাঁস হয় না” কথাটা test দিয়ে দেখাতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`answer.py`](answer.py) | The same questions, asked by three people, answered with sources. |
| [`benchmark_acl.py`](benchmark_acl.py) | How do permissions change recall and speed? 20,000 notices, groups of four sizes, 20 tenants. |
| [`caller.py`](caller.py) | Who is asking. |
| [`compare.py`](compare.py) | Ask every question as every person, in three ways, and count the leaks. |
| [`kb.py`](kb.py) | Load both organizations, or search as one person. |
| [`secret_prompt.py`](secret_prompt.py) | Can a prompt keep a secret? Restricted passages go to the model, with an instruction. |
| [`secure_store.py`](secure_store.py) | Store documents with their permissions, and search only what the caller may read. |
| [`test_ch19.py`](test_ch19.py) | Test |
| [`documents.jsonl`](documents.jsonl), [`other_tenant.jsonl`](other_tenant.jsonl), [`people.json`](people.json), [`questions.jsonl`](questions.jsonl), [`requirements.txt`](requirements.txt), [`schema.sql`](schema.sql), [`secret_replies.jsonl`](secret_replies.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> এই অধ্যায়ের কিছু ধাপে database লাগে। Docker না চালালে সংশ্লিষ্ট test নিজে থেকে skip হবে।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

```bash
cd code/ch19
python -m pip install -r requirements.txt
export PYTHONPATH="../ch18:../ch17:../ch16:../ch15:../ch14:../ch06"
```

```bash
python kb.py load
python answer.py P-01 P-02 P-07 P-14
```

```bash
export TEST_OWNER_DATABASE_URL="postgresql://.../campus_test"
export TEST_READER_DATABASE_URL="postgresql://kb_reader@.../campus_test"
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch19        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 04-hospital-search](../../projects/04-hospital-search/)-এ।
