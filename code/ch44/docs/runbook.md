# Runbook: reply drafts

Owner: ____________________   Second person: ____________________

**Whatever happens, agents can always reply by hand, like before. If in doubt, step 1.**

## 1. Switch it off
`touch /srv/desk/OFF` . Check: `curl -s localhost:8045/health` shows `"drafts":false`.
To switch it on again: `rm /srv/desk/OFF`. Tell the shift lead both times.

## 2. model_error
Look: `grep model_error drafts.jsonl | tail -5`.
- `AuthenticationError`: the key is wrong or expired. Make a new one, restart the service.
- `RateLimitError`: look at the limit and the bill in the provider's console.
- `APITimeoutError`, `APIConnectionError`: look at the provider's status page. Longer than
  15 minutes: step 1.

## 3. tracking_down
Try: `curl -H "Authorization: Bearer $TRACKING_TOKEN" $TRACKING_URL/v1/parcels/DJ-400101`.
401: ask the IT lead for a new token. 503 or no answer: call the IT lead. Drafts about
policies still work, so leave the service on.

## 4. held_back
A draft had no source, or a number that is in no source. Look at `problems` in the log.
Mostly after a change of model or prompt: go back to the last version (step 7).

## 5. Many no_draft, or many drafts thrown away
Ask two agents what customers ask today. New subject: write a policy section (step 6).

## 6. Change a policy
1. Change the file in `policies/`. One `## ` section for one rule.
2. New rule: add one question to `golden.jsonl`.
3. `python evaluate.py results/new.jsonl`, then
   `python evaluate.py --report results/new.jsonl`.
4. Fewer right answers than last time, or a critical one wrong: do not release.
5. Restart the service. Ask the changed question once in the support screen.

## 7. Go back to the last version
`git log --oneline -5`, `git checkout <last good version>`, restart, then step 6.5.

## 8. Every month
Run the evaluation. Compare the bill with `python cost.py`. Read 20 drafts with an agent.
Delete log lines older than 90 days.
