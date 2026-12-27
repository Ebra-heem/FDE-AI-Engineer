# Runbook: IT desk assistant

**Owner:** ________ (agreed with their manager ________ on ________)
**If the owner is away:** ________  **Vendor for the model:** ________
**Where:** server `________`, folder `/srv/desk`. All commands run there.

## Is it well?

    python ops.py status

Good: `healthz: 200`, `readyz: 200`, and a backup of today.
`healthz` good and `readyz` bad means: the program runs, but nobody gets an answer.

## Something is wrong

| You see | Do | If that does not help |
|---|---|---|
| `healthz: NO ANSWER` | `docker compose restart assistant` | `docker compose logs --tail 50 assistant`, call the owner |
| `readyz: 503` with `DatabaseError` or `OperationalError` | Restore, see below | `python ops.py rebuild` |
| Errors since a new version | `python ops.py rollback` | Look at the model vendor's status page |
| All answers fail, `readyz: 200` | Model vendor's status page, spend limit, API key | Tell the desk: "answer by hand today" |
| A wrong answer was sent to somebody | Write the question and the id down, tell the reviewer | Dangerous? `docker compose stop assistant` |
| Answers are good but old | `python ops.py rebuild` | Is the new text in `handbook.md`? |

## Every day (2 minutes)

1. `python ops.py status`
2. `python ops.py backup` (cron does it at 02:00; you check that it is there)

## Put the index back

1. `ls backups/` and take the newest from before the trouble
2. `python ops.py restore backups/index-....db`
3. `python ops.py status`, then ask one question yourself

## A new version

1. `python ops.py release v13 10` and wait for a working day
2. `python ops.py canary`. ROLL BACK means: `python ops.py rollback`, now
3. The reviewer reads 20 answers of the new version
4. `python ops.py release v13 50`, one day later `python ops.py release v13 100`
5. After a quiet week: `python ops.py finish`

## Change the keys (every 6 months, or today when one was seen)

**Our token:** `python ops.py new-token`, give the second line of `tokens.txt` to
Laravel, wait until it uses it, `python ops.py drop-old-token`

**The key of the model vendor:** make a new key, put it in `secrets/openai_key.txt`,
`docker compose up -d --force-recreate assistant`, ask one question, delete the old key

Was a key seen by somebody? Then delete the old one first. Some minutes without answers
are cheaper than somebody else on your bill.
