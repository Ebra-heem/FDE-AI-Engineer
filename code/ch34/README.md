# অধ্যায় ৩৪: Latency ও streaming

এই folder-এ বইয়ের এই অধ্যায়ের সব source code আছে।

## যা শিখবেন

- আসল সময় আর user যে সময়টা টের পায়, দুটো আলাদা করে মাপতে পারবেন।
- Model থেকে browser পর্যন্ত একটা answer লেখার সঙ্গে সঙ্গে দেখাতে পারবেন।
- SDK-র `timeout` আসলে কী মাপে, আর কী মাপে না, জানবেন।
- Fallback model কখন ডাকা যায় আর কখন যায় না, ঠিক করতে পারবেন।
- Timeout-এর পর একই কাজ যেন দুবার না হয়, সেটা নিশ্চিত করতে পারবেন।

## File

| File | কাজ |
|---|---|
| [`app.py`](app.py) | Send an answer to the browser while it is being written. |
| [`breaker.py`](breaker.py) | Stop asking a model that is clearly down, and look again after a while. |
| [`laravel/AnswerStreamController.php`](laravel/AnswerStreamController.php) | Laravel অংশ |
| [`laravel/ask.blade.php`](laravel/ask.blade.php) | Laravel অংশ |
| [`measure.py`](measure.py) | First word, first complete sentence and whole answer, in seconds. |
| [`once.py`](once.py) | Do an action once, even when the same request arrives again. |
| [`percentiles.py`](percentiles.py) | Choose a deadline from the waits in your own log. |
| [`slow_model.py`](slow_model.py) | A stand-in for a model API that is slow in ways you can choose. |
| [`talk.py`](talk.py) | Words from a model, with a deadline for every kind of waiting and a spare model. |
| [`test_ch34.py`](test_ch34.py) | Test |
| [`timeouts.py`](timeouts.py) | What does timeout=2 really mean? Start slow_model.py first. |
| [`try_modes.py`](try_modes.py) | Put each kind of bad day in the place of the main model. |
| [`once.sql`](once.sql), [`requirements.txt`](requirements.txt), [`rules.txt`](rules.txt), [`waits.txt`](waits.txt) | Data, prompt বা configuration |
| [`results/measure.txt`](results/measure.txt), [`results/modes.txt`](results/modes.txt), [`results/timeouts.txt`](results/timeouts.txt) | Data, prompt বা configuration |

## চালানোর ধাপ

বইয়ের ক্রম অনুযায়ী। প্রথম `cd` repo-র মূল folder থেকে; পরের command-গুলো সেই folder-এই চালান।

```bash
cd code/ch34
python -m pip install -r requirements.txt
python -m pytest -q
uvicorn slow_model:app --port 8100       # first terminal
python timeouts.py                       # second terminal
python try_modes.py
```

```bash
python percentiles.py waits.txt
```

## শুধু test

```bash
python run_tests.py ch34        # repo-র মূল folder থেকে
```
