# অধ্যায় ৪৩: Capstone ২: Evals-সহ support assistant

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা বানাবেন

Capstone ২ হলো এই assistant। Model একটা tool ডেকে order-এর অবস্থা জানবে, tool-টা কথা বলবে একটা নকল order service-এর সঙ্গে, আর loop-এর একটা সীমা থাকবে। যে order নেই, সেটার জন্যও ঠিক আচরণ লাগবে। তারপর আসল ticket থেকে একটা golden dataset বড় করা, একটা script যেটা মোট pass rate বের করে, আর একটা gate যেটা pass rate কম হলে release আটকায়।

## File

| File | কাজ |
|---|---|
| [`assistant.py`](assistant.py) | One turn of the conversation: at most MAX_STEPS model calls, then a checked reply. |
| [`checks.py`](checks.py) | Plain code that reads the draft before the customer does. |
| [`fake_orders.py`](fake_orders.py) | A stand-in for the shop's order API, with the same contract as Laravel in chapter 23. |
| [`gate.py`](gate.py) | May this version go out? Usage: python gate.py results/new.jsonl |
| [`orders_api.py`](orders_api.py) | Read orders from the customer's API. Standard library only. |
| [`score.py`](score.py) | Run every golden conversation and write one line for each. |
| [`service.py`](service.py) | The assistant over HTTP. Laravel calls it after its own login check. |
| [`tests/test_support.py`](tests/test_support.py) | Test |
| [`tools.py`](tools.py) | What the model may ask for. |
| [`.github/workflows/support-gate.yml`](.github/workflows/support-gate.yml) | Data, prompt বা configuration |
| [`.gitignore`](.gitignore), [`Dockerfile`](Dockerfile), [`bar.json`](bar.json), [`compose.yaml`](compose.yaml), [`golden.jsonl`](golden.jsonl), [`new_questions.jsonl`](new_questions.jsonl), [`policies.json`](policies.json), [`pytest.ini`](pytest.ini), [`requirements-dev.txt`](requirements-dev.txt), [`requirements.txt`](requirements.txt), [`tickets.txt`](tickets.txt) | Data, prompt বা configuration |
| [`results/new_questions.jsonl`](results/new_questions.jsonl), [`results/v1.jsonl`](results/v1.jsonl), [`results/v2.jsonl`](results/v2.jsonl), [`results/v3.jsonl`](results/v3.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> `score.py` চালাতে `MODEL`, `OPENAI_API_KEY`, `ORDERS_API_URL=http://127.0.0.1:8043` ও `ORDERS_API_TOKEN=dev-token` লাগে। Test-এ model লাগে না; service-এর test-এ Redis না থাকলে skip হয়। `.github/workflows/support-gate.yml` এই folder থেকে নিজে চলে না: নিজের repo-তে চালাতে মূল `.github/workflows/`-এ copy করুন, আর secret `EVAL_API_KEY` ও variable `EVAL_MODEL` দিন। প্রতিটি run-এ model-এর খরচ হয়।

```bash
cd code/ch43
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

```bash
python fake_orders.py &
python score.py results/mine.jsonl
```

```bash
python score.py results/new_questions.jsonl new_questions.jsonl
```

```bash
python gate.py results/v3.jsonl
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch43        # repo-র মূল folder থেকে
```
