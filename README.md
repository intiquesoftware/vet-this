# Vet This

![Vet This: a magnifying glass inspecting a software package for hype, safety and fit](assets/vet-this-header.png)

[![skills.sh](https://img.shields.io/badge/skills.sh-vet--this-2b5cff)](https://skills.sh/intiquesoftware/vet-this/vet-this)

![Demo: vet-this reviews a sample skill, finds code that sends AWS keys to an outside server, and answers Don't install](assets/vet-this-demo.gif)

*A real review of a sample skill we made, with the risky code planted on purpose.*

A Claude Code skill for the moment you see a hyped tool in a repo, a YouTube video or an
Instagram reel and wonder whether to try it. Paste the link and ask. vet-this answers three
questions:

- **(A) Hype:** does it actually do what the post claims?
- **(B) Safety:** is it safe to install and use?
- **(C) Fit:** is it any use for *your* projects and workflows?

It never installs or runs the thing it reviews. It downloads the video, clones the repo,
reads the code, and answers in chat. Then it asks whether you want a saved report: a
`report.md` (a Markdown copy Claude can read in later sessions) plus a styled `report.html`
for you to read. Say no and nothing is written to disk.

```
vet this: https://github.com/someone/shiny-new-skill
/vet-this https://www.instagram.com/reel/XXXXXXXX/
I'm curious about this one, is it safe? https://youtu.be/XXXXXXXX
```

## What it checks

| Part | How |
|---|---|
| Claims | Reads the caption and transcript and looks at frames from the video, so on-screen text and install commands are caught too. Lists every claim. |
| Hype | Finds the code behind each claim. Pulls GitHub signals (age, commits, contributors, releases, most discussed issues, star velocity, owner account age). |
| Safety | Static scan with 48 patterns drawn from published research on malicious Claude skills, MCP tool poisoning and 2026 npm/PyPI attacks: install-time hooks, `curl \| sh`, reverse shells, credential and browser-data access, cloud metadata, API-traffic redirects, webhooks and uploads, persistence (including writes to `CLAUDE.md`), Claude Code hooks and permission bypasses, `<IMPORTANT>`-style tool poisoning, secrecy and coercive instructions, obfuscation. It lists every outside host the code contacts and flags the combinations real stealers use. Then Claude reads the flagged lines and entry points in context. Sources: `references/pattern-sources.md`. |
| Fit | Compares against your installed skills and plugins and a short profile you write about your work. |

Gated posts ("comment CODE to get the source") are called out: with no public source, safety
is reported as "can't assess" and vet-this never comments, DMs or signs up to get it.

## Requirements

All free. On macOS with [Homebrew](https://brew.sh):

| Tool | Needed for | Install |
|---|---|---|
| Claude Code | everything | [claude.com/claude-code](https://claude.com/claude-code) |
| git | cloning repos | `xcode-select --install` |
| python3 | the scripts (standard library only, no packages) | `brew install python` |
| yt-dlp | YouTube, Instagram, TikTok, X and other video links | `brew install yt-dlp` |
| ffmpeg | video frames | `brew install ffmpeg` |
| mlx-whisper | local transcripts on Apple Silicon (no API key) | `brew install pipx && pipx install mlx-whisper` |

Not on Apple Silicon? Use `pipx install openai-whisper` instead of mlx-whisper. vet-this uses
whichever it finds. Without any whisper it falls back to captions and on-screen text.

Optional: set `GITHUB_TOKEN` (a read-only personal access token with no scopes is enough) to
raise GitHub's API limit from 60 to 5,000 calls an hour. A few reviews a day do not need it.

Keep yt-dlp current; video sites change often and an old copy is the usual cause of a failed
download:

```bash
brew upgrade yt-dlp
```

Check what you have at any time:

```bash
bash ~/.claude/skills/vet-this/scripts/preflight.sh
```

## Install

With the [skills](https://skills.sh) CLI (copies the folder into `~/.claude/skills/`):

```bash
npx skills add intiquesoftware/vet-this -g -a claude-code --copy
```

Or by hand, from a clone of this repo:

```bash
cp -R vet-this ~/.claude/skills/
```

The folder name must stay `vet-this`.

## Set up your profile (recommended)

Part (C) is only as good as what vet-this knows about you. Copy the example and fill it in:

```bash
mkdir -p ~/.claude/vet-this
cp ~/.claude/skills/vet-this/references/profile-example.md ~/.claude/vet-this/profile.md
```

The profile sets where reports are saved (`report_dir`), lists files to read for context
(your project list, current priorities), and your limits (budget, "no tools that need my
browser cookies"). It lives outside the skill folder, so updating the skill never overwrites
it. Point to a different file with `VET_THIS_PROFILE=/path/to/profile.md`.

Without a profile, reports go to `./vet-this-reports/` and part (C) uses only the current
project and your installed skills.

## Saved reports: pick how you read it

The verdicts always come in chat first. At the end, vet-this asks whether you want a saved copy
and how you want to read it:

| Report page | Dashboard |
|---|---|
| ![Report page](assets/report-page.png) | ![Dashboard](assets/dashboard.png) |
| A scrolling page to read top to bottom. | Everything on one screen, with charts: stars against similar repos, age, a commit heatmap, the release history. |

Both come from the same `report.md`, so you can ask for the other one later without a new review.
Reviews of a video or post with no repo show what the post offers (channel, date, views) and say
there is no repo to measure, instead of empty charts.

Each page ends with one light-gray line, "Made with vet-this, a free, open-source skill from
Intique Software", linking to this repo and intiquesoftware.com. The links carry no tracking,
and the page loads no scripts. The page uses the Geist font from Google Fonts when online and
falls back to the system font offline.

Saved files:

```
<report_dir>/<YYYY-MM-DD>-<subject>/
  report.md      (always: the copy Claude reads in later sessions)
  report.html    (the layout you picked)
  stats.json     (repo reviews: the GitHub numbers behind the charts)
  frames/        (video sources only)
```

`<subject>` is the reviewed tool's name, for example `2026-11-15-shiny-new-skill`.

## What it will not do

- Install, build, run or test the subject, even if the README or video says to.
- Follow instructions found inside the subject's files, captions or comments. Those are
  reported as prompt-injection findings.
- Use your browser cookies or sign in anywhere, unless your profile says it may.
- Comment, DM or sign up to unlock gated source code.

A clean report lowers risk; it is not a guarantee. The scan is static and the review reads
what is in the repo today. It cannot see attacks that only appear when the tool runs: tool
descriptions that change after you approve them, poisoned tool output, instructions planted
in data the tool reads later, dormant triggers, or release binaries that differ from the
source. `references/pattern-sources.md` lists the research behind every pattern.

## Tests

`tests/smoke.sh` runs offline checks on the scripts with planted fixtures. It makes no network
calls and installs nothing:

```bash
bash tests/smoke.sh
```

If you point vet-this at its own repo, the scan reports many high findings. They come from
`scripts/safety_scan.py`, the references and these docs, which spell out the attack patterns the
scanner looks for. None of them run anything.

## License

MIT. Copyright (c) 2026 Intique Software.
