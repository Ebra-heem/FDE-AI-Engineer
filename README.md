# FDE AI Engineer

AI Forward Deployed Engineering নিয়ে বাংলা বইয়ের source code, আর নিজে সমাধান করার জন্য অনুশীলন project।

- **[`code/`](code/)**: বইয়ের ৪৪টি অধ্যায়ের সব code, অধ্যায় অনুযায়ী।
- **[`projects/`](projects/)**: ছয়টি project। প্রতিটিতে সমস্যা, starter code, test, ইঙ্গিত ও reference সমাধান আছে।
- **[`templates/`](templates/)**: নিজের কাজে ব্যবহারের চারটি ফাঁকা template: scope, evaluation report, runbook ও handoff।

## শুরু করুন

Python 3.13 দিয়ে পরীক্ষা করা হয়েছে।

```bash
git clone https://github.com/Ebra-heem/FDE-AI-Engineer.git
cd FDE-AI-Engineer
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements-test.txt
python run_tests.py
```

API key লাগে না। PostgreSQL, Redis বা PyTorch না থাকলে তাদের test skip হয়। একটি অধ্যায় চালাতে: `python run_tests.py ch07`।

আসল model ব্যবহার করতে `OPENAI_API_KEY` ও `MODEL` environment variable দিন। Key কখনো code-এ বা Git-এ রাখবেন না।

## অধ্যায়


### পর্ব ১: FDE পরিচিতি ও AI Fundamentals

| অধ্যায় | বিষয় | Code |
|---|---|---|
| ১ | FDE আসলে কী করে | [`code/ch01`](code/ch01/) |
| ২ | একটা engagement শুরু থেকে শেষ | [`code/ch02`](code/ch02/) |
| ৩ | LLM ভেতরে ভেতরে কী করে | [`code/ch03`](code/ch03/) |
| ৪ | Token, context আর টাকার হিসাব | [`code/ch04`](code/ch04/) |

### পর্ব ২: Python, API ও Prompt Engineering

| অধ্যায় | বিষয় | Code |
|---|---|---|
| ৫ | যতটুকু Python লাগে, ঠিক ততটুকু | [`code/ch05`](code/ch05/) |
| ৬ | Code থেকে LLM-কে call করা | [`code/ch06`](code/ch06/) |
| ৭ | কোন model নেবেন | [`code/ch07`](code/ch07/) |
| ৮ | Prompt লেখা শেখা, একদম গোড়া থেকে | [`code/ch08`](code/ch08/) |
| ৯ | Prompt যখন production-এ | [`code/ch09`](code/ch09/) |
| ১০ | Structured output, মানে program পড়তে পারে এমন answer | [`code/ch10`](code/ch10/) |
| ১১ | Tool calling, model চাইবে আর code চালাবে | [`code/ch11`](code/ch11/) |
| ১২ | Conversation-এর memory আসলে কোথায় থাকে | [`code/ch12`](code/ch12/) |

### পর্ব ৩: Embeddings, Vector Search ও RAG

| অধ্যায় | বিষয় | Code |
|---|---|---|
| ১৩ | Embeddings, শব্দ না মিললেও মানে মেলানো | [`code/ch13`](code/ch13/) |
| ১৪ | Vector search | [`code/ch14`](code/ch14/) |
| ১৫ | RAG pipeline | [`code/ch15`](code/ch15/) |
| ১৬ | Office-এর document chunking | [`code/ch16`](code/ch16/) |
| ১৭ | Retrieval-এর quality | [`code/ch17`](code/ch17/) |
| ১৮ | Citation ও grounding | [`code/ch18`](code/ch18/) |
| ১৯ | Permission মেনে retrieval | [`code/ch19`](code/ch19/) |

### পর্ব ৪: Agents, MCP ও Enterprise Integration

| অধ্যায় | বিষয় | Code |
|---|---|---|
| ২০ | Agents | [`code/ch20`](code/ch20/) |
| ২১ | Multi-step agent | [`code/ch21`](code/ch21/) |
| ২২ | Model Context Protocol (MCP) | [`code/ch22`](code/ch22/) |
| ২৩ | Customer-এর API-তে জোড়া লাগানো | [`code/ch23`](code/ch23/) |
| ২৪ | Customer-এর system থেকে তথ্য আনা | [`code/ch24`](code/ch24/) |

