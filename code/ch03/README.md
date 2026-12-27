# অধ্যায় ৩: LLM কীভাবে কাজ করে

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- একটি LLM কীভাবে token ধরে ধরে উত্তর তৈরি করে, তা গ্রাহককে বোঝাতে পারবেন।
- Training ও inference-এর পার্থক্য এবং knowledge cutoff-এর ফল ব্যাখ্যা করতে পারবেন।
- Hallucination কেন ঘটে এবং উত্তরের স্বর দেখে কেন সত্যতা বোঝা যায় না, তা দেখাতে পারবেন।
- `temperature` ও `top_p` কী বদলায় এবং কী বদলায় না, তা বলতে পারবেন।
- ফাঁকা উত্তর পেলে `finish_reason` ও `reasoning_tokens` দেখে কারণ খুঁজতে পারবেন।
- `curl` দিয়ে একটি model API-তে প্রথম request পাঠাতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`first_call.sh`](first_call.sh) | Usage: bash first_call.sh "Your question" [max_completion_tokens] |
| [`mock_server.py`](mock_server.py) | A local stand-in for a model API. It contains no model and costs nothing. |
| [`test_toy_lm.py`](test_toy_lm.py) | Test |
| [`toy_lm.py`](toy_lm.py) | A toy next-token predictor that shows the generation loop of an LLM. |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch03
python3 toy_lm.py
```

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pytest
python -m pytest -q
```

```bash
python3 mock_server.py
```

```bash
cd code/ch03
export OPENAI_BASE_URL="http://127.0.0.1:8089/v1"
export OPENAI_API_KEY="not-a-real-key"
export MODEL="mock-model"

FILTER='{content: .choices[0].message.content,
  finish_reason: .choices[0].finish_reason,
  completion_tokens: .usage.completion_tokens,
  reasoning_tokens: .usage.completion_tokens_details.reasoning_tokens}'

bash first_call.sh 'Reply with one word: the opposite of "cold" is' | jq "$FILTER"
```

```bash
bash first_call.sh 'Reply with one word: the opposite of "cold" is' 32 | jq "$FILTER"
```

```bash
unset OPENAI_BASE_URL
read -rs OPENAI_API_KEY && export OPENAI_API_KEY
export MODEL="<model name from the provider's documentation>"
bash first_call.sh 'Reply with one word: the opposite of "cold" is' | jq "$FILTER"
```

## শুধু test

```bash
python run_tests.py ch03        # repo-র মূল folder থেকে
```
