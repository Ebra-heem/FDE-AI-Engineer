# অনুশীলন project

ছয়টি ছোট project। প্রতিটিতে একটি বাস্তব সমস্যা, একটি সরল কিন্তু অদক্ষ সমাধান, আর একটি **মাপা সীমা** আছে। Code শুধু চললেই হবে না; কম model call, কম token, কম সময়ে সঠিক কাজটি করতে হবে।

API key, internet বা GPU লাগে না। Model, API ও payment-এর জায়গায় ছোট stand-in আছে। সব প্রতিষ্ঠান ও data কাল্পনিক।

| Project | আগে পড়ুন | মূল কৌশল | সরল সমাধান | Reference সমাধান |
|---|---|---|---|---|
| [01 Notice batcher](01-notice-batcher/) | অধ্যায় ১–৫ | Bin packing, binary search | ২৩৯টি request | ২৩টি request |
| [02 Cheap router](02-cheap-router/) | অধ্যায় ৬–৯ | Cache, cascade, sorted sweep | খরচ ৭,২০০ | খরচ ৮৫০ |
| [03 Refund desk](03-refund-desk/) | অধ্যায় ১০–১২ | Validation, idempotency | ২১টি call, ৩২,৭৮০ টাকা | ১২টি call, ৫,৮৯০ টাকা |
| [04 Hospital search](04-hospital-search/) | অধ্যায় ১৩–১৯ | Inverted index, permission filter | প্রশ্নে প্রায় ২৯ ms | প্রশ্নে প্রায় ০.০২ ms |
| [05 Nightly sync](05-nightly-sync/) | অধ্যায় ২০–২৪ | Hash diff, atomic update | ৩৫,০০০ embedding | ৫,১৫৭ embedding |
| [06 Release gate](06-release-gate/) | অধ্যায় ২৫–২৯ | Early stopping, regression | ১২০টি call | ৪২–৪৩টি call |

সংখ্যাগুলো প্রতিটি folder-এর `measure.py` থেকে নেওয়া। সময়ের সংখ্যা আপনার computer-এ আলাদা হবে।

## যেভাবে কাজ করবেন

1. README পড়ে সমস্যাটি নিজের ভাষায় দুই বাক্যে লিখুন।
2. `starter.py`-এর function-গুলো পূরণ করুন। প্রথমে সরল সমাধান, তারপর দ্রুত সমাধান।
3. Test চালান। শুরুতে সব test ব্যর্থ হবে, সেটিই স্বাভাবিক।
4. `measure.py` দিয়ে লাভ মাপুন।
5. আটকে গেলে README-র ইঙ্গিত একটি করে খুলুন। `solution/` দেখুন সবার শেষে।

```bash
python -m pip install pytest
cd projects/01-notice-batcher
python -m pytest -q                 # আপনার starter.py
python measure.py                   # আপনার সমাধানের মাপ
SOLUTION=1 python -m pytest -q      # reference সমাধান
SOLUTION=1 python measure.py
```

Windows PowerShell-এ: `$env:SOLUTION=1; python -m pytest -q`, পরে `Remove-Item Env:SOLUTION`।

`test_*.py`, data ও stand-in file বদলাবেন না। Python 3.13 দিয়ে পরীক্ষা করা হয়েছে।

## দক্ষ সমাধান খোঁজার পাঁচটি প্রশ্ন

1. এই কাজটি কি model ছাড়াই করা যায়?
2. একই কাজ কি দুবার করছি?
3. প্রতিটি item-এর জন্য কি সব item দেখছি?
4. বাড়তি call-টি কি সিদ্ধান্ত বদলাতে পারে?
5. মাঝপথে ভাঙলে আবার চালানো কি নিরাপদ?

## এর পরে: তিনটি capstone

এই ছয়টি শেষ হলে বইয়ের শেষ পর্বের তিনটি বড় project করুন। এগুলোর পুরো code দেওয়া আছে, তাই আগে নিজে বানিয়ে পরে মিলিয়ে দেখুন।

- [Internal documents Q&A](../code/ch42/) (অধ্যায় ৪২)
- [Evals-সহ support assistant](../code/ch43/) (অধ্যায় ৪৩)
- [পুরো একটি engagement](../code/ch44/) (অধ্যায় ৪৪)
