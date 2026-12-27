# অধ্যায় ৩৮: দ্রুত prototype

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- একটা idea-র সবচেয়ে বড় ঝুঁকিটা এক বাক্যে লিখতে পারবেন।
- কোনটা বাদ দেবেন আর কোনটা কখনো বাদ দেবেন না, ঠিক করতে পারবেন।
- দুটো ছোট file-এ customer-এর আসল DOCX, scan আর Excel থেকে source-সহ answer দেখাতে পারবেন।
- একই code গোছানো আর অগোছালো data-তে চালিয়ে ফারাকটা মাপতে পারবেন।
- পাঁচ দিনের plan বানাতে, আর দুঃসংবাদ তাড়াতাড়ি জানাতে পারবেন।
- Prototype-কে production-এ ঢুকে পড়া থেকে আটকাতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`make_docs.py`](make_docs.py) | Makes two folders with the same facts: tidy/ (what people send for a demo) and real/ (what is really on the shared drive). |
| [`poc.py`](poc.py) | PROTOTYPE. One question: can it answer from the customer's own files, with the source? Not for real users: no login, no permissions, no log. |
| [`read_files.py`](read_files.py) | Text from the customer's files. |
| [`test_ch38.py`](test_ch38.py) | Test |
| [`.gitignore`](.gitignore), [`plan.md`](plan.md), [`questions.jsonl`](questions.jsonl), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |
| [`real/IT_Runbook_FINAL_v7.docx`](real/IT_Runbook_FINAL_v7.docx), [`real/IT_Runbook_v5_OLD.docx`](real/IT_Runbook_v5_OLD.docx), [`real/oncall.xlsx`](real/oncall.xlsx), [`real/printer guide scan.pdf`](real/printer%20guide%20scan.pdf) | Data, prompt বা configuration |
| [`tidy/runbook.md`](tidy/runbook.md) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> প্রথমবার বড় একটি embedding model নামবে, তাই সময় লাগে। শুধু test চালাতে model লাগে না।

> OCR-এর জন্য `tesseract` লাগে: `sudo apt install tesseract-ocr tesseract-ocr-ben poppler-utils`। `poc.py` চালাতে `OPENAI_API_KEY` ও `MODEL` লাগে।

```bash
cd code/ch38
python -m pip install -r requirements.txt
python -m pytest -q
```

```bash
python poc.py build tidy --simple && python poc.py test
python poc.py build real --simple && python poc.py test
```

```bash
python poc.py build real && python poc.py test
```

## শুধু test

```bash
python run_tests.py ch38        # repo-র মূল folder থেকে
```
