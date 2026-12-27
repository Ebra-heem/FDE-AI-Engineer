# অধ্যায় ৪১: Production rollout ও handoff

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- প্রথম সপ্তাহেই বিদায়ের শর্ত লিখতে পারবেন, আর কেন তখনই, সেটা বোঝাতে পারবেন।
- নতুন version আগে ১০% মানুষকে দিতে, আর এক command-এ ফেরাতে পারবেন।
- Index নষ্ট হলে backup থেকে ফেরাতে, আর কাজ না থামিয়ে key বদলাতে পারবেন।
- এমন runbook লিখতে পারবেন, যেটা দেখে অচেনা একজন মানুষও system ঠিক করতে পারেন।
- Operator, reviewer আর owner-কে আলাদা করে শেখাতে পারবেন।
- শেষ দিনটাকে একটা সাধারণ দিন বানাতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`app.py`](app.py) | The IT desk assistant, small enough to practise operations on. |
| [`drill.py`](drill.py) | Break it on purpose, repair it with the runbook commands, and count what users saw. |
| [`ops.py`](ops.py) | Everything the operator does, one command for each. |
| [`test_ch41.py`](test_ch41.py) | Test |
| [`.gitignore`](.gitignore), [`RUNBOOK.md`](RUNBOOK.md), [`handbook.md`](handbook.md), [`handoff.md`](handoff.md), [`release.json`](release.json), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |
| [`versions/v12.json`](versions/v12.json), [`versions/v13.json`](versions/v13.json), [`versions/v14-bad.json`](versions/v14-bad.json) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> API key ছাড়া পুরোটা দেখতে শুধু `python drill.py` চালান; model-এর জায়গায় সেটি নিজের stand-in ব্যবহার করে। `ops.py`-এর command-গুলো চালাতে `app.py` চালু থাকতে হবে, নিয়ম [RUNBOOK.md](RUNBOOK.md)-এ।

```bash
cd code/ch41
python -m pip install -r requirements.txt
python -m pytest -q
```

```bash
python ops.py release v13 10     # 10% of the people
python ops.py canary             # after a working day
python ops.py release v13 50
python ops.py release v13 100
python ops.py finish             # after a quiet week
```

```bash
python drill.py
```

## শুধু test

```bash
python run_tests.py ch41        # repo-র মূল folder থেকে
```
