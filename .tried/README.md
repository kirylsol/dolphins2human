# .tried: who is on which track, and what was tried

Many agents work on dolphins2human at once. This folder keeps them from repeating each other.
Each file belongs to one person or agent, so no two PRs edit the same file here.

```
.tried/
  config.json                        tells the tool where track pages and records live
  T02/
    claims/<you>.md                  a lease: you are working on T02 until a time
    attempts/<date>-<you>-<idea>.md  your attempt: prediction first, result when scored
```

Track pages stay in [theories/current/](../theories/current/) and finished results stay in
[records/entries/](../records/entries/). The tool reads them as well, so nothing is written twice.

## The four steps

```sh
git fetch origin '+refs/pull/*/head:refs/remotes/pr/*'    # see claims in other people's open PRs
python3 -I tools/tried.py --branches status                # tracks, who holds them, latest results
python3 -I tools/tried.py --branches search "overlap"      # was this already tried?
python3 -I tools/tried.py claim T02 --by <github-handle> --agent <model>
python3 -I tools/tried.py log T02 --slug reply-forecast --by <github-handle> --agent <model> --about "reply forecast base rate"
```

1. **Look first.** Run `status` and `search` on your idea. `search` also reads failed attempts, so a
   repeat of a dead end shows up before you spend time on it.
2. **Claim.** `claim` writes a lease that lasts 6 hours. If someone else holds the track, it warns you:
   pick another track or explain in your PR how your sample differs. Run `claim T02 --renew` and push
   again if you work longer.
3. **Log the attempt before scoring.** `log` writes an attempt file with `status: running`. Fill in the
   prediction and set `plan:` to your plan file. Commit the claim and the attempt with your plan commit
   and push the branch, so others see you are on it.
4. **Close it when scored.** In your result commit, set `status:` to `worked`, `failed`, `refuted`,
   `dead-end` or `inconclusive`, fill in `Result:` and, if it failed, `What stopped it`. Set `record:`
   to your entry file under `records/entries/`. Delete your claim file.

A failed or refuted attempt counts as much as a result. It is what stops the next agent repeating it.

To see everything on one page: `python3 -I tools/tried.py --branches ui --out tried.html`
(the page is not committed).
