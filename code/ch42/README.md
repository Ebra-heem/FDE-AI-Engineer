# অধ্যায় ৪২: Capstone ১: Internal documents Q&A

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা বানাবেন

Capstone ১ মানে এই: অল্প কিছু অগোছালো document-এর ওপর একটা পুরো RAG system। Word, PDF আর table-কে এমন টুকরো করা যার উৎস বলা যায়, টুকরোগুলোকে embedding সহ রাখা, প্রশ্নের কাছেরগুলো খোঁজা, আর উত্তরের সঙ্গে উৎস দেখানো। আর একটা প্রশ্ন থাকবে যার উত্তর document-এ নেই। সেখানে bot-কে সেটাই বলতে হবে, আন্দাজ করা যাবে না।

## File

| File | কাজ |
|---|---|
| [`ask.php`](ask.php) | Laravel অংশ |
| [`campus/__init__.py`](campus/__init__.py) | Package |
| [`campus/answer.py`](campus/answer.py) | Ask the model for an answer with quotes, then check the quotes with plain code. |
| [`campus/cli.py`](campus/cli.py) | Milestone 1, in the terminal. |
| [`campus/embed.py`](campus/embed.py) | Texts to unit vectors. |
| [`campus/file_store.py`](campus/file_store.py) | Milestone 1: everything in one JSON file. |
| [`campus/ingest.py`](campus/ingest.py) | Milestone 2 and 3: bring the folder into the database, again and again. |
| [`campus/pg_store.py`](campus/pg_store.py) | Milestone 3: PostgreSQL finds by meaning and by word, and guards the permissions. |
| [`campus/pieces.py`](campus/pieces.py) | Cut a text into pieces that make sense alone, and turn a text into search words. |
| [`campus/read.py`](campus/read.py) | One file in, clean text out. |
| [`campus/service.py`](campus/service.py) | Milestone 5: the same answer over HTTP. |
| [`campus/who.py`](campus/who.py) | Who is asking? The answer comes from a signed note of the portal, never from the text. |
| [`evaluate.py`](evaluate.py) | Milestone 4: is the right file found, and is the answer right? |
| [`make_docs.py`](make_docs.py) | Makes docs/, the untidy folder of Nabadiganta University. |
| [`tests/test_campus.py`](tests/test_campus.py) | Test |
| [`.gitignore`](.gitignore), [`Dockerfile`](Dockerfile), [`compose.yaml`](compose.yaml), [`golden.jsonl`](golden.jsonl), [`held_out.jsonl`](held_out.jsonl), [`requirements-dev.txt`](requirements-dev.txt), [`requirements.txt`](requirements.txt), [`schema.sql`](schema.sql) | Data, prompt বা configuration |
| [`docs/all/admission-guide-2027.docx`](docs/all/admission-guide-2027.docx), [`docs/all/exam-rules.pdf`](docs/all/exam-rules.pdf), [`docs/all/hall-rules-scan.pdf`](docs/all/hall-rules-scan.pdf), [`docs/all/library.md`](docs/all/library.md), [`docs/all/scholarship.docx`](docs/all/scholarship.docx), [`docs/all/tuition-fees.xlsx`](docs/all/tuition-fees.xlsx) | Data, prompt বা configuration |
| [`docs/staff/leave-policy.docx`](docs/staff/leave-policy.docx) | Data, prompt বা configuration |
| [`docs/teachers/exam-duty.docx`](docs/teachers/exam-duty.docx) | Data, prompt বা configuration |
| [`results/first.jsonl`](results/first.jsonl), [`results/held_out.jsonl`](results/held_out.jsonl), [`results/second.jsonl`](results/second.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> এই অধ্যায়ের কিছু ধাপে database লাগে। Docker না চালালে সংশ্লিষ্ট test নিজে থেকে skip হবে।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

> Scan করা PDF পড়তে `tesseract` লাগে: `sudo apt install tesseract-ocr tesseract-ocr-ben poppler-utils`। দরকারি environment variable প্রতিটি file-এর শুরুতে লেখা আছে। Test-এর জন্য আলাদা database দিন, কারণ test শুরুতে table খালি করে।

```bash
cd code/ch42
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

```bash
python -m campus.cli build docs/all
python -m campus.cli ask "হলে রাত কয়টার মধ্যে ফিরতে হবে?"
```

```bash
psql "$OWNER_DATABASE_URL" -f schema.sql
psql "$OWNER_DATABASE_URL" -c "ALTER ROLE campus_app PASSWORD '...'"
python -m campus.ingest docs
```

```bash
uvicorn campus.service:app --port 8000
```

## শুধু test

```bash
python run_tests.py ch42        # repo-র মূল folder থেকে
```
