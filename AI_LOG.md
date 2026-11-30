# AI_LOG

How AI tools were used while building WikiPulse. I worked through this with Claude (Anthropic), milestone by milestone, reviewing and running every piece of code before moving on rather than accepting large generated chunks unseen.

## What I didn't use AI for

- **Which window size, which rules, which provider** — these were my own judgment calls (or decisions already handed to me by the brief, like the 5-minute window for top pages). AI proposed options with trade-offs; I made the actual call each time.
- **Manual verification** — every milestone was confirmed by actually running it (pytest output, a browser screenshot of `/stream`, a real Groq API call) before being treated as "done." AI's claim that code works was never taken as sufficient on its own.
- **Reviewing third-party feedback on this README** — a separate reviewer's suggestions were fact-checked line by line against the actual code before accepting any of them (see example 3 below); they weren't adopted just because they were offered.

## Examples

### 1. A wrong guess that a test caught

**Asked:** To write a test proving the ingestion pipeline correctly parses `sample_events.jsonl`, including its deliberately corrupted line.

**What happened:** The first version of the test asserted guessed counts (1520 edit / 242 new / 160 log / 77 categorize — the raw per-type counts from a manual inspection of the file). The test failed. Running the pipeline for real revealed 9 additional lines with a missing required field (not just the 1 corrupted-JSON line found during manual inspection), bringing the true valid counts to 1515/239/159/77.

**Kept:** The real, test-verified counts, and the test itself.
**Changed:** Nothing about the approach — this is the example of AI being wrong (the first guess) and the test catching it, not a case of needing to redirect the approach.

### 2. A real bug that only running the code revealed

**Asked:** To build the `/stream` SSE endpoint and prove it works with an automated test.

**What happened:** The test hung indefinitely. AI's first hypothesis (a redundant `request.is_disconnected()` check misbehaving under the test client) turned out to be only half the story — removing it didn't fix the hang. The actual cause: at a very high replay speed, every per-line delay rounded down to near-zero, so `replay_stream.py` never hit an `await` point for extended stretches, starving the single-threaded asyncio event loop and never giving the `/stream` request a chance to run.

**Kept:** The fix (`await asyncio.sleep(delay if delay > 0.001 else 0)` — always yielding control, even for a zero-length wait), and the redundant disconnect check was removed as well since Starlette already handles that case.
**Changed:** The initial diagnosis was wrong and had to be revised after the first fix didn't resolve the hang — this is the clearest "AI was wrong, then corrected itself with more evidence" moment in the project.

### 3. A recommendation reversed after pushback

**Asked:** Whether to add an icon library (`lucide-react`) for the dashboard's small handful of icons.

**What happened:** AI first argued *against* any icon library — at the time, only 2 icons existed (a hand-drawn logo and a sparkline chart), and adding a dependency for that little seemed like unnecessary complexity. Once the icon count grew to 6 (pause/play, user, bot, chevron, check, theme toggle) across later UI work, I asked directly whether a whole library was really needed for that many. AI reconsidered and agreed a tree-shakeable library was the better call once past roughly 3 icons.

**Kept:** `lucide-react`, installed and wired in (confirmed via a production build that it added ~2KB despite the library providing hundreds of icons — tree-shaking working as claimed, not just assumed).
**Changed:** The earlier "hand-draw everything" recommendation, once the actual icon count made that position inconsistent with the project's own stated reasoning for *when* a dependency earns its place.

### 4. Fact-checking an external reviewer's feedback before acting on it

**Asked:** To analyze a second reviewer's written feedback on this README (cross-platform setup commands, leading with a replay+no-key walkthrough, two wording claims to "tighten") and decide whether to adopt it.

**What happened:** Most of the feedback was valid and was adopted directly (cross-platform venv commands were genuinely missing; "edits per minute" was imprecise and became "5-minute rolling average"). One specific claim — that the test suite's AI-related coverage was only "AI-disabled" behavior, not real failure handling — was checked against the actual test files rather than accepted at face value. It was partially right: `vandalism_checker`'s fallback behavior *was* already tested (via mocking), but `ai_client.py`'s own exception-handling had no direct test at all. That real gap, found by actually re-reading the test files side by side with the claim, led to two new tests (a simulated network timeout and a malformed provider response), not just a wording change.

**Kept:** The two new `ai_client.py` tests, and the README wording fixes that were verified as accurate.
**Rejected (deferred, not ignored):** The suggestion to move "unfinished" Docker/Playwright/Render work into "what I'd do with more time" — correct advice, but premature at the time it was given, since that work was actively in progress, not abandoned. *Update: Docker, the Playwright E2E test, and the Render deployment are now all finished and documented in their own README sections.*

### 5. A second, more technical external review — fact-checked claim by claim, and one of my own suggestions reversed after pushback

**Asked:** To analyze a second, more detailed review (specific claims about a live-mode Groq rate-limit risk, "edits per minute" not matching the brief's literal wording, feed items using array index as a React key, an unused `asyncio.Lock` gap, and a bloated `requirements.txt`) and decide what to act on.

**What happened:** Every claim was checked against the real code before acting, not assumed correct: `grep` confirmed `vandalism_filter.py` genuinely had no bot check, `events.py` genuinely had no `id` field, and `pulse_summary.py` genuinely had no lock — all true. For the rate-limit fix, I first proposed excluding bot edits from AI checks entirely to cut call volume. The user pushed back: the brief asks for AI to spot vandalism generally, and a blanket exclusion by account type doesn't match that. I reconsidered and dropped the bot-exclusion idea — the shared per-minute budget alone now controls volume, applied identically regardless of who made the edit.

**Kept:** A shared, enforced rate limiter (not just a documented limit); `id`/`timestamp` added to events and a stable `wiki`+`id` React key (array index was a real, if latent, bug); the `asyncio.Lock`; `requirements.txt` trimmed from 29 packages to 7 — verified safe by installing into a brand-new virtualenv and re-running the full test suite against it, not just deleting lines and assuming.
**Changed:** The bot-exclusion approach, after direct pushback that it didn't match the brief's wording. The simpler, uniform budget-only design that replaced it applies the same rate limit regardless of edit source, with no special-cased exemption to reason about or maintain.
