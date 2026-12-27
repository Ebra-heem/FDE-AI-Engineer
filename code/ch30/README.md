# অধ্যায় ৩০: Fine-tuning-এর সিদ্ধান্ত

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- একটি সমস্যা জ্ঞানের ঘাটতি, আচরণের ঘাটতি না হিসাবের ভুল, আলাদা করতে পারবেন।
- Prompt, RAG ও fine-tuning-এর ক্রম প্রমাণসহ ব্যাখ্যা করতে পারবেন।
- তথ্য শেখাতে fine-tuning কেন ঝুঁকিপূর্ণ, নিজে চালিয়ে দেখাতে পারবেন।
- LoRA কী করে, ৩০ লাইনের code দিয়ে বুঝবেন।
- গ্রাহকের সামনে রাখার মতো একটি সিদ্ধান্তপত্র লিখতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`bigger.py`](bigger.py) | The same two tests for a bigger model that nobody trained. |
| [`decide.py`](decide.py) | Read a decision sheet and name the next step. |
| [`experiment.py`](experiment.py) | Teach a small model facts, then a habit, and measure both. |
| [`lora.py`](lora.py) | LoRA in plain PyTorch: freeze the model, train two thin matrices beside it. |
| [`make_data.py`](make_data.py) | Write the training and test files. |
| [`test_ch30.py`](test_ch30.py) | Tests that need no download. |
| [`data/facts_test.jsonl`](data/facts_test.jsonl), [`data/facts_train.jsonl`](data/facts_train.jsonl), [`data/refusals_test.jsonl`](data/refusals_test.jsonl), [`data/refusals_train.jsonl`](data/refusals_train.jsonl), [`data/tickets_test.jsonl`](data/tickets_test.jsonl), [`data/tickets_train.jsonl`](data/tickets_train.jsonl) | Data, prompt বা configuration |
| [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |
| [`results/bigger.json`](results/bigger.json), [`results/facts.json`](results/facts.json), [`results/refusals.json`](results/refusals.json), [`results/tickets.json`](results/tickets.json) | Data, prompt বা configuration |
| [`sheets/1-university-rules.json`](sheets/1-university-rules.json), [`sheets/2-dates-and-days.json`](sheets/2-dates-and-days.json), [`sheets/3-courier-codes.json`](sheets/3-courier-codes.json), [`sheets/4-newspaper-voice.json`](sheets/4-newspaper-voice.json) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> প্রথমবার বড় একটি model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

```bash
cd code/ch30
python -m pip install -r requirements.txt
python -m pytest -q                 # no download needed
python decide.py sheets/*.json
python make_data.py
python experiment.py tickets 8      # downloads the model the first time
python experiment.py facts 12
python experiment.py refusals 12
python bigger.py
```

## শুধু test

```bash
python run_tests.py ch30        # repo-র মূল folder থেকে
```
