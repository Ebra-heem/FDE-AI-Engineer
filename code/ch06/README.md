# অধ্যায় ৬: Code থেকে LLM-কে call করা

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- একটা model API request-এর URL, header আর body বুঝিয়ে বলতে পারবেন।
- `system`, `user` আর `assistant` role ঠিক জায়গায় বসাতে পারবেন।
- `finish_reason` আর `usage` দেখে ঠিক করতে পারবেন answer-টা দেখানো যায় কি না।
- 401, 429, 5xx আর timeout, প্রতিটাকে আলাদাভাবে সামলাতে পারবেন।
- বারবার কাজে লাগানোর মতো একটা `llm_client.py` লিখতে পারবেন, আর API key ছাড়াই সেটা test করতে পারবেন।
- Laravel application থেকে আলাদা একটা AI service safe-ভাবে call করতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`ask_many.py`](ask_many.py) | Ask several questions at the same time, with a limit on parallel calls. |
| [`compare_apis.py`](compare_apis.py) | The same request through Chat Completions and through Responses. |
| [`laravel/AiAnswers.php`](laravel/AiAnswers.php) | Laravel অংশ |
| [`laravel/AiAnswersTest.php`](laravel/AiAnswersTest.php) | Laravel test |
| [`llm_client.py`](llm_client.py) | One place for every model call in this book. |
| [`mock_server.py`](mock_server.py) | A local stand-in for a model API, with failures you can choose. |
| [`run_prompts.py`](run_prompts.py) | Send every prompt in a JSONL file to the model and save the answers. |
| [`service.py`](service.py) | A small internal AI service that other applications can call. |
| [`test_ch06.py`](test_ch06.py) | Test |
| [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch06
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

```bash
python mock_server.py
```

```bash
source .venv/bin/activate
export OPENAI_BASE_URL="http://127.0.0.1:8089/v1"
export OPENAI_API_KEY="not-a-real-key"
MODEL=mock-ok python llm_client.py "What is a refund?"
MODEL=mock-broke python llm_client.py "What is a refund?"
MODEL=mock-length python llm_client.py "What is a refund?"
```

```bash
export MODEL=mock-ok
python run_prompts.py ../ch05/prompts.jsonl answers.jsonl
python run_prompts.py ../ch05/prompts.jsonl answers.jsonl
```

```bash
export SERVICE_TOKEN="$(openssl rand -hex 32)"
uvicorn service:app --port 8000
```

```bash
php artisan test --filter=AiAnswersTest
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch06        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 02-cheap-router](../../projects/02-cheap-router/)-এ।
