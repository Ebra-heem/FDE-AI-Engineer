# Project 02: Cheap router

**আগে পড়ুন:** [অধ্যায় ৬](../../code/ch06/), [অধ্যায় ৭](../../code/ch07/) ও [অধ্যায় ৮](../../code/ch08/)

## সমস্যা

সওদাঘরে প্রতিদিন গ্রাহকের বার্তা পাঁচ ভাগে ভাগ করতে হয়: `delivery`, `refund`, `payment`, `product`, `other`। ছোট model-এর এক call-এর দাম ১, বড় model-এর ১২। ছোটটি সস্তা কিন্তু ভুল বেশি; সে উত্তরের সঙ্গে নিজের confidence জানায়।

"Order koi?" ধরনের বার্তা বারবার আসে, কখনো বড় হাতের অক্ষরে, কখনো বাড়তি space-এ।

## আপনার কাজ

1. `choose_threshold()`: tuning set দেখে সবচেয়ে সস্তা threshold বের করুন, যেখানে accuracy লক্ষ্যে পৌঁছায়।
2. `classify_all()`: আগে ছোট model, confidence কম হলে বড় model। Rate limit হলে অপেক্ষা, credit শেষ হলে সঙ্গে সঙ্গে থামা।

| সীমা | মান |
|---|---|
| নতুন ৬০০ বার্তায় accuracy | অন্তত ৯৩% |
| খরচ | সব বড় model-এ দেওয়ার ৩৫%-এর মধ্যে |
| ১ লাখ row-তে threshold খোঁজা | ৩ সেকেন্ডের কম |
| একই কথার বার্তা | একবারই জিজ্ঞাসা |

## মাপ

```text
             accuracy    cost  large calls
small only      90.2%     600            0
large only      96.3%   7,200          600
your router     94.7%     850           40
```

বড় model-এর তুলনায় প্রায় ১.৭ পয়েন্ট accuracy কমেছে, খরচ কমেছে প্রায় ৮৮%। এই বিনিময় ঠিক কি না, সেটি গ্রাহকের সিদ্ধান্ত।

## ইঙ্গিত

<details><summary>ইঙ্গিত ১: cache</summary>

`" ".join(text.lower().split())` হলো key। তবে `"human"` ফল cache করবেন না; model একটু পরেই ফিরতে পারে।
</details>

<details><summary>ইঙ্গিত ২: দ্রুত threshold</summary>

Threshold এক ধাপ নামালে শুধু সেই confidence-এর row-গুলোর উত্তর বদলায়। তাই confidence অনুযায়ী একবার sort করে, মোট সঠিকের সংখ্যাটি ধাপে ধাপে হালনাগাদ করুন। সমান confidence-এর row একসঙ্গে সরাতে হবে।
</details>

<details><summary>ইঙ্গিত ৩: retry</summary>

তৃতীয়বার ব্যর্থ হওয়ার পরে আর `sleep` করার মানে নেই। আর `OutOfCredit` ধরবেনই না।
</details>

## ভেবে দেখুন

- Threshold tuning set-এ অন্তত ৯৫% দিয়েছিল, নতুন data-তে ৯৪.৭%। কেন এক হয় না?
- `refund` ভুল করে `other` হওয়া আর `other` ভুল করে `refund` হওয়া কি সমান ক্ষতির? প্রতি label-এ আলাদা threshold দিলে কী লাভ?
- এই data-তে confidence বেশ কাজের। আসল model-এর confidence যে কাজের, সেটি কীভাবে যাচাই করবেন?
