# vet-this: Flightdeck

<p class="meta">Reviewed 2026-12-10 · Source: https://github.com/scasella/claude-flightdeck · Repo: scasella/claude-flightdeck</p>

## Bottom line

Does what it promises and sends nothing off your computer. Load it per session so the desktop app stays untouched.

## (A) Does it live up to the hype?

| # | Claim | Evidence | Verdict |
|---|---|---|---|
| 1 | Live dashboard | `register.tsx` draws it; 65 tests | Holds |
| 2 | Every number from a real event | hooks on 5 events; some estimates, labeled | Partly |

## Sources

- https://github.com/scasella/claude-flightdeck

```vet-data
{
 "subject": "Flightdeck",
 "what": "A Claude Code mod that draws a live dashboard of context, cost, permission checks and subagents.",
 "reviewed": "2026-12-10",
 "source": {"label": "scasella/claude-flightdeck", "url": "https://github.com/scasella/claude-flightdeck"},
 "version": "v0.6.2",
 "recommendation": "Install with limits",
 "summary": "Does what it promises and sends nothing off your computer. Worth trying to see how Claude works; load it per session so the desktop app stays untouched.",
 "hype": {"verdict": "Lives up to it", "level": "pass", "why": "4 of 4 claims hold; a few numbers are labeled estimates.",
  "claims": [
   {"claim": "Live dashboard", "result": "holds", "note": "65 tests"},
   {"claim": "Every number from a real event", "result": "partly", "note": "some estimated"},
   {"claim": "Nothing leaves your machine", "result": "holds", "note": "no outside hosts"},
   {"claim": "Watch-only, never blocks", "result": "holds", "note": "hooks pass through"}]},
 "safety": {"verdict": "Safe", "level": "pass", "why": "Watch-only hooks. No network, files or processes.",
  "reach": [
   {"what": "internet", "state": "none", "label": "Sends nothing", "detail": "It makes no web requests."},
   {"what": "files", "state": "none", "label": "Opens none", "detail": "It does not read, change or delete files."},
   {"what": "programs", "state": "none", "label": "Starts none", "detail": "It cannot launch other programs."},
   {"what": "chat", "state": "limited", "label": "Watches only", "detail": "It sees session events to draw the dashboard."},
   {"what": "keys", "state": "unknown", "label": "Blanked out", "detail": "Keys it sees are hidden on screen."}],
  "scan": {"high": 0, "medium": 0, "low": 1, "dismissed": 3}},
 "fit": {"verdict": "Good, for learning", "level": "qualified", "why": "Shows what Claude does behind the scenes.",
  "overlaps": 0, "helps_with": ["Watching long runs", "Explainer b-roll"], "money": "$0 · MIT",
  "setup": {"level": 1, "note": "one command · Claude Code 2.1.289+"},
  "upkeep": {"level": 2, "note": "early-access, may break · no instructions file"}},
 "next": {"ask": "Set up Flightdeck to load per session from the terminal, not as a full install.", "run": "claude --plugin-dir ~/tools/claude-flightdeck"},
 "evidence": [
  {"label": "Live dashboard", "text": "`register.tsx` draws it; 65 tests"},
  {"label": "Real events", "text": "Hooks on 5 session events; estimates labeled"},
  {"label": "Nothing leaves", "text": "Only import is the mod API"},
  {"label": "Watch-only", "text": "Every hook ends `return next(e)`"}],
 "not_checked": "How it looks on your screen (nothing was run).",
 "sources": [{"label": "Repo and README", "url": "https://github.com/scasella/claude-flightdeck"}, {"label": "Issues", "url": "https://github.com/scasella/claude-flightdeck/issues"}, "repo_stats.py · safety_scan.py"]
}
```
