# অধ্যায় ১৩: Embeddings, শব্দ না মিললেও মানে মেলানো

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Embedding কী বোঝায় আর কী বোঝায় না, বুঝিয়ে বলতে পারবেন।
- Cosine similarity হাতে কষতে পারবেন।
- Index time আর query time আলাদা করে ছোট একটা vector index বানাতে পারবেন।
- বাংলা, English আর Banglish প্রশ্নে search কত ভালো করছে, মাপতে পারবেন।
- দেখাতে পারবেন কেন প্রথম result মানেই ঠিক result না।
- Model বা লেখা বদলালে কখন আবার index করতে হয়, ঠিক করতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`cosine.py`](cosine.py) | Cosine similarity by hand, with three-number toy vectors (not from a model). |
| [`embedder.py`](embedder.py) | Turn texts into unit vectors, with a local model or an API. |
| [`evaluate.py`](evaluate.py) | Measure search quality on labelled questions, against a keyword baseline. |
| [`search.py`](search.py) | Build the handbook index, or search it. |
| [`test_ch13.py`](test_ch13.py) | Test |
| [`vector_index.py`](vector_index.py) | A small vector index in two files: vectors (.npy) and what they mean (.json). |
| [`handbook.jsonl`](handbook.jsonl), [`questions.jsonl`](questions.jsonl), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

```bash
cd code/ch13
python -m pip install -r requirements.txt
```

```bash
python search.py build handbook.jsonl
```

```bash
python search.py ask "When does the library close?"
```

```bash
python search.py ask "Is there a swimming pool on campus?"
```

```bash
python evaluate.py questions.jsonl
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch13        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 04-hospital-search](../../projects/04-hospital-search/)-এ।
