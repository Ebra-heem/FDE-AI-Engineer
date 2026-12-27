# অধ্যায় ৪০: Pilot পরিচালনা

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- দুই-তিনটা শর্ত লিখতে পারবেন, যেগুলো নিয়ে শেষে তর্ক হবে না।
- “আগে কেমন ছিল” সেটা সময় থাকতে মেপে রাখতে পারবেন।
- Reviewer-এর হাতের কাজ দেখেই বুঝতে পারবেন system কোথায় ভালো, কোথায় না।
- কে সত্যিই পড়ে Send চাপছেন আর কে শুধু চাপছেন, ধরতে পারবেন।
- সপ্তাহের feedback চক্র চালাতে, আর জরুরিটা সেদিনই তুলতে পারবেন।
- এক পাতার report-এ “চালাই”, “বদলাই” বা “থামি” বলতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`make_log.py`](make_log.py) | Makes review.jsonl and audit.jsonl for practice. |
| [`pilot.py`](pilot.py) | Reads the review log of a pilot. |
| [`test_ch40.py`](test_ch40.py) | Test |
| [`urgent.py`](urgent.py) | Which complaints cannot wait for Wednesday? Reads complaints.jsonl, runs every hour. |
| [`audit.jsonl`](audit.jsonl), [`complaints.jsonl`](complaints.jsonl), [`criteria.json`](criteria.json), [`pilot-plan.md`](pilot-plan.md), [`report.md`](report.md), [`requirements.txt`](requirements.txt), [`review.jsonl`](review.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch40
python -m pip install -r requirements.txt
python -m pytest -q
```

```bash
python make_log.py
```

```bash
python pilot.py 0.4      # median hours to the first answer, from data_check.py
```

```bash
python urgent.py
```

## শুধু test

```bash
python run_tests.py ch40        # repo-র মূল folder থেকে
```
