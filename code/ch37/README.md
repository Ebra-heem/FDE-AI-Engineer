# অধ্যায় ৩৭: Discovery ও scoping

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- একটা idea-কে pain, data আর number, এই তিন test-এ ফেলতে পারবেন।
- যে কাজে AI লাগবে না, সেটা চিনে বলতে পারবেন।
- এমন interview নিতে পারবেন যেখানে মানুষ আসল কাজটা দেখান, স্বপ্নটা না।
- Data হাতে পাওয়ার দিনেই এক minute-এ তার অবস্থা দেখতে পারবেন।
- “না” বলতে পারবেন এমনভাবে, যাতে সামনের মানুষটা অপমানিত না হন।
- এক পাতার একটা scope লিখতে পারবেন, যেখানে কী **হবে না** সেটাও লেখা।

## File

| File | কাজ |
|---|---|
| [`data_check.py`](data_check.py) | First look at an export, on the day you get it. |
| [`extract.py`](extract.py) | Find the words in the interview notes that answer our five questions. |
| [`make_tickets.py`](make_tickets.py) | Makes tickets.csv, a made-up export with the usual dirt in it. |
| [`pick.py`](pick.py) | Three tests for each idea: pain, data, number. |
| [`test_ch37.py`](test_ch37.py) | Test |
| [`ideas.json`](ideas.json), [`interview.md`](interview.md), [`notes.json`](notes.json), [`parking-lot.md`](parking-lot.md), [`quotes.json`](quotes.json), [`requirements.txt`](requirements.txt), [`scope.md`](scope.md), [`tickets.csv`](tickets.csv) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> `extract.py` চালাতে `OPENAI_API_KEY` ও `MODEL` লাগে। বাকিগুলো model ছাড়াই চলে।

```bash
cd code/ch37
python -m pip install -r requirements.txt
python -m pytest -q
```

```bash
python extract.py notes.json quotes.json
```

```bash
python pick.py ideas.json
```

```bash
python make_tickets.py          # our made-up export, only for practice
python data_check.py tickets.csv
```

## শুধু test

```bash
python run_tests.py ch37        # repo-র মূল folder থেকে
```
