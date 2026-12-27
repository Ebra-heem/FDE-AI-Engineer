# অধ্যায় ৯: Prompt যখন production-এ

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Prompt-কে Git-এ file হিসেবে রেখে history, diff আর rollback দেখাতে পারবেন।
- এক commit-এ একটা নিয়ম বদলে সহজেই বের করতে পারবেন কোন বদলে কী ভাঙল।
- Approval ছাড়া বদলানো prompt যেন চালুই না হয়, code দিয়ে সেটা আটকাতে পারবেন।
- Model-এর version বেঁধে রাখতে, আর গুছিয়ে নতুন version-এ যেতে পারবেন।
- Regression set চালিয়ে পুরোনো আর নতুনটা পাশাপাশি তুলনা করতে পারবেন।
- Policy-র প্রশ্নগুলো customer-এর ঠিক মানুষটার কাছে নিয়ে যেতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`git_demo.sh`](git_demo.sh) | Show one-rule commits, history and undo in a throwaway repository. |
| [`mock_server.py`](mock_server.py) | Two scripted "models" that show what drift looks like. |
| [`prompt_store.py`](prompt_store.py) | Load released prompts, and record a release after someone approves it. |
| [`replay.py`](replay.py) | Compare the live release with a candidate on the regression set. |
| [`test_ch09.py`](test_ch09.py) | Test |
| [`candidate.txt`](candidate.txt), [`regression_set.jsonl`](regression_set.jsonl) | Data, prompt বা configuration |
| [`prompts/release.json`](prompts/release.json), [`prompts/support_reply.txt`](prompts/support_reply.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> `release` ধাপের পরে `prompts/` বদলে যাবে। আগের অবস্থায় ফিরতে: `git checkout -- prompts/`

```bash
cd code/ch09
export PYTHONPATH=../ch06
python prompt_store.py show support_reply
```

```bash
python mock_server.py        # first terminal

export OPENAI_BASE_URL="http://127.0.0.1:8092/v1"   # second terminal
export OPENAI_API_KEY="not-a-real-key"
export PYTHONPATH=../ch06
python replay.py support_reply --model mock-2026-11
```

```bash
python replay.py support_reply --model mock-2026-11 --prompt candidate.txt --runs 3
```

```bash
cp candidate.txt prompts/support_reply.txt
python prompt_store.py release support_reply --model mock-2026-11 \
  --approved-by "Head of Support" --reason "Old model retires"
git add prompts/ && git commit -m "Move support reply to mock-2026-11 (old model retires)"
```

```bash
python -m pytest -q
```

## শুধু test

```bash
python run_tests.py ch09        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 02-cheap-router](../../projects/02-cheap-router/)-এ।
