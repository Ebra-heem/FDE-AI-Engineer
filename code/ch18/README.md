# অধ্যায় ১৮: Citation ও grounding

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Answer-এর সঙ্গে source-এর id আর হুবহু quote চাইতে পারবেন।
- Model-এর দেওয়া id আর quote code দিয়ে মেলাতে পারবেন।
- “জানি না” বলার একটা বাঁধা রাস্তা রাখতে, আর সেটা ধরতে পারবেন।
- Answer-এর পাশে আসল লেখা দেখায় এমন একটা নিরাপদ page বানাতে পারবেন।
- Citation কোথায় গিয়ে আর প্রমাণ থাকে না, বুঝিয়ে বলতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`grounding.py`](grounding.py) | Ask for an answer with sources, then check the sources with plain code. |
| [`measure.py`](measure.py) | Ask every question, keep each reply, and count what the checks decided. |
| [`page.py`](page.py) | Show an answer with its sources beside it, the cited words marked. |
| [`show.py`](show.py) | Write the answer page for one saved reply. |
| [`test_ch18.py`](test_ch18.py) | Test |
| [`cite_prompt.txt`](cite_prompt.txt), [`no_exit_prompt.txt`](no_exit_prompt.txt), [`replies.jsonl`](replies.jsonl), [`replies_no_exit.jsonl`](replies_no_exit.jsonl), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

```bash
cd code/ch18
python -m pip install -r requirements.txt
export PYTHONPATH="../ch17:../ch16:../ch15:../ch14:../ch06"
```

```bash
python measure.py ../ch14/handbook.jsonl ../ch14/questions.jsonl replies.jsonl
```

```bash
python measure.py ../ch14/handbook.jsonl ../ch14/questions.jsonl \
    replies_no_exit.jsonl no_exit_prompt.txt
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch18        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 04-hospital-search](../../projects/04-hospital-search/)-এ।
