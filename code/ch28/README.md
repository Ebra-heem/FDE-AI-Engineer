# অধ্যায় ২৮: Prompt regression testing

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Prompt-এর regression কেন চোখে পড়ে না, বুঝিয়ে বলতে পারবেন।
- এক command-এ পরীক্ষা চালিয়ে তুলনা করার মতো score sheet বানাতে পারবেন।
- এমন gate লিখতে পারবেন, যেটা মোট score সমান থাকলেও নতুন ভাঙা প্রশ্ন ধরে।
- Result-এর স্বাভাবিক ওঠানামা মেপে gate কতটা কড়া হবে, ঠিক করতে পারবেন।
- GitHub Actions-এ gate বসাতে পারবেন, secret, fork আর খরচের কথা মাথায় রেখে।
- Laravel project-এ নিশ্চিত করতে পারবেন, যে prompt মাপা হয়েছে সেটাই release হচ্ছে।

## File

| File | কাজ |
|---|---|
| [`evaluate.py`](evaluate.py) | Ask a prompt every golden question, grade the answers, write one score sheet. |
| [`gate.py`](gate.py) | Decide whether a new prompt may be merged, from two score sheets. |
| [`laravel/PromptReleaseTest.php`](laravel/PromptReleaseTest.php) | Laravel test |
| [`laravel/assistant.php`](laravel/assistant.php) | Laravel অংশ |
| [`test_ch28.py`](test_ch28.py) | Tests that need no model. |
| [`.github/CODEOWNERS`](.github/CODEOWNERS) | Data, prompt বা configuration |
| [`.github/workflows/laravel-release.yml`](.github/workflows/laravel-release.yml), [`.github/workflows/prompt-gate.yml`](.github/workflows/prompt-gate.yml) | Data, prompt বা configuration |
| [`answers/v4-again.jsonl`](answers/v4-again.jsonl), [`answers/v4.jsonl`](answers/v4.jsonl), [`answers/v5.jsonl`](answers/v5.jsonl), [`answers/v6.jsonl`](answers/v6.jsonl) | Data, prompt বা configuration |
| [`baseline.json`](baseline.json), [`gate.json`](gate.json), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |
| [`prompts/live.txt`](prompts/live.txt), [`prompts/v4.txt`](prompts/v4.txt), [`prompts/v5.txt`](prompts/v5.txt), [`prompts/v6.txt`](prompts/v6.txt) | Data, prompt বা configuration |
| [`sheets/v4-again.json`](sheets/v4-again.json), [`sheets/v4.json`](sheets/v4.json), [`sheets/v5.json`](sheets/v5.json), [`sheets/v6.json`](sheets/v6.json) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch28
python -m pip install -r requirements.txt
export PYTHONPATH="../ch06:../ch25:../ch26"
python -m pytest -q                              # no model needed
python gate.py baseline.json sheets/v5.json      # our saved sheets
echo $?
export MODEL=your-model
python evaluate.py prompts/live.txt --name live  # your own baseline
cp sheets/live.json baseline.json
cp prompts/v5.txt prompts/live.txt               # the change to test
python evaluate.py prompts/live.txt --name candidate
python gate.py baseline.json sheets/candidate.json
```

## শুধু test

```bash
python run_tests.py ch28        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 06-release-gate](../../projects/06-release-gate/)-এ।
