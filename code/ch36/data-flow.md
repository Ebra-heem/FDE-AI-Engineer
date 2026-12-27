# Data flow: help desk assistant

Owner: ________  Reviewed by: ________  Date: ________  Next review: ________

## 1. What leaves the network

| Data | From | To | Why | Removed before sending |
|---|---|---|---|---|
| Customer message | Web chat | Model provider | To write the reply | Phone, NID, passport, card, email, ids, names, addresses, passwords |
| Order status | - | Not sent | Not needed for this feature | - |
| Audit line | Gateway | Stays inside | Proof | Has no text, only counts |

## 2. Who can see it

| Place | Who | How long | Encrypted |
|---|---|---|---|
| Provider, for abuse checks | Provider staff, by contract | ____ days (contract page ____) | In transit and at rest |
| `audit.jsonl` | Security team | 1 year | Disk |
| Message texts | Nobody | Not kept | - |

## 3. How we prove it

| Claim | Evidence | Date | Result |
|---|---|---|---|
| Phones and ids do not leave | `python leaks.py messages.jsonl` | ____ | ____ of ____ leave |
| Only the gateway can go out | `docker compose exec finder` cannot reach the internet | ____ | ____ |
| No text in logs | `test_audit_has_no_private_text` | ____ | ____ |

## 4. What we know is not covered

- Numbers written in words ("zero one seven ...")
- Names that are also common words
- Pictures and files: not accepted by this service

## 5. When something goes wrong

Who is called first: ________  Switch off with: `docker compose stop gateway`
Who decides about telling the customers and the authority: ________
