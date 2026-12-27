# অধ্যায় ১: FDE আসলে কী করে

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- FDE, ML engineer আর solutions architect-এর কাজ example দিয়ে আলাদা করতে পারবেন।
- FDE-র চারটা main responsibility কী, আর একটা আরেকটার সঙ্গে কীভাবে জোড়া, সেটা বোঝাতে পারবেন।
- কোথায় AI use করা উচিত নয়, reason-সহ বলতে পারবেন।
- Security approval নিতে গেলে কোন কোন প্রশ্নের answer ready রাখতে হয়, জানবেন।
- Customer-এর ভাসা ভাসা একটা চাওয়াকে এক page-এর একটা problem statement বানাতে পারবেন, যেটা মাপা যায়।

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
