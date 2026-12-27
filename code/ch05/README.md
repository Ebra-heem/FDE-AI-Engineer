# অধ্যায় ৫: যতটুকু Python দরকার

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- আলাদা virtual environment বানিয়ে Python script চালাতে পারবেন।
- f-string ও triple quotes দিয়ে prompt তৈরি করতে পারবেন।
- API-এর JSON response থেকে ধাপে ধাপে দরকারি মান বের করতে পারবেন।
- Loop, function ও exception দিয়ে বহু record নিরাপদে প্রক্রিয়া করতে পারবেন।
- বাংলা লেখা না ভেঙে file পড়তে ও লিখতে পারবেন।
- Script-এর জন্য ছোট `pytest` test লিখতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`build_prompts.py`](build_prompts.py) | Turn a file of notices into a file of prompts, one JSON object per line. |
| [`snippets/s1_strings.py`](snippets/s1_strings.py) | অধ্যায়ের ছোট উদাহরণ |
| [`snippets/s2_data.py`](snippets/s2_data.py) | অধ্যায়ের ছোট উদাহরণ |
| [`snippets/s3_loop.py`](snippets/s3_loop.py) | অধ্যায়ের ছোট উদাহরণ |
| [`snippets/s4_files.py`](snippets/s4_files.py) | অধ্যায়ের ছোট উদাহরণ |
| [`snippets/s5_errors.py`](snippets/s5_errors.py) | অধ্যায়ের ছোট উদাহরণ |
| [`test_build_prompts.py`](test_build_prompts.py) | Test |
| [`notices.json`](notices.json), [`prompts.jsonl`](prompts.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
python3 --version
cd code/ch05
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pytest
python -c "import sys; print(sys.prefix)"
```

```bash
python3 build_prompts.py notices.json prompts.jsonl
echo "exit=$?"
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch05        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 01-notice-batcher](../../projects/01-notice-batcher/)-এ।
