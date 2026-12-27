# অধ্যায় ১৭: Retrieval-এর quality

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- ঠিক chunk-টা কত নম্বরে আছে দেখে অসুখটা চিনতে পারবেন।
- Order number-এর মতো code যেভাবেই লেখা হোক, নির্ভুলভাবে খুঁজে দিতে পারবেন।
- BM25 কীভাবে score দেয়, বুঝিয়ে বলতে পারবেন।
- দুটো list Reciprocal Rank Fusion দিয়ে জুড়তে পারবেন।
- Reranker যোগ করতে আর তার answer check করতে পারবেন।
- প্রতিটা জিনিস যোগ করার আগে-পরে মেপে রাখবেন না বাদ দেবেন, ঠিক করতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`evaluate.py`](evaluate.py) | Add one improvement at a time and measure each. |
| [`fuse.py`](fuse.py) | Merge ranked lists whose scores cannot be compared. |
| [`keyword_search.py`](keyword_search.py) | Two keyword lanes: exact codes, and BM25 for ordinary words. |
| [`make_parcels.py`](make_parcels.py) | Print invented courier notes that differ only in their codes and a few words. |
| [`misses.py`](misses.py) | Show where the right passage stands before and after each step. |
| [`rerank.py`](rerank.py) | Read the question and each candidate together, and put the best ones first. |
| [`retriever.py`](retriever.py) | Wide search first, careful ordering second. |
| [`test_ch17.py`](test_ch17.py) | Test |
| [`try_codes.py`](try_codes.py) | Can each lane find a parcel by its number, written the way people write it? |
| [`words.py`](words.py) | Cut text into searchable words, the same way for documents and questions. |
| [`campus_chunks.jsonl`](campus_chunks.jsonl), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

```bash
cd code/ch17
python -m pip install -r requirements.txt
export PYTHONPATH="../ch14:../ch16:../ch06"
```

```bash
python evaluate.py ../ch14/handbook.jsonl ../ch14/questions.jsonl --rerank
```

```bash
python evaluate.py campus_chunks.jsonl ../ch16/questions.jsonl --rerank
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch17        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 04-hospital-search](../../projects/04-hospital-search/)-এ।
