# Scope: reply drafts for the support desk (fictional customer)

**Problem.** A support agent looks in two systems for each parcel question. A reply takes
11 minutes (median of 50 replies that we timed). 88% of the replies are right.

**What we build.** A button in the support screen. It writes a draft from the tracking API
and 14 policy files, with a source after each fact. The agent reads it, changes it, sends it.

**What we do not build now**

| Asked for | Answer | Why |
|---|---|---|
| Chatbot that writes to customers | later, after the pilot | nobody has measured how often it is wrong |
| Approve compensation | no | it is money, and the shift lead decides |
| Answer everything | no | only parcels and our 14 policies, otherwise no draft |
| Live in three weeks | a demo on real questions | the pilot needs three weeks of its own |

**Success** (measured on 200 pilot replies that the shift leads check)

| Measure | Today | Target |
|---|---|---|
| Median reply time | 11 minutes | 6 minutes or less |
| Right replies | 88% | 90% or more |
| Critical mistakes that reach a customer | not known | 0 |

**Critical** means: wrong parcel status, a promise of money, personal data of someone else.

**What we need from Drutojan**

| What | Who | By |
|---|---|---|
| Read-only token for the tracking API | IT lead | day 3 |
| An owner for the 14 policy files | Head of Support | day 3 |
| Two agents for one hour a day | Head of Support | day 5 |
| Permission to send questions to the model provider | Head of Operations | day 5 |

**We stop** when the token is not there on day 10, or when the pilot stays under 88%.

**Approved by:** Head of Support, name and date: ____________________
