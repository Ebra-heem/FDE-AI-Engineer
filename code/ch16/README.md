# অধ্যায় ১৬: প্রাতিষ্ঠানিক নথির chunking

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- PDF, Word ও Excel থেকে লেখা বের করতে এবং তার মান যাচাই করতে পারবেন।
- Header, footer, ভাঙা লাইন ও লুকানো character পরিষ্কার করতে পারবেন।
- শিরোনাম ধরে ভাগ করতে, আর প্রতিটি টুকরায় উৎসের পরিচয় রাখতে পারবেন।
- Table-এর সারিকে স্বয়ংসম্পূর্ণ বাক্যে বদলাতে পারবেন।
- টুকরার আকার অনুমানে নয়, প্রশ্ন দিয়ে মেপে ঠিক করতে পারবেন।
- Bijoy-ধাঁচের লেখা ও scan চিনে গ্রাহককে সঠিক অনুরোধটি করতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`chunker.py`](chunker.py) | Split parts into chunks that follow the author's structure. |
| [`clean.py`](clean.py) | Clean extracted text before it is split. |
| [`compare.py`](compare.py) | Compare ways of splitting the same three documents, with the same questions. |
| [`load.py`](load.py) | Read every file on the list, write chunks.jsonl, and report what happened. |
| [`make_samples.py`](make_samples.py) | Create the invented sample documents. |
| [`readers.py`](readers.py) | Turn PDF, Word and Excel files into the same simple list of parts. |
| [`test_ch16.py`](test_ch16.py) | Test |
| [`questions.jsonl`](questions.jsonl), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |
| [`samples/fees.xlsx`](samples/fees.xlsx), [`samples/library.pdf`](samples/library.pdf), [`samples/manifest.csv`](samples/manifest.csv), [`samples/notes.txt`](samples/notes.txt), [`samples/old_notice.docx`](samples/old_notice.docx), [`samples/rules.docx`](samples/rules.docx), [`samples/rules_print.pdf`](samples/rules_print.pdf), [`samples/scan.pdf`](samples/scan.pdf) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> এই অধ্যায়ের কিছু ধাপে database লাগে। Docker না চালালে সংশ্লিষ্ট test নিজে থেকে skip হবে।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

```bash
cd code/ch16
python -m pip install -r requirements.txt
sudo apt install poppler-utils        # Ubuntu or Debian
```

```bash
python load.py samples chunks.jsonl
```

```bash
cd ../ch14
createdb -h 127.0.0.1 -U postgres docs
export DATABASE_URL="postgresql://postgres:<password>@127.0.0.1:5432/docs"
python campus.py load ../ch16/chunks.jsonl
python campus.py ask "কল্যাণ তহবিলের অফিস কোন কক্ষে?"
```

```bash
export PYTHONPATH="../ch14"
python compare.py samples questions.jsonl
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch16        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 04-hospital-search](../../projects/04-hospital-search/)-এ।
