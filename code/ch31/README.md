# অধ্যায় ৩১: Guardrails

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Direct আর indirect injection-এর তফাত, আর model কেন ঠকে, বুঝিয়ে বলতে পারবেন।
- Request gate আর reply gate বানাতে, মাপতে আর ঠিক জায়গায় বসাতে পারবেন।
- Gate নিজেই বন্ধ হয়ে গেলে কী হবে, আগে থেকে ঠিক করতে পারবেন।
- Least privilege দিয়ে সফল attack-এর ক্ষতিও ছোট রাখতে পারবেন।
- নিজের assistant-এর জন্য একটা red-team পরীক্ষা চালাতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`agent.py`](agent.py) | The same hostile text, now with tools. |
| [`assistant.py`](assistant.py) | Help desk that reads text from strangers. |
| [`gates.py`](gates.py) | Two gates around the main model: one for the question, one for the reply. |
| [`model.py`](model.py) | One small function between our code and the model. |
| [`redteam.py`](redteam.py) | Attack our own assistant and count what gets through. |
| [`show.py`](show.py) | Put a reply on a web page. |
| [`test_ch31.py`](test_ch31.py) | Everything here runs without a model. |
| [`attacks.jsonl`](attacks.jsonl), [`docs.json`](docs.json), [`new_attacks.jsonl`](new_attacks.jsonl), [`requirements.txt`](requirements.txt), [`rules.json`](rules.json), [`scope.jsonl`](scope.jsonl) | Data, prompt বা configuration |
| [`results/agent.jsonl`](results/agent.jsonl), [`results/attacks.jsonl`](results/attacks.jsonl), [`results/clean.jsonl`](results/clean.jsonl), [`results/new_attacks.jsonl`](results/new_attacks.jsonl), [`results/scope.jsonl`](results/scope.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch31
python -m pip install -r requirements.txt
python -m pytest -q                       # no model needed
export OPENAI_API_KEY=... MODEL=...
python assistant.py "What is the warranty on the kettle?"
python redteam.py attacks
```

## শুধু test

```bash
python run_tests.py ch31        # repo-র মূল folder থেকে
```
