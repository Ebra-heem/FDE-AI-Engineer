# অধ্যায় ২৩: Customer-এর API-তে জোড়া লাগানো

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Agent-এর জন্য আলাদা, কম permission-এর একটা পরিচয় চাইতে আর বানাতে পারবেন।
- Secret-কে model, log আর code থেকে দূরে রাখতে পারবেন।
- একটা API-কে নিরাপদ wrapper-এ মুড়ে tool বানাতে পারবেন।
- Timeout, redirect আর model-এর লেখা order number, এই তিন ফাঁদ চিনতে পারবেন।
- API ভাঙলে কতবার চেষ্টা করবেন আর কখন থামবেন, ঠিক করতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`faulty_proxy.py`](faulty_proxy.py) | Stands between us and the real API and breaks things. |
| [`laravel/app/Http/Middleware/AuditApiCall.php`](laravel/app/Http/Middleware/AuditApiCall.php) | Laravel অংশ |
| [`laravel/app/Models/Customer.php`](laravel/app/Models/Customer.php) | Laravel অংশ |
| [`laravel/app/Models/Order.php`](laravel/app/Models/Order.php) | Laravel অংশ |
| [`laravel/app/Models/ServiceAccount.php`](laravel/app/Models/ServiceAccount.php) | Laravel অংশ |
| [`laravel/app/Providers/AppServiceProvider.php`](laravel/app/Providers/AppServiceProvider.php) | Laravel অংশ |
| [`laravel/bootstrap/app.php`](laravel/bootstrap/app.php) | Laravel অংশ |
| [`laravel/database/migrations/2026_12_26_000001_create_shop_tables.php`](laravel/database/migrations/2026_12_26_000001_create_shop_tables.php) | Laravel অংশ |
| [`laravel/database/seeders/DatabaseSeeder.php`](laravel/database/seeders/DatabaseSeeder.php) | Laravel অংশ |
| [`laravel/routes/api.php`](laravel/routes/api.php) | Laravel অংশ |
| [`laravel/routes/console.php`](laravel/routes/console.php) | Laravel অংশ |
| [`laravel/tests/Feature/AgentApiTest.php`](laravel/tests/Feature/AgentApiTest.php) | Laravel test |
| [`measure.py`](measure.py) | python measure.py: the same questions with both wrappers, API healthy and down. |
| [`naive.py`](naive.py) | The short version many projects start with. |
| [`orders_api.py`](orders_api.py) | Read orders from the customer's API. Standard library only. |
| [`setup.sh`](setup.sh) | Create the Laravel project in ./orders-api and add this chapter's files. |
| [`support_agent.py`](support_agent.py) | A support agent that reads orders from the customer's API. |
| [`test_ch23.py`](test_ch23.py) | Test |
| [`compose.yaml`](compose.yaml), [`questions.jsonl`](questions.jsonl), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |
| [`runs/down-naive.jsonl`](runs/down-naive.jsonl), [`runs/down-ours.jsonl`](runs/down-ours.jsonl), [`runs/flaky-naive.jsonl`](runs/flaky-naive.jsonl), [`runs/flaky-ours.jsonl`](runs/flaky-ours.jsonl), [`runs/ok-naive.jsonl`](runs/ok-naive.jsonl), [`runs/ok-ours.jsonl`](runs/ok-ours.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch23
docker compose up -d --wait
./setup.sh
python -m pip install -r requirements.txt
```

```bash
cd orders-api
php artisan agent:token support-agent --ability=orders:read
```

```bash
export ORDERS_API_URL=http://127.0.0.1:8000/api
export ORDERS_API_TOKEN="..."   # from agent:token
python support_agent.py C-1001 "SD-50101 এখন কোথায়? কবে পাব?"
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch23        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 05-nightly-sync](../../projects/05-nightly-sync/)-এ।
