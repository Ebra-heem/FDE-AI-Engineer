# অধ্যায় ২৫: কেন evaluation

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Demo কী দেখায় আর কী লুকায়, customer-কে বুঝিয়ে বলতে পারবেন।
- প্রশ্ন, নিয়ম আর pass mark নিয়ে customer-এর সঙ্গে একটা লিখিত eval চুক্তি করতে পারবেন।
- একই eval বারবার চালিয়ে মাপা আর ঠিক করার চক্রটা চালাতে পারবেন।
- একটা score কতটা ভরসা করার মতো, হিসাব করে বলতে পারবেন।
- Pass না করলেও customer-এর কাজে লাগে এমন report দিতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`agreement.py`](agreement.py) | The agreement: which questions, which rule, which pass mark. |
| [`ask.py`](ask.py) | Ask one question by hand, the way a demo does. |
| [`grading.py`](grading.py) | Apply the written rule to one answer, and say how sure a score can be. |
| [`report.py`](report.py) | Grade saved answers against the agreement and report to the customer. |
| [`run_eval.py`](run_eval.py) | Ask every agreed question several times and keep the raw answers. |
| [`test_ch25.py`](test_ch25.py) | Test |
| [`agreement.json`](agreement.json), [`agreement_template.md`](agreement_template.md), [`handbook.jsonl`](handbook.jsonl), [`handbook_v4.jsonl`](handbook_v4.jsonl), [`pass_mark.json`](pass_mark.json), [`prompt_v1.txt`](prompt_v1.txt), [`prompt_v2.txt`](prompt_v2.txt), [`prompt_v3.txt`](prompt_v3.txt), [`prompt_v4.txt`](prompt_v4.txt), [`questions.jsonl`](questions.jsonl), [`requirements.txt`](requirements.txt), [`rule.json`](rule.json) | Data, prompt বা configuration |
| [`history/rule_1.json`](history/rule_1.json), [`history/rule_2.json`](history/rule_2.json) | Data, prompt বা configuration |
| [`runs/v1.jsonl`](runs/v1.jsonl), [`runs/v2.jsonl`](runs/v2.jsonl), [`runs/v3.jsonl`](runs/v3.jsonl), [`runs/v4.jsonl`](runs/v4.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch25
python -m pip install -r requirements.txt
export PYTHONPATH=../ch06
python ask.py v1 "How many credits do I need to graduate?"
python agreement.py check
python report.py v1          # grade our saved answers, no model needed
```

## শুধু test

```bash
python run_tests.py ch25        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 06-release-gate](../../projects/06-release-gate/)-এ।
