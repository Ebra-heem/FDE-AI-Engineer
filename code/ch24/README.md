# অধ্যায় ২৪: Customer-এর system থেকে তথ্য আনা

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- প্রতিটা source-এর জন্য ঠিক করতে পারবেন: snapshot, রাতের sync, নাকি সরাসরি tool।
- Update করার চারটা পদ্ধতির কোনটা কী miss করে, বলতে পারবেন।
- এমন একটা রাতের কাজ লিখতে পারবেন, যেটা মাঝপথে ভাঙলেও index নষ্ট করে না।
- মুছে যাওয়া document আর বদলে যাওয়া permission ধরতে পারবেন।
- “Index কত পুরোনো?” এই প্রশ্নের answer এক command-এ দিতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`compare.py`](compare.py) | Four ways to refresh an index, the same two days, and what is wrong afterwards. |
| [`health.py`](health.py) | Is the index fresh? Runs apart from the sync, so it notices when that never ran. |
| [`make_company.py`](make_company.py) | Write the systems of a fictional university into a folder. |
| [`scenario.py`](scenario.py) | Break the customer's systems one by one and print what the job says about it. |
| [`search.py`](search.py) | python search.py GROUPS "question"      for example: everyone,staff |
| [`sources.py`](sources.py) | One small reader for each customer system. |
| [`sync.py`](sync.py) | Nightly job: read every source, build a new index, check it, then switch. |
| [`test_ch24.py`](test_ch24.py) | Test |
| [`compose.yaml`](compose.yaml), [`requirements.txt`](requirements.txt), [`schema.sql`](schema.sql) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> এই অধ্যায়ের কিছু ধাপে database লাগে। Docker না চালালে সংশ্লিষ্ট test নিজে থেকে skip হবে।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

```bash
cd code/ch24
export POSTGRES_PASSWORD=local-only
docker compose up -d --wait
python -m pip install -r requirements.txt
export PYTHONPATH="../ch14" COMPANY_DATA=company
export DATABASE_URL="postgresql://postgres:local-only@127.0.0.1:5432/campus"
python make_company.py company
```

```bash
python health.py 26
```

```bash
createdb -h 127.0.0.1 -U postgres campus_test
export TEST_DATABASE_URL="postgresql://postgres:local-only@127.0.0.1:5432/campus_test"
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch24        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 05-nightly-sync](../../projects/05-nightly-sync/)-এ।
