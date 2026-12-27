# অধ্যায় ৩৬: Security, PII ও deployment

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- একটা prompt-এ কী কী বাইরে যায়, তার data-flow document বানাতে পারবেন।
- Phone, NID, card, নাম আর ঠিকানা ঢেকে পাঠাতে, আর answer-এ আবার বসিয়ে দিতে পারবেন।
- ঢাকার পরও কী বেরিয়ে যায়, সেটা মেপে বলতে পারবেন।
- Hosted, VPC আর on-premises-এর মধ্যে data দেখে বাছতে পারবেন।
- API key আর container এমনভাবে সাজাতে পারবেন যে একটা দরজা ছাড়া বাইরে যাওয়ার পথ থাকে না।
- Security review-তে প্রমাণ হাতে নিয়ে ঢুকতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`gateway.py`](gateway.py) | The only door to the outside. |
| [`leaks.py`](leaks.py) | What still leaves after each step? Usage: python leaks.py messages.jsonl [found.json] |
| [`names.py`](names.py) | Names and addresses have no shape. |
| [`redact.py`](redact.py) | Replace private data with numbered placeholders, and put it back in the answer. |
| [`test_ch36.py`](test_ch36.py) | Test |
| [`.gitignore`](.gitignore), [`Dockerfile`](Dockerfile), [`compose.yaml`](compose.yaml), [`data-flow.md`](data-flow.md), [`formats.json`](formats.json), [`found.json`](found.json), [`messages.jsonl`](messages.jsonl), [`new_found.json`](new_found.json), [`new_messages.jsonl`](new_messages.jsonl), [`requirements.txt`](requirements.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

> `gateway.py` চালানোর আগে `code/ch36/secrets/` folder বানিয়ে `service_token.txt` ও `openai_key.txt` রাখুন, আর `gateway.py`-এর শুরুতে লেখা environment variable-গুলো দিন। `secrets/` Git-এ যায় না।

```bash
cd code/ch36
python -m pip install -r requirements.txt
python -m pytest -q
```

```bash
python redact.py "আমি রহিমা, order SD-10233, ফোন ০১৭১২-৩৪৫৬৭৮, bill 12500"
```

```bash
python leaks.py messages.jsonl
```

```bash
export SERVICE_TOKEN_FILE=secrets/service_token.txt
export OPENAI_API_KEY_FILE=secrets/openai_key.txt
uvicorn gateway:app --port 8000

# in another terminal
curl -s http://127.0.0.1:8000/v1/reply \
    -H "Authorization: Bearer $(cat secrets/service_token.txt)" \
    -H "Content-Type: application/json" \
    -d '{"app": "web_chat", "text": "আমি রহিমা খাতুন, আমার order SD-10233 এখনো আসেনি। ফোন ০১৭১২-৩৪৫৬৭৮"}'
```

## শুধু test

```bash
python run_tests.py ch36        # repo-র মূল folder থেকে
```
