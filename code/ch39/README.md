# অধ্যায় ৩৯: Demo ও প্রত্যাশা

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- “কতটা accurate?” প্রশ্নের এমন উত্তর দিতে পারবেন যেটা ছয় মাস পরেও সত্যি থাকবে।
- AI-কে তুলনা করতে পারবেন আজকের কাজের সঙ্গে, নিখুঁত একটা কল্পনার সঙ্গে না।
- ১৫ minute-এর demo script লিখতে, আর সকালে সেটার মহড়া চালাতে পারবেন।
- এমন প্রশ্ন ইচ্ছে করে দেখাতে পারবেন যেটার উত্তর system দেবে না।
- অসতর্ক কথা চিনতে, আর মুখ ফসকে গেলে একই দিনে শুধরে নিতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`accuracy.py`](accuracy.py) | What may we say about a score? python accuracy.py RIGHT TOTAL [TODAY_RIGHT TODAY_TOTAL] |
| [`rehearse.py`](rehearse.py) | On the morning of the demo: ask every question again, against the same data. |
| [`test_ch39.py`](test_ch39.py) | Test |
| [`.gitignore`](.gitignore), [`demo-script.md`](demo-script.md), [`demo.json`](demo.json), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> `rehearse.py` অধ্যায় ৩৮-এর `poc.py` ও তার বানানো `store.json` ব্যবহার করে। তাই আগে [`code/ch38`](../ch38/)-এর dependency install করে `python poc.py build real` চালান।

```bash
cd code/ch39
python -m pip install -r requirements.txt
python -m pytest -q
```

```bash
python accuracy.py 17 20 14 20
```

```bash
python rehearse.py ../ch38 demo.json
```

## শুধু test

```bash
python run_tests.py ch39        # repo-র মূল folder থেকে
```