### পর্ব ৫: Evaluation, Security ও Production AI

| অধ্যায় | বিষয় | Code |
|---|---|---|
| ২৫ | কেন evaluation | [`code/ch25`](code/ch25/) |
| ২৬ | Golden dataset | [`code/ch26`](code/ch26/) |
| ২৭ | LLM as judge | [`code/ch27`](code/ch27/) |
| ২৮ | Prompt regression testing | [`code/ch28`](code/ch28/) |
| ২৯ | RAG-এর মান মাপা | [`code/ch29`](code/ch29/) |
| ৩০ | Fine-tuning-এর সিদ্ধান্ত | [`code/ch30`](code/ch30/) |
| ৩১ | Guardrails | [`code/ch31`](code/ch31/) |
| ৩২ | Hallucination কমানো | [`code/ch32`](code/ch32/) |
| ৩৩ | খরচ নিয়ন্ত্রণ | [`code/ch33`](code/ch33/) |
| ৩৪ | Latency ও streaming | [`code/ch34`](code/ch34/) |
| ৩৫ | Observability | [`code/ch35`](code/ch35/) |
| ৩৬ | Security, PII ও deployment | [`code/ch36`](code/ch36/) |

### পর্ব ৬: Customer Engagement ও Deployment

| অধ্যায় | বিষয় | Code |
|---|---|---|
| ৩৭ | Discovery ও scoping | [`code/ch37`](code/ch37/) |
| ৩৮ | দ্রুত prototype | [`code/ch38`](code/ch38/) |
| ৩৯ | Demo ও প্রত্যাশা | [`code/ch39`](code/ch39/) |
| ৪০ | Pilot পরিচালনা | [`code/ch40`](code/ch40/) |
| ৪১ | Production rollout ও handoff | [`code/ch41`](code/ch41/) |

### পর্ব ৭: বাস্তব প্রকল্প ও Capstone

| অধ্যায় | বিষয় | Code |
|---|---|---|
| ৪২ | Capstone ১: Internal documents Q&A | [`code/ch42`](code/ch42/) |
| ৪৩ | Capstone ২: Evals-সহ support assistant | [`code/ch43`](code/ch43/) |
| ৪৪ | Capstone ৩: পূর্ণাঙ্গ engagement simulation | [`code/ch44`](code/ch44/) |

পরের অধ্যায়ের code আগের অধ্যায়ের file ব্যবহার করে, যেমন `ch06/llm_client.py`। তাই folder-গুলো একসঙ্গে রাখুন।

## Project

| Project | আগে পড়ুন | কী শিখবেন |
|---|---|---|
| [01 Notice batcher](projects/01-notice-batcher/) | অধ্যায় ১–৫ | কম request-এ বেশি কাজ |
| [02 Cheap router](projects/02-cheap-router/) | অধ্যায় ৬–৯ | সস্তা ও দামি model মিলিয়ে খরচ কমানো |
| [03 Refund desk](projects/03-refund-desk/) | অধ্যায় ১০–১২ | Model-এর ভুলেও টাকা নিরাপদ রাখা |
| [04 Hospital search](projects/04-hospital-search/) | অধ্যায় ১৩–১৯ | দ্রুত, অনুমতি-সচেতন, উৎসসহ search |
| [05 Nightly sync](projects/05-nightly-sync/) | অধ্যায় ২০–২৪ | শুধু বদলানো অংশের খরচ দেওয়া |
| [06 Release gate](projects/06-release-gate/) | অধ্যায় ২৫–২৯ | কম call-এ নিরাপদ release সিদ্ধান্ত |

ছয়টির পরে তিনটি বড় capstone করুন: [Internal documents Q&A](code/ch42/), [Support assistant](code/ch43/) ও [পুরো engagement](code/ch44/)।

কীভাবে কাজ করবেন, তা [projects/README.md](projects/README.md)-এ আছে।

## মনে রাখুন

সব প্রতিষ্ঠান, গ্রাহক, order ও phone নম্বর কাল্পনিক। Mock server-এর উত্তর আসল model-এর উত্তর নয়।
