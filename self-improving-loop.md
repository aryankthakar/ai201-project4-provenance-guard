# Self-improving loop — Provenance Guard (AI201 Project 4)
 
Tailored to the project spec in `ai201-project4-description.md`. Paste this into
Claude Code once your `planning.md` exists (Milestone 2 should already be done —
the loop checks against your own spec, so it needs to exist first).
 
---
 
## Task
 
Bring `[FEATURE — e.g. "the confidence scoring + transparency label pipeline"]`
to the point where it passes the checks below, end-to-end, with no workarounds.
 
Ground every check against what `planning.md` actually says (your thresholds, your
label text, your signal definitions) — not against what seems reasonable in general.
If the code and the spec disagree, the spec wins unless you have a documented reason
to update the spec instead.
 
## Success criteria — pick the block(s) relevant to what you're working on
 
**Submission endpoint + signals (Milestones 3–4)**
- [ ] `POST /submit` with `{"text": ..., "creator_id": ...}` returns 200 with
      `content_id`, `attribution`, `confidence`, and `label` fields
- [ ] Both signals run and their individual scores appear in the response or log —
      not just the combined score
- [ ] Submitting the 4 test inputs from the spec (clearly AI / clearly human / 2
      borderline) produces confidence scores that are *meaningfully different* from
      each other, not clustered near one value
- [ ] Re-running the same input twice gives the same (or near-same) score — the
      pipeline isn't silently nondeterministic
**Confidence scoring & labels (Milestone 4–5)**
- [ ] Score-to-label mapping matches the thresholds written in `planning.md` exactly
      — not "close enough"
- [ ] All three label variants (high-confidence AI, high-confidence human, uncertain)
      are reachable and match the verbatim text in `planning.md` / README
- [ ] A 0.51-ish score and a 0.95-ish score produce visibly different label text, not
      the same label with a different number attached
**Appeals (Milestone 5)**
- [ ] `POST /appeal` with a valid `content_id` and `creator_reasoning` returns a
      confirmation
- [ ] `GET /log` afterward shows that content's status as `under_review` with
      `appeal_reasoning` populated
- [ ] Appealing a nonexistent `content_id` fails cleanly, not with a 500
**Rate limiting (Milestone 5)**
- [ ] The 12-request curl loop from the spec returns `200` for the first 10 and `429`
      after, using the limiter config actually committed in the repo (not a loosened
      version that only passes during testing)
**Audit log (Milestones 3–5)**
- [ ] Every `/submit` call produces a structured entry (JSON or SQLite, not print
      statements) with at minimum: timestamp, content_id, attribution, confidence,
      both individual signal scores
- [ ] `GET /log` returns at least 3 entries, including at least one appeal, once
      you've exercised the system
**Docs (treat as part of "done," not an afterthought)**
- [ ] `planning.md` Architecture section contains the diagram and matches what's
      actually implemented (if the implementation diverged, the diagram is updated
      too, with the divergence noted in the spec-reflection section)
- [ ] README's three label variants are the literal strings the API returns —
      copy-paste them from a real response, don't retype from memory
## The thing this loop must never do
 
This project is *about* honest uncertainty — don't undermine that while building it.
Specifically, don't:
- Hardcode or narrow-range a signal's output so the confidence score looks more
  decisive or more varied than the signal actually justifies
- Loosen the rate limit, skip a borderline test case, or quietly drop a label variant
  in order to make a check pass
- Fabricate audit log entries to hit the "at least 3 entries" requirement instead of
  generating them by actually exercising the endpoints
If a check seems to be failing because the underlying design choice (a threshold, a
signal) is the actual problem rather than a bug, stop and flag it — that's a
`planning.md` revision, not a quick patch.
 
## Loop
 
1. **Execute** — implement or fix the smallest piece that moves toward the criteria
   above. Stay inside the milestone you're working on; don't reach ahead into the
   next milestone's features.
2. **Verify** — actually run the relevant curl command(s) above against your running
   Flask server (or `GET /log` to inspect results) and read the real response. Don't
   assume a response shape — print/paste the actual JSON.
3. **Pass** → stop, report what changed, and paste the verifying output (curl
   response, log entries, etc.) so it can go straight into the README/walkthrough.
4. **Fail** → diagnose from the actual error or response, make one targeted fix,
   return to step 1.
## Memory across iterations
 
Keep a `## Loop log` section at the bottom of `planning.md` (or a separate
`loop-log.md` if you'd rather keep `planning.md` clean). After each iteration, log:
what you tried, the actual response/output, pass or fail, and a one-line diagnosis if
it failed. Check this before each new attempt — if a fix already failed once, don't
repeat it; either try something genuinely different or escalate.
 
## Stop conditions — pause and report instead of continuing if:
 
- All checked criteria pass.
- You've gone 5 iterations on one feature without passing.
- A fix would mean changing `planning.md`'s thresholds or label text rather than the
  code — that's a deliberate spec decision, not something to do mid-loop.
- You're about to touch `.env`, commit a real API key, or modify files outside the
  feature you were asked to work on.
## Report format
 
- Status: passed / iteration limit hit / escalated (and why)
- What changed
- Actual verification output (paste it — this doubles as README evidence)
- Anything that should go in the "known limitations" or "spec reflection" sections