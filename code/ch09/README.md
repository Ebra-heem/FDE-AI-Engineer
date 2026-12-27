# অধ্যায় ৯: Production-এ prompt

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Prompt-কে Git-এ file হিসেবে রেখে ইতিহাস, পার্থক্য ও rollback দেখাতে পারবেন।
- এক commit-এ এক নিয়ম বদলে ভুলের কারণ আলাদা করতে পারবেন।
- অনুমোদন ছাড়া বদলানো prompt চালু হওয়া code দিয়ে ঠেকাতে পারবেন।
- Model-এর নির্দিষ্ট version বেঁধে নতুন version-এ যাওয়ার পরিকল্পনা করতে পারবেন।
- Regression set চালিয়ে পুরোনো ও নতুনের তুলনা করতে পারবেন।
- System prompt-এর নীতিগত প্রশ্নগুলো গ্রাহকের সঠিক মালিকের কাছে নিতে পারবেন।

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
