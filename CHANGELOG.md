# Changelog

All notable changes to this skill are listed here. Versions follow [semver](https://semver.org/):
patch = fixes and scanner tuning, minor = new patterns, sources or checks, major = a change to the
report format or profile file.

## [2.3.0] - 2026-12-13

### Added
- Two ways to read a saved review: a **report page** (scrolling) or a **dashboard** (one screen).
  The chat reply now ends by asking which one, or neither. `report.md` is always written;
  `md_to_html.py --layout report|dashboard` draws the page, and either layout can be made later
  from the same `report.md`.
- `report.md` gains a `vet-data` block with the numbers the visuals use (claim results, what the
  tool can touch, scan counts, fit and cost).
- `repo_stats.py` also saves every release, commits per day, per-contributor counts, and a star
  and age benchmark against repos with the same topic (`--topic`).
- Reviews with no repo show the post's facts and "No repo to measure" instead of empty charts.
- A quiet footer credit linking to the repo and intiquesoftware.com (no tracking, no scripts).
- Smoke tests for both layouts, with and without a repo, and for older reports (53 checks).

### Changed
- New look for report.html: Intique style (Geist, cobalt, cyan and mint, flat colors).
- Links from report.md other than http(s) and relative paths are dropped, and only local
  `frames/` images are kept, so a review's text cannot add active content to the page.
- Chat reply shape: one plain paragraph covering hype, safety and fit, then "My pick:", sources
  on one line, and the report-or-dashboard question. No A/B/C labels or sections in chat; the
  saved copy keeps them.
- The "Watch" recommendation is now "Keep an eye on", so it can't be read as "watch the video".
- Dashboard: the Summary label reads horizontally, with the rule moved to its right.

## [2.2.0] - 2026-12-12

### Changed
- The verdicts now go in chat first, and no files are written by default. The reply ends by
  offering a saved report, and says what it holds: `report.md` for Claude to read in later
  sessions and `report.html` for the user to read. The report is written only on a yes.
- Steps renumbered: 5 reply in chat, 6 write the report (on request), 7 clean up. The work
  folder is kept until the user answers, so media frames are still there for the report.
- `metadata.version` in SKILL.md corrected (it still said 2.0.2).

## [2.1.0] - 2026-12-04

### Added
- Part (C) now reports which instructions file the subject reads or writes (`CLAUDE.md`,
  `AGENTS.md`, `GEMINI.md`, `.cursorrules`). When it names only `CLAUDE.md` and the user's
  projects use `AGENTS.md`, the report lists the lines to change on install.

## [2.0.4] - 2026-12-04

### Fixed
- `md_to_html.py`: web links in report.html now open in a new tab (`target="_blank"
  rel="noopener"`), so a report shown inside a dashboard frame does not try to load sites
  that refuse framing. Local links are unchanged.

## [2.0.3] - 2026-11-24

### Fixed
- Step 2: a vendor's own product launch (no repo) is now checked against the vendor's
  announcement and docs first; press coverage is secondary and labeled as such.

## [2.0.2] - 2026-11-23

### Fixed
- `fetch_media.py`: YouTube downloads no longer fail when YouTube blocks caption or direct-stream
  requests (HTTP 429/403, no PO token). It retries without captions (whisper transcribes
  instead), then falls back to the HLS stream, and notes which fallback was used.

## [2.0.1] - 2026-11-20

### Reverted
- The 2.0.0 change to verdict (A) and the report format. (A) and the report template are back to
  1.0.0: the claims table plus the separate project health table. 1.0.0 already checked each
  claim against the code.

### Kept
- The 2.0.0 work folder cleanup fix.

## [2.0.0] - 2026-11-20

### Changed
- Verdict (A) is now explicitly claims against capability. Each claim from the video, post or
  README is its own row: claim, where it was said, verdict (Holds / Partly / Doesn't hold /
  Can't verify) and evidence as a file path or URL. The old "What was claimed" and "(A)" tables
  are merged into one. Stars and project health move to a separate context line and never
  change a claim's verdict. New "Judging (A)" section in `SKILL.md`. (Report format change,
  hence the major version.)
- Skill description and README describe (A) the same way.

### Fixed
- Work folder cleanup. `SKILL.md` now resolves the temp folder once to a literal absolute path,
  never stores it in a shell variable, never `cd`s into it, and deletes it with
  `rm -rf -- "/full/literal/path"` from outside. This fixes two failures seen in real runs:
  Claude Code's safety check blocking `rm -rf $W`, and `getcwd: cannot access parent
  directories` after the shell deleted the folder it was standing in.

## [1.0.0] - 2026-11-15

First public release.

### Added
- `SKILL.md`: review a repo, YouTube video, Instagram reel or other video link and answer three
  questions: (A) does it live up to the hype, (B) is it safe to install and use, (C) is it a fit
  for your work. Never installs or runs the subject.
- `scripts/safety_scan.py`: static scan with 48 patterns mapped to published research
  (`references/pattern-sources.md`), an outside-host list, and flags for the risky combinations
  real stealers use. Agent files such as `SKILL.md` get the full rule set.
- `scripts/fetch_media.py`: downloads a video with yt-dlp or reads a local file, then writes the
  caption, transcript (captions first, then local whisper), frames and a contact sheet. Flags
  engagement-gated posts and "full video on YouTube" leads.
- `scripts/repo_stats.py`: public GitHub signals through the REST API, no gh CLI needed.
- `scripts/md_to_html.py`: turns `report.md` into a styled, self-contained `report.html`.
- `scripts/preflight.sh`: reports which free tools are installed. Never installs anything.
- `references/`: report template, safety checklist, pattern sources and an example profile.
- `tests/smoke.sh`: offline smoke tests with planted fixtures. No network, nothing installed.
