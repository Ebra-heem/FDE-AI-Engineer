# অধ্যায় ২৬: Golden dataset

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- সহজ, কঠিন আর answer নেই, এমন তিন রকম প্রশ্নের একটা balanced set বানাতে পারবেন।
- Ticket থেকে প্রশ্ন নিতে পারবেন, ব্যক্তিগত তথ্য সরিয়ে।
- প্রতিটা আদর্শ answer-এ expert-এর approval নিতে পারবেন, আর সেটা বাসি হলে ধরতে পারবেন।
- Tuning-এর set আর শেষ পরীক্ষার set আলাদা রাখতে পারবেন।
- Production-এর প্রতিটা failure-কে নতুন প্রশ্ন বানিয়ে ফেলতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`clean.py`](clean.py) | Find personal data in helpdesk tickets before anyone turns them into questions. |
| [`golden.py`](golden.py) | Keep the golden set honest: check it, send it to an expert, record approvals. |
| [`run_set.py`](run_set.py) | Ask the questions of one set and grade the answers with the rule of chapter 25. |
| [`test_ch26.py`](test_ch26.py) | Test |
| [`CHANGELOG.md`](CHANGELOG.md), [`backwards.jsonl`](backwards.jsonl), [`final_log.jsonl`](final_log.jsonl), [`golden.jsonl`](golden.jsonl), [`handbook.jsonl`](handbook.jsonl), [`phrases.json`](phrases.json), [`pii_truth.json`](pii_truth.json), [`prompt_v1.txt`](prompt_v1.txt), [`prompt_v4.txt`](prompt_v4.txt), [`requirements.txt`](requirements.txt), [`tickets.jsonl`](tickets.jsonl) | Data, prompt বা configuration |
| [`history/golden_1.jsonl`](history/golden_1.jsonl), [`history/v1-tune-set1.jsonl`](history/v1-tune-set1.jsonl), [`history/v4-tune-set1.jsonl`](history/v4-tune-set1.jsonl) | Data, prompt বা configuration |
| [`runs/v1-backwards.jsonl`](runs/v1-backwards.jsonl), [`runs/v1-final.jsonl`](runs/v1-final.jsonl), [`runs/v4-backwards.jsonl`](runs/v4-backwards.jsonl), [`runs/v4-final.jsonl`](runs/v4-final.jsonl), [`runs/v4-tune.jsonl`](runs/v4-tune.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch26
python -m pip install -r requirements.txt
export PYTHONPATH="../ch06:../ch25"
python clean.py                          # patterns only, no model
python golden.py check
python run_set.py v4 tune --grade        # grade our saved answers
python run_set.py v4 tune 5              # ask your own model
```

## শুধু test

```bash
python run_tests.py ch26        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 06-release-gate](../../projects/06-release-gate/)-এ।
