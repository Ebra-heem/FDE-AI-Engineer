# অধ্যায় ১: FDE কী করেন

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- FDE, ML engineer ও solutions architect-এর দায়িত্ব উদাহরণসহ আলাদা করতে পারবেন।
- FDE-র চারটি মূল দায়িত্ব এবং সেগুলোর পারস্পরিক সম্পর্ক ব্যাখ্যা করতে পারবেন।
- কোন সমস্যায় AI ব্যবহার করা উচিত নয়, তা যুক্তিসহ বলতে পারবেন।
- নিরাপত্তা অনুমোদনের জন্য কোন প্রশ্নের উত্তর প্রস্তুত রাখতে হবে, তা জানবেন।
- একটি অস্পষ্ট চাহিদাকে পরিমাপযোগ্য এক পৃষ্ঠার problem statement-এ রূপ দিতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`problem_check.py`](problem_check.py) | Find missing or vague parts of a problem statement. |
| [`test_problem_check.py`](test_problem_check.py) | Test |
| [`admission_problem.json`](admission_problem.json), [`weak_problem.json`](weak_problem.json) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch01
python3 problem_check.py weak_problem.json
```

```bash
python3 problem_check.py admission_problem.json
```

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pytest
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch01        # repo-র মূল folder থেকে
```
