# অধ্যায় ২১: বহু-ধাপের agent

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Agent-এর ধাপ, token ও সময়ের সীমা ঠিক করতে পারবেন।
- থেমে গেলে তা স্পষ্ট জানাতে পারবেন, আধখানা উত্তর না দিয়ে।
- Tool-এর ব্যর্থতাকে এমন লেখায় ফেরত দিতে পারবেন, যা model কাজে লাগাতে পারে।
- একই অনুরোধ বারবার চলা আটকাতে পারবেন।
- টাকা বা মোছার মতো কাজ মানুষের অনুমোদনের জন্য থামিয়ে রাখতে পারবেন।
- Crash-এর পরে আগের জায়গা থেকে শুরু করতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`desk.py`](desk.py) | The tools of the investigator, for one signed-in customer. |
| [`desk_cli.py`](desk_cli.py) | Handle one complaint, with a person who approves, and progress saved in a file. |
| [`investigator.py`](investigator.py) | An agent that can take many steps, stop loudly, wait for a person and continue later. |
| [`measure.py`](measure.py) | Run every case under one condition, and compare the refunds with what the policy says. |
| [`support.py`](support.py) | Orders, courier and refund rules of an online shop. |
| [`test_ch21.py`](test_ch21.py) | Test |
| [`cases.jsonl`](cases.jsonl), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |
| [`runs/better-flaky.jsonl`](runs/better-flaky.jsonl), [`runs/better.jsonl`](runs/better.jsonl), [`runs/busy-no-guard.jsonl`](runs/busy-no-guard.jsonl), [`runs/busy.jsonl`](runs/busy.jsonl), [`runs/down-vague.jsonl`](runs/down-vague.jsonl), [`runs/down.jsonl`](runs/down.jsonl), [`runs/flaky.jsonl`](runs/flaky.jsonl), [`runs/no-order.jsonl`](runs/no-order.jsonl), [`runs/normal.jsonl`](runs/normal.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch21
python -m pip install -r requirements.txt
export PYTHONPATH="../ch06"
```

```bash
export SHOP_DB=shop.db
python desk_cli.py ask C-1 "SD-30101 এখনো আসেনি। আমি টাকা ফেরত চাই।"
```

```bash
python desk_cli.py waiting
python desk_cli.py approve 74bfb374cdb3 Mita
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch21        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 05-nightly-sync](../../projects/05-nightly-sync/)-এ।
