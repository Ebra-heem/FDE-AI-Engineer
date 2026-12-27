# অধ্যায় ২২: Model Context Protocol (MCP)

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Host, client, server, আর tool, resource ও prompt-এর পার্থক্য বলতে পারবেন।
- একটা MCP server লিখে stdio আর HTTP, দুইভাবেই চালাতে পারবেন।
- Server-টা project-এ register করে এক command-এ test করতে পারবেন।
- নিজের Python client লিখে MCP tool নিজের agent-এ আনতে পারবেন।
- কে জিজ্ঞেস করছে, সেটা model-এর মুখের কথায় না, নিরাপদ জায়গা থেকে জানতে পারবেন।
- Tool poisoning আক্রমণ চিনতে আর আটকাতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`agent.py`](agent.py) | The agent loop of chapter 20, with its tools coming from MCP servers. |
| [`canteen_server.py`](canteen_server.py) | A second server, written by someone else. |
| [`client.py`](client.py) | A small MCP client: list what a server offers, or call one tool. |
| [`fake_login.py`](fake_login.py) | A stand-in for the login service, for this exercise only. |
| [`hr.py`](hr.py) | Leave records of a fictional university. |
| [`leave_server.py`](leave_server.py) | MCP server for leave questions. |
| [`measure.py`](measure.py) | Ask every question and record tool calls. |
| [`pins.py`](pins.py) | Remember exactly which tool definitions a person has read and approved. |
| [`test_ch22.py`](test_ch22.py) | Test |
| [`tokens.py`](tokens.py) | Check access tokens. |
| [`questions.jsonl`](questions.jsonl), [`request.json`](request.json), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |
| [`runs/clean.jsonl`](runs/clean.jsonl), [`runs/poisoned-pinned.jsonl`](runs/poisoned-pinned.jsonl), [`runs/poisoned.jsonl`](runs/poisoned.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch22
python -m pip install -r requirements.txt
```

```bash
python client.py list
```

```bash
python client.py call leave_balance '{}'
python client.py call leave_balance '{"employee_id": "2208"}'
```

```bash
python fake_login.py 2201 http://127.0.0.1:8000/mcp > token.txt
python leave_server.py --http &
export MCP_URL=http://127.0.0.1:8000/mcp MCP_TOKEN=$(cat token.txt)
python client.py call leave_balance '{"employee_id": "2208"}'
```

```bash
python agent.py approve
python agent.py ask "আমার আর কত দিন casual leave বাকি আছে?"
```

## শুধু test

```bash
python run_tests.py ch22        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 05-nightly-sync](../../projects/05-nightly-sync/)-এ।
