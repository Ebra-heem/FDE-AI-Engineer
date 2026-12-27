# অধ্যায় ২: Engagement lifecycle

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- চারটি stage-এর উদ্দেশ্য এবং তাদের পার্থক্য ব্যাখ্যা করতে পারবেন।
- প্রতিটি stage-এর জন্য যাচাইযোগ্য exit test লিখতে পারবেন।
- Handoff থেকে উল্টো দিকে হিসাব করে কাজের পরিকল্পনা করতে পারবেন।
- Pilot-এর ফল দেখে এগোনো, সংশোধন বা থামার সিদ্ধান্ত নিতে পারবেন।
- Stage এড়িয়ে যাওয়ার চাপের জবাব নির্দিষ্ট অনুপস্থিত artifact দেখিয়ে দিতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`stage_gate.py`](stage_gate.py) | Check whether an engagement may move to its next stage. |
| [`test_stage_gate.py`](test_stage_gate.py) | Test |
| [`engagement.json`](engagement.json) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch02
python3 stage_gate.py engagement.json
echo "exit=$?"
```

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pytest
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch02        # repo-র মূল folder থেকে
```
