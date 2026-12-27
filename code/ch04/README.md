# অধ্যায় ৪: Token, context ও খরচ

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- একটি লেখার token আনুমানিক নয়, মেপে জানতে পারবেন।
- বাংলায় “৪ অক্ষরে ১ token” নিয়ম কেন খাটে না, তা প্রমাণসহ দেখাতে পারবেন।
- API response-এর `usage` থেকে একটি request-এর খরচ বের করতে পারবেন।
- Context window ভাগ করে একটি token budget বানাতে পারবেন।
- তিন মাত্রার ব্যবহারে মাসিক খরচ টাকায় উপস্থাপন করতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`cost_estimator.py`](cost_estimator.py) | Estimate the monthly cost of an LLM feature at several volumes. |
| [`measure_tokens.py`](measure_tokens.py) | Compare token counts of the same meaning in English and Bangla. |
| [`test_cost_estimator.py`](test_cost_estimator.py) | Test |
| [`samples.json`](samples.json), [`scenario.json`](scenario.json) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch04
python3 -m venv .venv
source .venv/bin/activate
python -m pip install tiktoken pytest
python measure_tokens.py samples.json
```

```bash
python3 cost_estimator.py scenario.json
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch04        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 01-notice-batcher](../../projects/01-notice-batcher/)-এ।
