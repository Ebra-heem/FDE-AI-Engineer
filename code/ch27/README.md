# অধ্যায় ২৭: LLM as judge

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- কোথায় শব্দ মেলালেই চলে আর কোথায় বিচারক লাগবে, ঠিক করতে পারবেন।
- চার অংশের একটা judge prompt আর কড়া rubric লিখতে পারবেন।
- বিচারককে মানুষের রায়ের সঙ্গে মিলিয়ে তার ভুলের হার বলতে পারবেন।
- লম্বা লেখা, ভদ্র সুর আর ভেতরে লুকানো instruction-এ বিচারক কতটা টলে, পরীক্ষা করতে পারবেন।
- Customer-কে দেওয়া score-এ বিচারকের হাত কতটা, বুঝিয়ে বলতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`audit.py`](audit.py) | Grade the grader: run it on answers whose verdict people already know. |
| [`grade_runs.py`](grade_runs.py) | Grade the saved answers of chapter 26 with the judge. |
| [`judge.py`](judge.py) | Let a model grade a free-text answer against an approved reference answer. |
| [`test_ch27.py`](test_ch27.py) | Tests that need no model. |
| [`requirements.txt`](requirements.txt), [`rubric.txt`](rubric.txt), [`samples.jsonl`](samples.jsonl), [`traps.jsonl`](traps.jsonl), [`verdicts.jsonl`](verdicts.jsonl) | Data, prompt বা configuration |
| [`results/README.md`](results/README.md), [`results/loose_no_reference.jsonl`](results/loose_no_reference.jsonl), [`results/loose_with_reference.jsonl`](results/loose_with_reference.jsonl), [`results/rubric_steps.txt`](results/rubric_steps.txt), [`results/scale.txt`](results/scale.txt), [`results/steps.jsonl`](results/steps.jsonl), [`results/strict.jsonl`](results/strict.jsonl), [`results/verdict_first.jsonl`](results/verdict_first.jsonl) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch27
python -m pip install -r requirements.txt
export PYTHONPATH="../ch25" JUDGE_MODEL=your-small-model
python judge.py "fee dite 3 week late, koto fine ashbe?" "৬০০ টাকা" "৫০০ টাকা লাগবে।"
python audit.py samples.jsonl --words     # the word checker, no model needed
python audit.py samples.jsonl
python audit.py traps.jsonl
python grade_runs.py v4-tune
```

## শুধু test

```bash
python run_tests.py ch27        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 06-release-gate](../../projects/06-release-gate/)-এ।
