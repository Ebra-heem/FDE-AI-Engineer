# অধ্যায় ৪৪: Capstone ৩: পূর্ণাঙ্গ engagement simulation

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা বানাবেন

এই capstone একটা পুরো engagement, শুরু থেকে শেষ। Customer-এর brief পড়ে scoping document লেখা, একটাই assistant বানানো যে policy file থেকে উৎসসহ উত্তর দেয় আর একটা নকল tracking service ডাকে, বাকি সব ফিরিয়ে দেয়। তারপর golden set-এর ওপর evaluation report, মাপা token থেকে মাসের খরচ, আর যে team এটা চালাবে তাদের জন্য runbook।

## File

| File | কাজ |
|---|---|
| [`check_data.py`](check_data.py) | Look at the data before promising anything. |
| [`cost.py`](cost.py) | Monthly cost from measured tokens. |
| [`desk.py`](desk.py) | Drafts one reply for a support agent of Drutojan, with its sources. |
| [`evaluate.py`](evaluate.py) | Run the golden set and write the evaluation report. |
| [`service.py`](service.py) | POST /draft for the support screen. |
| [`tests/test_desk.py`](tests/test_desk.py) | Test |
| [`tracking.py`](tracking.py) | A stand-in for the tracking API of Drutojan. |
| [`watch.py`](watch.py) | Look at the log of the last day. |
| [`.gitignore`](.gitignore), [`golden.jsonl`](golden.jsonl), [`new_questions.jsonl`](new_questions.jsonl), [`prices.json`](prices.json), [`pytest.ini`](pytest.ini), [`requirements-dev.txt`](requirements-dev.txt), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |
| [`data/tracking_sample.csv`](data/tracking_sample.csv) | Data, prompt বা configuration |
| [`docs/brief.md`](docs/brief.md), [`docs/eval-report.md`](docs/eval-report.md), [`docs/handoff.md`](docs/handoff.md), [`docs/runbook.md`](docs/runbook.md), [`docs/scope.md`](docs/scope.md) | Data, prompt বা configuration |
| [`policies/address.md`](policies/address.md), [`policies/attempts.md`](policies/attempts.md), [`policies/charges.md`](policies/charges.md), [`policies/cod.md`](policies/cod.md), [`policies/damage.md`](policies/damage.md), [`policies/delay.md`](policies/delay.md), [`policies/hours.md`](policies/hours.md), [`policies/items.md`](policies/items.md), [`policies/lost.md`](policies/lost.md), [`policies/privacy.md`](policies/privacy.md), [`policies/proof.md`](policies/proof.md), [`policies/returns.md`](policies/returns.md), [`policies/times.md`](policies/times.md), [`policies/weight.md`](policies/weight.md) | Data, prompt বা configuration |
| [`results/1-agent.jsonl`](results/1-agent.jsonl), [`results/1-simple.jsonl`](results/1-simple.jsonl), [`results/2-simple.jsonl`](results/2-simple.jsonl), [`results/3-agent.jsonl`](results/3-agent.jsonl), [`results/3-simple.jsonl`](results/3-simple.jsonl), [`results/new_questions.jsonl`](results/new_questions.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

> `desk.py` ও `evaluate.py` চালাতে `MODEL`, `OPENAI_API_KEY`, `TRACKING_URL` ও `TRACKING_TOKEN` লাগে। `check_data.py`, `cost.py` ও test-এ model লাগে না। `prices.json`-এর দাম কাল্পনিক; নিজের provider-এর দাম বসান।

```bash
cd code/ch44
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

```bash
python check_data.py data/tracking_sample.csv 2026-12-01T09:00
```

```bash
python tracking.py &
export TRACKING_URL=http://127.0.0.1:8044 TRACKING_TOKEN=dev-token
python desk.py "DJ-400103 kobe pabo?"
```

```bash
PLAN=simple python evaluate.py results/my-simple.jsonl
PLAN=agent python evaluate.py results/my-agent.jsonl
python evaluate.py --report results/my-simple.jsonl results/my-agent.jsonl
```

```bash
python cost.py results/3-simple.jsonl
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch44        # repo-র মূল folder থেকে
```
