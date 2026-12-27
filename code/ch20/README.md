# অধ্যায় ২০: Agents

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Agent-এর ভেতরে আসলে কী আছে, code দেখিয়ে বলতে পারবেন।
- একটা কাজে chain লাগবে না agent, এক প্রশ্নেই ঠিক করতে পারবেন।
- এমন chain বানাতে পারবেন, যেখানে model করে শুধু একটা ধাপ।
- থামার শর্ত-সহ agent-এর loop লিখতে পারবেন।
- একই কাজ দুইভাবে চালিয়ে খরচ আর ভুল তুলনা করতে পারবেন।
- Router দিয়ে সহজ প্রশ্ন agent-এর আগেই মিটিয়ে দিতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`agent.py`](agent.py) | An agent: tool calling in a loop, where the model picks every next step. |
| [`ask_all.py`](ask_all.py) | Ask the agent every open question and keep the full record. |
| [`compare.py`](compare.py) | The same nightly report for 8 days, once by the chain and once by the agent. |
| [`courier.py`](courier.py) | A small made-up courier database: 8 days, 4 hubs, 240 parcels. |
| [`nightly.py`](nightly.py) | The nightly report as a chain: the steps and their order are fixed in code. |
| [`router.py`](router.py) | Send each request down the cheapest path that can serve it. |
| [`test_ch20.py`](test_ch20.py) | Test |
| [`tools.py`](tools.py) | The read-only tools the agent may ask for. |
| [`agent_answers.jsonl`](agent_answers.jsonl), [`questions.jsonl`](questions.jsonl), [`report_runs.jsonl`](report_runs.jsonl), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch20
python -m pip install -r requirements.txt
export PYTHONPATH="../ch06"
```

```bash
python nightly.py 2026-12-20
```

```bash
python agent.py "What is the phone number of the rider who carried DJ-1105?"
```

```bash
python compare.py report_runs.jsonl
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch20        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 05-nightly-sync](../../projects/05-nightly-sync/)-এ।
