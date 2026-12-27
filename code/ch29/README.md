# অধ্যায় ২৯: RAG-এর মান মাপা

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- Model ছাড়াই search-এর মান মাপতে পারবেন: hit rate@k, recall@k, MRR।
- Faithfulness আর correctness-এর তফাত example দিয়ে বোঝাতে পারবেন।
- প্রতিটা failure-কে একটা কারণে ফেলতে পারবেন।
- Faithfulness-এর একজন model-বিচারককে মানুষের সঙ্গে মিলিয়ে দেখতে পারবেন।
- Customer-এর জন্য এমন report লিখতে পারবেন, যেখানে সংখ্যা একা দাঁড়িয়ে থাকে না।

## File

| File | কাজ |
|---|---|
| [`answer_all.py`](answer_all.py) | Answer every golden question from the saved passages, once. |
| [`faithful.py`](faithful.py) | Ask a judge model whether every statement of an answer is in its passages. |
| [`scorecard.py`](scorecard.py) | Put both layers side by side, name the cause of every failure, and report. |
| [`search_score.py`](search_score.py) | Score the search step alone. |
| [`test_ch29.py`](test_ch29.py) | Tests that need no model. |
| [`answers-hybrid.jsonl`](answers-hybrid.jsonl), [`answers-rerank.jsonl`](answers-rerank.jsonl), [`bar.json`](bar.json), [`faithful-hybrid.jsonl`](faithful-hybrid.jsonl), [`faithful-rerank.jsonl`](faithful-rerank.jsonl), [`faithful.txt`](faithful.txt), [`hits-hybrid.jsonl`](hits-hybrid.jsonl), [`hits-rerank.jsonl`](hits-rerank.jsonl), [`people.jsonl`](people.jsonl), [`report.md`](report.md), [`requirements.txt`](requirements.txt), [`search_results.json`](search_results.json), [`two_part.jsonl`](two_part.jsonl) | Data, prompt বা configuration |
| [`results/faithful_v1-rerank.jsonl`](results/faithful_v1-rerank.jsonl), [`results/faithful_v1.txt`](results/faithful_v1.txt), [`results/faithful_v2.txt`](results/faithful_v2.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

```bash
cd code/ch29
python -m pip install -r requirements.txt
export PYTHONPATH="../ch25:../ch17:../ch16:../ch13:../ch06"
python -m pytest -q                      # no model needed
python scorecard.py hybrid rerank        # our saved answers

export MODEL=your-model JUDGE_MODEL=your-judge
python search_score.py                   # layer 1, three searches
python search_score.py --save rerank 4   # keep the passages of one of them
python answer_all.py rerank              # write the answers
# read the answers, write your verdicts in people.jsonl
python faithful.py rerank && python faithful.py --audit
```

## শুধু test

```bash
python run_tests.py ch29        # repo-র মূল folder থেকে
```

**অনুশীলন:** এই অধ্যায়ের ধারণা কাজে লাগে [project 06-release-gate](../../projects/06-release-gate/)-এ।
