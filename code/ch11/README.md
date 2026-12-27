# অধ্যায় ১১: Tool calling, model চাইবে আর code চালাবে

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- কোনটা model-এর কাজ আর কোনটা code-এর, আলাদা করতে পারবেন।
- Tool-এর নাম, description আর schema লিখতে পারবেন।
- চাওয়া, চালানো, result ফেরত দেওয়া, তারপর final answer, এই পুরো চক্রটা বানাতে পারবেন।
- একসঙ্গে কয়েকটা call, ভুল argument আর অচেনা tool সামলাতে পারবেন।
- পড়ার tool আর বদলানোর tool আলাদা রাখবেন, আর বদলানোর আগে user-এর confirm নেবেন।
- একই toolbox দিয়ে Chat Completions আর Responses, দুই API-ই চালাতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`assistant.py`](assistant.py) | The tool-calling loop with Chat Completions. |
| [`mock_server.py`](mock_server.py) | A scripted model that asks for tools. |
| [`responses_assistant.py`](responses_assistant.py) | The same loop with the Responses API. The toolbox does not change. |
| [`shop.py`](shop.py) | A tiny order database. |
| [`test_ch11.py`](test_ch11.py) | Test |
| [`toolbox.py`](toolbox.py) | Everything the model may ask for, and the rules that decide what really runs. |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch11
python mock_server.py        # first terminal

export OPENAI_BASE_URL="http://127.0.0.1:8094/v1"   # second terminal
export OPENAI_API_KEY="not-a-real-key"
export MODEL="mock"
export PYTHONPATH=../ch06
python assistant.py C-1 "Where are SD-10233 and SD-20418?"
```

```bash
python assistant.py C-1 "Cancel SD-10290"
```

```bash
python assistant.py C-1 "loop"
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch11        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 03-refund-desk](../../projects/03-refund-desk/)-এ।
