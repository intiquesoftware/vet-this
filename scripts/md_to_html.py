#!/usr/bin/env python3
"""Turn a vet-this report.md into a styled, self-contained report.html (no dependencies).

Usage:
  python3 md_to_html.py report.md [report.html] [--layout report|dashboard] [--stats stats.json]

Two layouts, one look (Intique: Geist, cobalt / cyan / mint, flat colors):
  report     a scrolling page to read top to bottom (default)
  dashboard  everything on one screen, with charts

Both read the fenced ```vet-data block in report.md (the numbers the visuals need) and, when
there is one, stats.json from repo_stats.py (looked for next to report.md unless --stats is
given). Missing pieces are left out or shown as "not measured", never guessed. A report.md
with no vet-data block (reports from before 2.3.0) renders as the report page.

Everything taken from report.md is escaped; only http(s) and relative links are kept.
"""
import argparse
import datetime as dt
import html
import json
import math
import os
import re
import sys

# --------------------------------------------------------------------------------------------
# Look: shared by both layouts
# --------------------------------------------------------------------------------------------

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link href="https://fonts.googleapis.com/css2?family=Geist:wght@300..700&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">')

BASE_CSS = """
:root{--bg:#fbfbfa;--card:#fff;--ink:#0a0d14;--body:#3a404c;--mute:#646b78;--soft:#a6abb5;--line:#e6e7ea;--line2:#eef0f3;
--cob:#2b5cff;--cob-tint:#eef2ff;--cob-line:#d9e2ff;--cyan:#14c8e8;--mint:#3ff2b5;
--pass:#3ff2b5;--pass-ink:#009e8c;--pass-tint:#e6fff6;--uv:#9b5cff;--uv-ink:#6d35e8;--uv-tint:#f3eeff;--uv-light:#c4adff;
--rose:#ff3d7f;--rose-ink:#d6185b;--rose-tint:#ffe8f0;--slate:#8b93a3;--ease:cubic-bezier(.2,.7,.2,1);
--sans:'Geist',-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;--mono:'Geist Mono',ui-monospace,SFMono-Regular,Menlo,monospace}
html{font-size:19px}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--sans);-webkit-font-smoothing:antialiased;letter-spacing:-.005em}
a{color:var(--cob)}
code,pre{font-family:var(--mono)}
code{font-size:.85em;background:#f0f2f6;padding:.1em .35em;border-radius:4px}
pre{background:#f4f5f7;border:1px solid var(--line);border-radius:12px;padding:.8rem 1rem;overflow:auto}
pre code{background:none;padding:0}
h1,h2,h3,.word,.sverdict,.n,.big,.val{font-weight:500;letter-spacing:-.03em}
.lab,.sub,.q,.kicker{font-weight:400;letter-spacing:.06em;text-transform:uppercase}
.ring{display:block}
.mark{flex:0 0 1.35rem;height:1.35rem;border-radius:50%;display:grid;place-items:center;font-weight:700;font-size:.72rem;color:#fff}
.mark.ok{background:var(--pass);color:var(--ink)}.mark.part{background:var(--uv)}.mark.no{background:var(--rose)}.mark.unk{background:#c3c7cf}
.lv-pass .word{color:var(--pass-ink)}.lv-qualified .word{color:var(--cob)}.lv-partly .word{color:var(--uv-ink)}.lv-fail .word{color:var(--rose-ink)}.lv-unknown .word{color:var(--mute)}
.madeby{text-align:center;font-size:.82rem;color:var(--soft);margin:2rem 0 1.4rem}
.madeby a{color:var(--mute);text-decoration:none;border-bottom:1px solid var(--line)}
.madeby a:hover{color:var(--cob);border-color:var(--cob)}
.rise{opacity:0;animation:rise .6s var(--ease) forwards}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.d1{animation-delay:.05s}.d2{animation-delay:.12s}.d3{animation-delay:.19s}.d4{animation-delay:.26s}.d5{animation-delay:.33s}.d6{animation-delay:.4s}
.draw{animation:drawto 1.2s var(--ease) .4s both}
@keyframes drawto{from{stroke-dashoffset:1}}
@media (prefers-reduced-motion:reduce){.rise{opacity:1;animation:none}.draw{animation:none}}
/* write-up (the Markdown body) */
.md h2{font-size:1.15rem;margin:1.8rem 0 .6rem}
.md h3{font-size:1rem;margin:1.3rem 0 .4rem}
.md p,.md li{font-size:.9rem;line-height:1.6;color:var(--body)}
.md table{border-collapse:collapse;width:100%;margin:.8rem 0;font-size:.82rem;background:#fff}
.md th,.md td{border-top:1px solid var(--line2);padding:.45rem .5rem;text-align:left;vertical-align:top}
.md th{font-size:.72rem;color:var(--mute);font-weight:400;letter-spacing:.04em;text-transform:uppercase}
.md blockquote{margin:1rem 0;padding:.7rem 1rem;background:#fff;border:1px solid var(--line);border-left:4px solid var(--slate);border-radius:0}
.md blockquote.good{border-left-color:var(--pass)}.md blockquote.warn{border-left-color:var(--uv)}.md blockquote.bad{border-left-color:var(--rose)}
.md blockquote p{margin:.25rem 0}
.md img{max-width:100%;border:1px solid var(--line);border-radius:10px}
.md .frames{display:flex;flex-wrap:wrap;gap:.6rem}.md .frames img{width:23%;min-width:150px}
.md .meta{color:var(--mute);font-size:.8rem}
"""

REPORT_CSS = """
body{font-size:1rem;line-height:1.55}
main{max-width:1040px;margin:0 auto;padding:2rem 1.5rem 1rem}
.hero{border:1px solid var(--line);border-radius:22px;padding:1.5rem 1.8rem;background:#fff}
.kicker{font-size:.74rem;color:var(--cob)}
.hero h1{font-size:2.1rem;line-height:1.15;margin:.25rem 0 .35rem}
.hero .what{font-size:1.05rem;color:#4a505c;max-width:44rem;margin:0}
.hero .meta{font-size:.8rem;color:var(--mute);margin-top:.8rem}
.rec{margin:1rem 0 0;text-align:center;border:1px solid var(--cob-line);border-radius:22px;padding:.55rem 1rem;background:#fff;box-shadow:0 10px 30px rgba(43,92,255,.08)}
.rec .lab{font-size:.62rem;color:var(--cob)}
.rec .val{font-size:1.15rem;color:var(--cob);line-height:1.25}
.verdicts{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;margin:1.2rem 0}
.v{background:#fff;border:1px solid var(--line);border-radius:22px;padding:1.1rem 1.2rem;display:flex;gap:.9rem;align-items:flex-start;min-width:0}
.v .ring{flex:0 0 52px}
.q{font-size:.7rem;color:var(--mute)}
.v .word{font-size:1.2rem;margin:.05rem 0 .25rem}
.v p{margin:0;font-size:.88rem;color:#4a505c}
.bottom{font-size:1.05rem;background:#fff;border:1px solid var(--line);border-radius:22px;padding:1.1rem 1.3rem;margin:0 0 1rem}
.next{background:#f4f7ff;border:1px solid var(--cob-line);border-radius:22px;padding:.9rem 1.2rem;margin-bottom:1.6rem}
.next .t{color:var(--cob);margin-bottom:.4rem;font-weight:500}
.opt{display:flex;gap:.8rem;align-items:baseline;margin:.35rem 0;min-width:0}
.opt .lab{flex:0 0 7rem;font-size:.72rem;color:var(--mute)}
.next code{display:block;background:#fff;font-size:.8rem;padding:.3rem .5rem;overflow-wrap:anywhere;flex:1}
h2.sec{font-size:.8rem;font-weight:400;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);margin:2rem 0 .7rem;display:flex;align-items:center;gap:.6rem}
.tag{font-size:.75rem;letter-spacing:0;text-transform:none;font-weight:500;padding:.1rem .55rem;border-radius:99px}
.tag.lv-pass{background:var(--pass-tint);color:var(--pass-ink)}.tag.lv-partly{background:var(--uv-tint);color:var(--uv-ink)}
.tag.lv-fail{background:var(--rose-tint);color:var(--rose-ink)}.tag.lv-qualified{background:var(--cob-tint);color:var(--cob)}.tag.lv-unknown{background:#f0f2f6;color:var(--mute)}
.claims{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}
.claims li{display:flex;gap:.8rem;align-items:center;background:#fff;border:1px solid var(--line);border-radius:22px;padding:.6rem 1rem;font-size:.95rem}
.claims .note{margin-left:auto;font-size:.8rem;color:var(--mute);text-align:right}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:.8rem}
.stat{background:#fff;border:1px solid var(--line);border-radius:16px;padding:.9rem 1rem}
.stat .n{font-size:1.6rem;line-height:1.1}
.stat .l{font-size:.78rem;color:var(--mute)}
.stat svg{display:block;margin-top:.4rem}
.read{font-size:.9rem;color:#4a505c;margin:.6rem 0 0}
.safety{display:grid;grid-template-columns:1fr 1.6fr;gap:1rem}
.box{background:#fff;border:1px solid var(--line);border-radius:22px;padding:1rem 1.2rem}
.bar{display:flex;align-items:center;gap:.6rem;font-size:.85rem;margin:.35rem 0}
.bar span:first-child{width:4.6rem;color:var(--mute)}
.track{flex:1;height:.55rem;background:var(--line2);border-radius:99px;overflow:hidden}
.fill{height:100%;border-radius:99px}
.reachlist{margin:0;padding:0;list-style:none;font-size:.9rem}
.reachlist li{padding:.3rem 0;border-top:1px solid var(--line2);display:flex;gap:.6rem}
.reachlist li:first-child{border-top:0}
.reachlist b{font-weight:500;min-width:6rem}
.fit{display:grid;grid-template-columns:repeat(3,1fr);gap:.8rem}
.fit h3{margin:0 0 .35rem;font-size:.85rem;color:var(--cob)}
.fit p{margin:0;color:#4a505c;font-size:.9rem}
details{background:#fff;border:1px solid var(--line);border-radius:22px;margin-top:.7rem}
summary{cursor:pointer;padding:.8rem 1.1rem;font-weight:500;font-size:.92rem}
details .md{padding:0 1.2rem 1rem}
.plain{padding-top:.5rem}
@media (max-width:760px){.verdicts,.stats,.fit,.safety{grid-template-columns:1fr}}
"""

DASH_CSS = """
body{font-size:.88rem;line-height:1.45}
.dash{min-height:100vh;display:grid;grid-template-columns:repeat(12,1fr);align-content:center;gap:.6rem;padding:.8rem 1.2rem;max-width:1800px;margin:0 auto}
.box{background:#fff;border:1px solid var(--line);border-radius:22px;padding:.9rem 1.1rem;min-width:0}
.s12{grid-column:span 12}.s6{grid-column:span 6}.s4{grid-column:span 4}.s3{grid-column:span 3}.s2{grid-column:span 2}
.sub{font-size:.64rem;color:#7d8390;margin:0 0 .45rem}
.band{grid-column:span 12;font-size:.64rem;color:#7d8390;margin:.15rem 0 -.35rem .2rem}
.hero{grid-column:span 12;display:grid;grid-template-columns:1fr auto;gap:1.5rem;align-items:end;border:1px solid var(--line);border-radius:22px;padding:.7rem 1.6rem;background:#fff}
.kicker{font-size:.72rem;color:var(--cob)}
.hero h1{font-size:1.9rem;line-height:1.1;margin:.1rem 0 .2rem}
.hero .what{font-size:1.02rem;color:#4a505c;margin:0}
.hero .meta{font-size:.78rem;color:var(--mute);text-align:right;line-height:1.6}
.summary{grid-column:span 12;display:grid;grid-template-columns:auto 1fr;gap:1.2rem;align-items:center;background:#fff;border:1px solid var(--cob-line);border-radius:22px;padding:.8rem 1.4rem;box-shadow:0 10px 30px rgba(43,92,255,.08)}
.slab{font-size:.62rem;letter-spacing:.06em;text-transform:uppercase;color:var(--cob);align-self:stretch;display:flex;align-items:center;border-right:1px solid var(--cob-line);padding-right:1.2rem}
.sverdict{font-size:1.3rem;color:var(--cob);line-height:1.2}
.stext{margin:.15rem 0 0;font-size:.92rem;color:var(--body)}
.schips{display:flex;gap:.5rem;margin-top:.45rem;flex-wrap:wrap}
.sc{font-size:.78rem;padding:.15rem .7rem .15rem .2rem;border-radius:99px;background:#fff;border:1px solid var(--line);white-space:nowrap;display:flex;align-items:center;gap:.45rem}
.sc b{width:1.25rem;height:1.25rem;border-radius:50%;display:grid;place-items:center;color:#fff;font-size:.66rem}
.sc.lv-pass b{background:var(--pass);color:var(--ink)}.sc.lv-qualified b{background:var(--cob)}.sc.lv-partly b{background:var(--uv)}.sc.lv-fail b{background:var(--rose)}.sc.lv-unknown b{background:#c3c7cf}
.more{grid-column:span 12;display:flex;align-items:center;gap:.8rem;font-size:.66rem;letter-spacing:.06em;text-transform:uppercase;color:var(--soft);margin:-.1rem 0 -.45rem}
.more::before,.more::after{content:"";flex:1;height:1px;background:var(--line)}
.head{display:flex;gap:.75rem;align-items:center;padding-bottom:.5rem;margin-bottom:.55rem;border-bottom:1px solid var(--line2)}
.q{font-size:.64rem;color:var(--mute)}
.head .word{font-size:1.1rem;line-height:1.2}
.score{display:flex;align-items:center;gap:.9rem;margin-bottom:.7rem}
.score .big{font-size:2rem;line-height:1;color:var(--pass-ink)}
.score .big small{font-size:1rem;color:#7d8390}
.segs{display:grid;gap:4px}
.segs i{height:12px;border-radius:4px}
.segs i.ok{background:var(--pass)}.segs i.part{background:var(--uv)}.segs i.no{background:var(--rose)}.segs i.unk{background:#dfe2e7}
.legend{display:flex;gap:.8rem;font-size:.72rem;color:var(--mute);margin-top:.35rem;flex-wrap:wrap}
.dotc{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:.3rem;vertical-align:middle}
.dotc.ok{background:var(--pass)}.dotc.part,.dotc.md{background:var(--uv)}.dotc.no,.dotc.hi{background:var(--rose)}.dotc.lo{background:var(--uv-light)}.dotc.gr,.dotc.unk{background:#c3c7cf}
.claims{list-style:none;margin:0;padding:0;display:grid;gap:.4rem}
.claims li{display:flex;gap:.6rem;align-items:center;font-size:.84rem}
.claims .mark{flex-basis:1.25rem;height:1.25rem;font-size:.7rem}
.claims .note{margin-left:auto;font-size:.72rem;color:#7d8390;text-align:right}
.sub2{font-size:.62rem;letter-spacing:.06em;text-transform:uppercase;color:#7d8390;margin:0 0 .4rem}
.hint{text-transform:none;letter-spacing:0;color:var(--soft)}
.reachgrid{display:grid;grid-template-columns:repeat(5,1fr);gap:.4rem}
.reach{display:flex;flex-direction:column;align-items:center;gap:.15rem;padding:.5rem .2rem;border-radius:16px;border:1px solid var(--line2);background:var(--bg);text-align:center;cursor:help}
.reach .ico{width:34px;height:34px;border-radius:50%;display:grid;place-items:center;position:relative}
.reach .ico svg{width:18px;height:18px}
.reach .rl{font-size:.7rem;color:#4a505c}
.reach .rs{font-size:.66rem;font-weight:600;line-height:1.2}
.reach.none .ico{background:var(--pass-tint);color:var(--pass-ink)}.reach.none .rs{color:var(--pass-ink)}
.reach.none .ico::after{content:"";position:absolute;width:26px;height:2px;background:var(--pass-ink);transform:rotate(-45deg);border-radius:2px}
.reach.limited .ico{background:var(--cob-tint);color:var(--cob)}.reach.limited .rs{color:var(--cob)}
.reach.yes .ico{background:var(--uv-tint);color:var(--uv-ink)}.reach.yes .rs{color:var(--uv-ink)}
.reach.unknown .ico{background:#f0f2f6;color:var(--body)}.reach.unknown .rs{color:var(--body)}
.noinstall{display:flex;align-items:center;gap:.8rem;padding:.8rem;border:1px dashed var(--line);border-radius:16px;color:#4a505c;font-size:.84rem}
.scanrow{display:flex;flex-wrap:wrap;gap:.35rem;align-items:center;margin-top:.7rem}
.scanrow .sl{font-size:.62rem;letter-spacing:.06em;text-transform:uppercase;color:#7d8390;margin-right:.2rem}
.pill{font-size:.72rem;border:1px solid var(--line);border-radius:99px;padding:.08rem .55rem;background:#fff}
.fitgrid{display:grid;grid-template-columns:auto 1fr;gap:1rem;align-items:center;margin-bottom:.6rem}
.ov{display:flex;align-items:center;gap:.5rem;padding-right:1rem;border-right:1px solid var(--line2)}
.ov .big{font-size:2rem;line-height:1;color:var(--pass-ink)}
.ov .big.has{color:var(--uv-ink)}
.ov .ol{font-size:.72rem;color:var(--mute);line-height:1.25}
.use{display:inline-flex;align-items:center;gap:.35rem;font-size:.78rem;background:#f4f7ff;border:1px solid var(--cob-line);border-radius:99px;padding:.15rem .6rem;margin:0 .3rem .3rem 0}
.cost{border-top:1px solid var(--line2);padding-top:.45rem}
.cr{display:grid;grid-template-columns:4.2rem auto 1fr;gap:.6rem;align-items:center;font-size:.78rem;padding:.12rem 0}
.cr>span:first-child{color:var(--mute)}
.cv{font-weight:600;color:var(--pass-ink);grid-column:span 2}
.dots{display:flex;gap:3px}.dots i{width:18px;height:7px;border-radius:99px;background:var(--line2)}.dots i.on{background:var(--uv)}
.cn{color:#4a505c}
.hcard{display:flex;flex-direction:column;gap:.35rem}
.hcard .top{display:flex;align-items:baseline;gap:.5rem}
.hcard .n{font-size:1.7rem;line-height:1}
.hcard .u{font-size:.8rem;color:var(--mute)}
.cap{font-size:.74rem;color:#4a505c}
.lt{font-size:.72rem;color:#4a505c}.lt b{color:var(--pass-ink);font-weight:600}
.lbar,.abar{position:relative;height:8px;border-radius:99px;margin:.45rem 0 .1rem;background:#c9d5ff}
.abar{background:none}
.abar .seg{position:absolute;top:0;height:8px}
.mk{position:absolute;top:-5px;transform:translateX(-50%)}
.mk i{display:block;width:4px;height:18px;border-radius:2px;background:var(--ink);box-shadow:0 0 0 2px #fff}
.mk2{position:absolute;top:1px;width:6px;height:6px;border-radius:50%;background:#fff;transform:translateX(-50%)}
.lticks{position:relative;height:.8rem;font-size:.58rem;color:#7d8390}
.lticks span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.lticks span.first{transform:none}.lticks span.last{transform:translateX(-100%)}
.lticks .me{color:var(--ink);font-weight:600}
.lnote{font-size:.68rem;color:#7d8390}
.tl{position:relative;width:100%;height:64px;margin:.2rem 0}
.tl .track2{position:absolute;left:0;right:0;top:28px;height:6px;background:var(--line2);border-radius:99px}
.tl .done{position:absolute;left:0;top:28px;height:6px;background:var(--cob);border-radius:99px}
.tl .dot{position:absolute;top:23px;width:16px;height:16px;border-radius:50%;background:#fff;border:3px solid var(--cob);transform:translateX(-50%)}
.tl .dot.end{border-color:#c3c7cf}
.tl .lbl{position:absolute;top:46px;font-size:.66rem;color:var(--mute);transform:translateX(-50%);white-space:nowrap}
.tl .flag{position:absolute;top:0;font-size:.66rem;font-weight:600;color:var(--cob);transform:translateX(-50%);white-space:nowrap}
.tl .first{transform:none}.tl .last{transform:translateX(-100%)}
.viz{display:flex;gap:1.1rem;align-items:flex-start}
.cal .mo{display:grid;gap:2px;font-size:.58rem;color:#7d8390;height:.9rem}
.cal .mo span{white-space:nowrap}
.cal .weeks{display:grid;gap:2px}
.cal .wk{display:grid;grid-template-rows:repeat(7,9px);gap:2px}
.cal i{display:block;width:9px;height:9px;border-radius:2px;background:var(--line2)}
.cal i.l1{background:#c9f7e6}.cal i.l2{background:var(--mint)}.cal i.l3{background:var(--cyan)}.cal i.l4{background:var(--cob)}.cal i.x{background:transparent}
.cal .lg{display:flex;align-items:center;gap:3px;font-size:.6rem;color:#7d8390;margin-top:.3rem}
.cal .lg i{width:8px;height:8px}
.who{display:flex;flex-direction:column;gap:.35rem}
.lead{display:flex;align-items:center;gap:.45rem;font-size:.72rem;line-height:1.15;color:var(--mute)}
.lead b{font-size:1rem;color:var(--ink);font-weight:500}
.person{width:20px;height:20px;border-radius:50%;display:grid;place-items:center}
.person svg{width:13px;height:13px}
.person.big{width:34px;height:34px}.person.big svg{width:20px;height:20px}
.rest{display:flex;gap:3px;flex-wrap:wrap}
.restl{font-size:.66rem;color:#7d8390}
.rtl{position:relative;height:58px;margin:.4rem 9px 0}
.rtrack{position:absolute;left:0;right:0;bottom:24px;height:3px;background:var(--line);border-radius:99px}
.rd{position:absolute;bottom:25.5px;width:12px;height:12px;border-radius:50%;background:#c9d5ff;transform:translate(-50%,50%);border:2px solid #fff;box-shadow:0 0 0 1px #c9d5ff;display:grid;place-items:center}
.rd b{font-size:.5rem;color:#fff;line-height:1}
.rd.minor{width:15px;height:15px;background:var(--cob);box-shadow:0 0 0 1px var(--cob)}
.rd.last{width:17px;height:17px;background:var(--ink);box-shadow:0 0 0 3px #c9d5ff}
.gap{position:absolute;bottom:24px;height:3px;background:repeating-linear-gradient(90deg,var(--uv) 0 4px,transparent 4px 8px)}
.gap em{position:absolute;bottom:6px;right:0;font-style:normal;font-size:.62rem;color:var(--uv-ink);white-space:nowrap}
.rlabels{position:absolute;left:0;right:0;bottom:2px;height:16px}
.rv{position:absolute;transform:translateX(-50%);font-size:.66rem;color:var(--cob);font-weight:600}
.rv.first{transform:translateX(-9px)}
.relfoot{display:flex;align-items:center;gap:.6rem;margin-top:.5rem}
.semver{display:flex;gap:3px;font-weight:600}
.semver span{background:#f0f2f6;border:1px solid #e2e5ec;border-radius:6px;padding:0 .35rem;font-size:.85rem}
.semver span.z{color:var(--uv-ink);background:var(--uv-tint);border-color:#ddd0ff}
.media{display:grid;grid-template-columns:auto 1fr;gap:1.4rem;align-items:center}
.media .facts{display:flex;gap:2rem;flex-wrap:wrap}
.media .fact .n{font-size:1.3rem}
.media .fact .u{display:block}
.thumbs{display:flex;gap:.4rem}.thumbs img{height:84px;border-radius:10px;border:1px solid var(--line)}
.next{background:#f4f7ff;border-color:var(--cob-line)}
.opt{display:grid;grid-template-columns:6.4rem 1fr;gap:.6rem;align-items:baseline;margin:.3rem 0}
.opt .lab{font-size:.66rem;color:var(--mute)}
.ask{font-size:.92rem}
.next code{background:#fff;display:block;overflow-wrap:anywhere;padding:.3rem .5rem}
.ev{border-collapse:collapse;width:100%}
.ev td{text-align:left;padding:.28rem .4rem .28rem 0;border-top:1px solid #f1f2f5;vertical-align:top;font-size:.78rem}
.ev tr:first-child td{border-top:0}
.ev td:first-child{color:var(--cob);font-weight:500;white-space:nowrap;width:7rem}
.small{font-size:.8rem;color:#4a505c;margin:0}
.src{list-style:none;margin:0;padding:0;font-size:.8rem}.src li{padding:.18rem 0}
.writeup{grid-column:span 12;background:#fff;border:1px solid var(--line);border-radius:22px;margin-top:.4rem}
.writeup summary{cursor:pointer;padding:.7rem 1.1rem;font-size:.86rem;font-weight:500}
.writeup .md{padding:0 1.3rem 1rem;max-width:1000px}
.madeby{grid-column:span 12;margin:.2rem 0 .8rem}
@media (max-width:1000px){.dash>*{grid-column:span 12!important}}
"""

# --------------------------------------------------------------------------------------------
# Markdown (the write-up) with safe links
# --------------------------------------------------------------------------------------------

GOOD = re.compile(r"\b(safe|holds|lives up|yes|good fit|install)\b", re.I)
BAD = re.compile(r"\b(don't install|do not install|unsafe|doesn't hold|no fit|skip|avoid|fails)\b", re.I)
WARN = re.compile(r"\b(caveat|partly|mixed|can't verify|unverified|maybe|wait)\b", re.I)


def safe_href(href):
    """http(s) and relative paths only; javascript:, data: and the like are dropped."""
    href = (href or "").strip()
    if re.match(r"https?://", href, re.I):
        return href
    if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.startswith("//"):
        return None
    return href or None


def link(href, text):
    # Web links open in a new tab, so a report viewed inside another page (a dashboard
    # iframe) does not try to load sites that refuse framing.
    h = safe_href(html.unescape(href))
    if h is None:
        return text
    h = html.escape(h)
    if re.match(r"https?://", h, re.I):
        return f'<a href="{h}" target="_blank" rel="noopener">{text}</a>'
    return f'<a href="{h}">{text}</a>'


def inline(t):
    t = html.escape(str(t), quote=False)
    codes = []
    t = re.sub(r"`([^`]+)`", lambda m: codes.append(m.group(1)) or f"\x00{len(codes)-1}\x00", t)
    t = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)",
               lambda m: f'<img alt="{html.escape(m.group(1))}" src="{html.escape(safe_href(html.unescape(m.group(2))) or "")}">', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: link(m.group(2), m.group(1)), t)
    t = re.sub(r'(?<!["(>=])\b(https?://[^\s<)"]+[^\s<).,;"])', lambda m: link(m.group(1), m.group(1)), t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", t)
    t = re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{codes[int(m.group(1))]}</code>", t)
    return t


def frames_block(lines):
    """Only <img src="frames/..."> tags survive from the frames block."""
    imgs = re.findall(r'<img[^>]*src="([^"]+)"', "\n".join(lines))
    keep = [html.escape(s) for s in imgs if safe_href(s) and not re.match(r"https?://", s)]
    return '<div class="frames">' + "".join(f'<img src="{s}" alt="">' for s in keep) + "</div>" if keep else ""


def convert(md):
    lines = md.splitlines()
    out, i = [], 0
    title = "vet-this report"
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            buf, i = [], i + 1
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(html.escape(lines[i]))
                i += 1
            out.append("<pre><code>" + "\n".join(buf) + "</code></pre>")
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", ln)
        if m:
            lvl = len(m.group(1))
            if lvl == 1:
                title = m.group(2)
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
            i += 1
            continue
        if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            hdr = [c.strip() for c in ln.strip().strip("|").split("|")]
            rows, i = [], i + 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            t = "<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in hdr) + "</tr></thead><tbody>"
            t += "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(t + "</tbody></table>")
            continue
        if ln.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i][1:].strip())
                i += 1
            text = " ".join(buf)
            cls = "bad" if BAD.search(text) else "warn" if WARN.search(text) else "good" if GOOD.search(text) else ""
            body = "".join(f"<p>{inline(b)}</p>" for b in buf if b)
            out.append(f'<blockquote class="{cls}">{body}</blockquote>')
            continue
        if re.match(r"^\s*([-*]|\d+\.)\s+", ln):
            ordered = bool(re.match(r"^\s*\d+\.", ln))
            tag = "ol" if ordered else "ul"
            items = []
            while i < len(lines) and (re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]) or (lines[i].startswith("  ") and items)):
                if re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                    items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i]))
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        m = re.match(r'^<p class="meta">(.*)</p>\s*$', ln.strip())
        if m:
            out.append(f'<p class="meta">{inline(m.group(1))}</p>')
            i += 1
            continue
        if ln.strip().startswith('<div class="frames">'):
            buf = []
            while i < len(lines):
                buf.append(lines[i])
                if "</div>" in lines[i]:
                    break
                i += 1
            out.append(frames_block(buf))
            i += 1
            continue
        if ln.strip().startswith("<!--"):
            while i < len(lines) and "-->" not in lines[i]:
                i += 1
            i += 1
            continue
        if ln.strip():
            buf = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|>|\||```|\s*([-*]|\d+\.)\s)", lines[i]):
                buf.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(buf))}</p>")
            continue
        i += 1
    return title, "\n".join(out)


def split_vet_data(md):
    """Pull the ```vet-data JSON block out of the Markdown. Returns (data or None, rest, error)."""
    m = re.search(r"^```vet-data[ \t]*\n(.*?)^```[ \t]*$\n?", md, re.S | re.M)
    if not m:
        return None, md, None
    rest = md[:m.start()] + md[m.end():]
    try:
        d = json.loads(m.group(1))
        return (d if isinstance(d, dict) else None), rest, None if isinstance(d, dict) else "vet-data is not an object"
    except json.JSONDecodeError as e:
        return None, rest, f"vet-data block is not valid JSON ({e})"

# --------------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------------

LEVELS = {  # ring color, ring track, ring text, share of the ring drawn
    "pass": ("#3ff2b5", "#e6fff6", "#009e8c", .95),
    "qualified": ("#2b5cff", "#eef2ff", "#2b5cff", .65),
    "partly": ("#9b5cff", "#f3eeff", "#6d35e8", .5),
    "fail": ("#ff3d7f", "#ffe8f0", "#d6185b", .25),
    "unknown": ("#a6abb5", "#f0f2f6", "#646b78", 0),
}
MARKS = {"holds": ("ok", "&#10003;"), "partly": ("part", "~"), "fails": ("no", "&#10005;"), "unverified": ("unk", "?")}
PERSON = '<svg viewBox="0 0 16 16" fill="#fff"><circle cx="8" cy="5.5" r="3"/><path d="M2.5 14c.6-3 2.8-4.5 5.5-4.5s4.9 1.5 5.5 4.5z"/></svg>'
ICONS = {
    "internet": ("Internet", '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.8 3 2.8 15 0 18M12 3c-2.8 3-2.8 15 0 18"/>'),
    "files": ("Your files", '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>'),
    "programs": ("Programs", '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9l3 3-3 3M12 15h5"/>'),
    "chat": ("Your chat", '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>'),
    "keys": ("Keys", '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 7l3 3"/>'),
}
DOT_ICON = '<circle cx="12" cy="12" r="4"/>'


def g(d, *path, default=None):
    for p in path:
        if not isinstance(d, dict) or p not in d:
            return default
        d = d[p]
    return d


def level(v):
    v = str(v or "").lower()
    return v if v in LEVELS else "unknown"


def num(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def fmt(n):
    n = num(n)
    return f"{n/1000:.0f}k" if n >= 10000 else f"{n:,}"


def plural(n, word, words=None):
    return f"{n} {word if n == 1 else (words or word + 's')}"


def ring(lv, letter, size):
    c, track, ink, frac = LEVELS[lv]
    return (f'<svg class="ring" width="{size}" height="{size}" viewBox="0 0 36 36">'
            f'<circle cx="18" cy="18" r="15.5" fill="none" stroke="{track}" stroke-width="4"/>'
            f'<circle class="draw" pathLength="1" cx="18" cy="18" r="15.5" fill="none" stroke="{c}" stroke-width="4" '
            f'stroke-linecap="round" stroke-dasharray="1" style="stroke-dashoffset:{1-frac:.2f}" transform="rotate(-90 18 18)"/>'
            f'<text x="18" y="22.5" text-anchor="middle" font-size="12" font-weight="700" fill="{ink}" font-family="Geist,sans-serif">{letter}</text></svg>')


def a_ext(url, text):
    h = safe_href(url) if url else None
    if not h:
        return inline(text)
    attrs = ' target="_blank" rel="noopener"' if re.match(r"https?://", h) else ""
    return f'<a href="{html.escape(h)}"{attrs}>{inline(text)}</a>'


def day(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def mon(d):
    return d.strftime("%b ") + str(d.day)


def footer():
    return ('<footer class="madeby">Made with <a href="https://github.com/intiquesoftware/vet-this" target="_blank" rel="noopener">vet-this</a>, '
            'a free, open-source skill from <a href="https://intiquesoftware.com" target="_blank" rel="noopener">Intique Software</a>. '
            'See what else we make.</footer>')


def claim_counts(claims):
    c = {"holds": 0, "partly": 0, "fails": 0, "unverified": 0}
    for x in claims:
        r = str(x.get("result", "")).lower()
        c[r if r in c else "unverified"] += 1
    return c


def hero_meta(d):
    bits = []
    if d.get("reviewed"):
        bits.append("Reviewed " + inline(d["reviewed"]))
    src = d.get("source") or {}
    if isinstance(src, dict) and (src.get("label") or src.get("url")):
        bits.append(a_ext(src.get("url"), src.get("label") or src.get("url")))
    if d.get("version"):
        bits.append(inline(d["version"]))
    return bits

# --------------------------------------------------------------------------------------------
# Health (from stats.json)
# --------------------------------------------------------------------------------------------


def stars_card(st):
    stars, age = num(st.get("stars")), max(num(st.get("age_days"), 1), 1)
    created, fetched = day(st.get("created_at")), day(st.get("fetched_on")) or dt.date.today()
    per_day = st.get("stars_per_day", round(stars / age, 1))
    top = max(stars, 1)
    step = 10 ** max(0, len(str(top)) - 1)
    ymax = max(step, math.ceil(top / step) * step)
    y = lambda v: 62 - 54 * v / ymax
    grid = "".join(f'<line x1="34" x2="376" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#eef0f3"/>'
                   f'<text x="28" y="{y(v)+3.5:.1f}" text-anchor="end">{fmt(v)}</text>' for v in (0, ymax // 2, ymax))
    months = ""
    if created and fetched > created:
        span = (fetched - created).days or 1
        m = dt.date(created.year, created.month, 1)
        labels = []
        while m <= fetched:
            if m >= created:
                labels.append((34 + 340 * (m - created).days / span, m.strftime("%b")))
            m = dt.date(m.year + (m.month == 12), m.month % 12 + 1, 1)
        if len(labels) > 6:
            labels = labels[::math.ceil(len(labels) / 6)]
        months = "".join(f'<text x="{x:.1f}" y="76" text-anchor="middle">{t}</text>' for x, t in labels)
    chart = (f'<svg viewBox="0 0 380 80" width="100%" height="70"><title>GitHub does not share day-by-day star history, '
             f'so this is the average pace from launch to review.</title><g font-size="10" fill="#7d8390">{grid}{months}</g>'
             f'<path d="M34,62 L374,{y(stars):.1f} L374,62 Z" fill="#14c8e8" fill-opacity=".14"/>'
             f'<path d="M34,62 L374,{y(stars):.1f}" fill="none" stroke="#2b5cff" stroke-width="2.5"/>'
             f'<circle cx="374" cy="{y(stars):.1f}" r="4" fill="#2b5cff"/>'
             f'<text x="60" y="20" font-size="10" fill="#7d8390">average pace</text></svg>')
    b = st.get("benchmark")
    ladder = ""
    if isinstance(b, dict) and num(b.get("total")):
        total = num(b["total"])
        pct = max(1, math.ceil(100 * num(b.get("at_least_these_stars")) / total))
        pos = lambda v: min(100, 100 * math.log10(max(v, 1)) / 6)
        ladder = (f'<div class="lt"><b>Top {pct}%</b> of {total:,} repos tagged {inline(b.get("topic", ""))}</div>'
                  f'<div class="lbar"><span class="mk" style="left:{pos(stars):.1f}%"><i></i></span>'
                  f'<span class="mk2" style="left:{pos(10000):.1f}%" title="{num(b.get("with_10k"))} repos have 10,000+ stars"></span>'
                  f'<span class="mk2" style="left:{pos(num(b.get("biggest"))):.1f}%" title="The biggest has {num(b.get("biggest")):,} stars"></span></div>'
                  f'<div class="lticks"><span class="first" style="left:0">1</span><span class="me" style="left:{pos(stars):.1f}%">{fmt(stars)}</span>'
                  f'<span style="left:66.7%">10k</span><span class="last" style="left:100%">1M</span></div>'
                  f'<div class="lnote">{num(b.get("with_1k"))} have 1k+, {num(b.get("with_10k"))} have 10k+, the biggest has {fmt(b.get("biggest"))}.</div>')
    return (f'<section class="box s3 hcard rise d5"><div class="top"><span class="n">{stars:,}</span>'
            f'<span class="u">stars · about {per_day} a day</span></div>{chart}{ladder}</section>')


def age_card(st):
    age = num(st.get("age_days"))
    created, fetched = day(st.get("created_at")), day(st.get("fetched_on")) or dt.date.today()
    pushed = day(st.get("pushed_at"))
    tl = ""
    if created and fetched and fetched > created:
        span = (fetched - created).days
        pp = min(100, max(0, 100 * ((pushed or fetched) - created).days / span))
        tl = (f'<div class="tl"><div class="track2"></div><div class="done" style="width:{pp:.0f}%"></div>'
              f'<span class="flag" style="left:{pp:.0f}%">last push</span>'
              f'<span class="dot first" style="left:0"></span><span class="dot" style="left:{pp:.0f}%"></span>'
              f'<span class="dot end last" style="left:100%"></span>'
              f'<span class="lbl first" style="left:0">{mon(created)} · created</span>'
              + (f'<span class="lbl" style="left:{pp:.0f}%">{mon(pushed)}</span>' if pushed and 12 < pp < 80 else "")
              + f'<span class="lbl last" style="left:100%">{mon(fetched)}</span></div>')
    b = st.get("benchmark")
    ladder = ""
    if isinstance(b, dict) and num(b.get("total")):
        total = num(b["total"])
        older = round(100 * num(b.get("created_after_this")) / total)
        past6 = round(100 * num(b.get("older_than_6_months")) / total)
        scale = max(400, age * 1.15)
        p = lambda days: min(100, 100 * days / scale)
        ladder = (f'<div class="lt"><b>Older than {older}%</b> of repos tagged {inline(b.get("topic", ""))}</div>'
                  f'<div class="abar"><span class="seg" style="left:0;width:{p(91):.1f}%;background:#ddd0ff;border-radius:99px 0 0 99px"></span>'
                  f'<span class="seg" style="left:{p(91):.1f}%;width:{p(182)-p(91):.1f}%;background:#ddf4ff"></span>'
                  f'<span class="seg" style="left:{p(182):.1f}%;width:{100-p(182):.1f}%;background:#c9d5ff;border-radius:0 99px 99px 0"></span>'
                  f'<span class="mk" style="left:{p(age):.1f}%"><i></i></span></div>'
                  f'<div class="lticks"><span class="first" style="left:0">0</span><span class="me" style="left:{p(age):.1f}%">{age} d</span>'
                  f'<span style="left:{p(182):.1f}%">6 mo</span><span style="left:{p(365):.1f}%">1 yr</span></div>'
                  f'<div class="lnote">{past6}% of them are past 6 months.</div>')
    return (f'<section class="box s3 hcard rise d5"><div class="top"><span class="n">{age}</span>'
            f'<span class="u">days old · last push {plural(num(st.get("days_since_push")), "day")} ago</span></div>{tl}{ladder}</section>')


def commits_card(st):
    commits, people = num(st.get("commits")), num(st.get("contributors"))
    by_day = st.get("commits_by_day") or {}
    fetched = day(st.get("fetched_on")) or dt.date.today()
    cal = ""
    if by_day:
        first = min(filter(None, (day(k) for k in by_day)), default=fetched)
        weeks = max(4, min(15, (fetched - first).days // 7 + 1))
        end = fetched + dt.timedelta(days=(5 - fetched.weekday()) % 7)  # through Saturday
        start = end - dt.timedelta(days=7 * weeks - 1)
        cols, mo = [], []
        for w in range(weeks):
            cells = []
            for k in range(7):
                d = start + dt.timedelta(days=7 * w + k)
                if d > fetched:
                    cells.append('<i class="x"></i>')
                    continue
                n = num(by_day.get(d.isoformat()))
                lv = 0 if n == 0 else 1 if n == 1 else 2 if n <= 3 else 3 if n <= 9 else 4
                cells.append(f'<i class="l{lv}" title="{plural(n, "commit")} on {mon(d)}"></i>')
            cols.append('<div class="wk">' + "".join(cells) + "</div>")
            wd = start + dt.timedelta(days=7 * w)
            mo.append(f"<span>{wd.strftime('%b')}</span>" if w == 0 or wd.day <= 7 else "<span></span>")
        tmpl = f"grid-template-columns:repeat({weeks},9px)"
        cal = (f'<div class="cal"><div class="mo" style="{tmpl}">{"".join(mo)}</div>'
               f'<div class="weeks" style="{tmpl}">{"".join(cols)}</div>'
               '<div class="lg">Less <i class="l0"></i><i class="l1"></i><i class="l2"></i><i class="l3"></i><i class="l4"></i> More</div></div>')
    who, capline = "", ""
    top = [c for c in (st.get("contributors_top") or []) if isinstance(c, dict)]
    if top:
        total = sum(num(c.get("commits")) for c in top) or 1
        lead = top[0]
        share = round(100 * num(lead.get("commits")) / total)
        rest = top[1:6]
        colors = ["#14c8e8", "#2b5cff"] + ["#8b93a3"] * 4
        who = (f'<div class="who"><div class="lead"><span class="person big" style="background:#2b5cff">{PERSON}</span>'
               f'<div><b>{share}%</b><br><span>{inline(lead.get("login", ""))}</span></div></div>'
               + (f'<div class="rest">' + "".join(f'<span class="person" style="background:{colors[i]}" title="{html.escape(str(c.get("login", "")))}: '
                                                 f'{plural(num(c.get("commits")), "commit")}">{PERSON}</span>' for i, c in enumerate(rest)) + "</div>"
                  f'<div class="restl">{plural(len(top) - 1, "other")}</div>' if rest else "") + "</div>")
        capline = ("Mostly one developer." if share >= 80 else f"Shared: the top person made {share}%.")
    return (f'<section class="box s3 hcard rise d6"><div class="top"><span class="n">{commits:,}</span>'
            f'<span class="u">commits · {plural(people, "contributor")}</span></div>'
            f'<div class="viz">{cal}{who}</div>' + (f'<div class="cap">{capline}</div>' if capline else "") + "</section>")


def semver(tag):
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", str(tag))
    return [m.group(1), m.group(2), m.group(3) or "0"] if m else None


def releases_card(st):
    rel = [r for r in (st.get("releases") or []) if isinstance(r, dict) and day(r.get("date"))]
    fetched = day(st.get("fetched_on")) or dt.date.today()
    if not rel:
        return ('<section class="box s3 hcard rise d6"><div class="top"><span class="n">0</span><span class="u">releases</span></div>'
                f'<div class="cap">No GitHub releases yet. Last push {plural(num(st.get("days_since_push")), "day")} ago.</div></section>')
    rel.sort(key=lambda r: r["date"])
    first, last = day(rel[0]["date"]), day(rel[-1]["date"])
    created = day(st.get("created_at")) or first
    start = min(created, first)
    span = max((fetched - start).days, 1)
    x = lambda d: 100 * (d - start).days / span
    groups = {}
    for r in rel:
        groups.setdefault(r["date"][:10], []).append(r["tag"])
    dots, labels, prev_minor = [], [], None
    items = sorted(groups.items())
    for i, (d, tags) in enumerate(items):
        dd = day(d)
        sv = semver(tags[-1])
        minor = sv[:2] if sv else None
        is_last = i == len(items) - 1
        is_minor = minor != prev_minor
        prev_minor = minor
        cls = "rd last" if is_last else "rd minor" if is_minor else "rd"
        count = f"<b>{len(tags)}</b>" if len(tags) > 1 and not is_last else ""
        dots.append(f'<span class="{cls}" style="left:{x(dd):.1f}%" title="{html.escape(", ".join(tags))} · {mon(dd)}">{count}</span>')
        if is_minor and sv and not is_last:
            labels.append((x(dd), f"v{sv[0]}.{sv[1]}"))
    lab_html, last_x = [], -100
    for i, (px, t) in enumerate(labels):
        if px - last_x >= 9:
            lab_html.append(f'<span class="rv{" first" if not lab_html else ""}" style="left:{px:.1f}%">{t}</span>')
            last_x = px
    quiet = (fetched - last).days
    gap = (f'<span class="gap" style="left:{x(last):.1f}%;width:{100-x(last):.1f}%"><em>{quiet} days quiet</em></span>' if quiet >= 14 else "")
    sv = semver(rel[-1]["tag"])
    ver = ""
    if sv:
        ver = ('<span class="semver">' + "".join(('<span class="z">' if j == 0 and sv[0] == "0" else "<span>") + html.escape(p) + "</span>" for j, p in enumerate(sv))
               + "</span>")
    note = "pre-1.0, expect changes" if sv and sv[0] == "0" else ""
    days = max((fetched - start).days, 1)
    every = f" · about every {round(days / len(rel))} days" if len(rel) > 1 else ""
    return (f'<section class="box s3 hcard rise d6"><div class="top"><span class="n">{len(rel)}</span>'
            f'<span class="u">{"release" if len(rel) == 1 else "releases"} in {days} days{every}</span></div>'
            f'<div class="rtl"><div class="rtrack"></div>{gap}{"".join(dots)}<div class="rlabels">{"".join(lab_html)}</div></div>'
            f'<div class="relfoot">{ver}<span class="cap">latest · {mon(last)}{" · " + note if note else ""}</span></div></section>')


def media_card(d):
    m = d.get("media") if isinstance(d.get("media"), dict) else {}
    facts = []
    for key, lab in (("channel", "channel"), ("posted", "posted"), ("views", "views"), ("length", "length")):
        if m.get(key) not in (None, ""):
            v = f"{num(m[key]):,}" if key == "views" and str(m[key]).isdigit() else str(m[key])
            facts.append(f'<div class="fact"><span class="n">{inline(v)}</span><span class="u hcard"><span class="u">{lab}</span></span></div>')
    thumbs = [f'<img src="{html.escape(h)}" alt="">' for h in (safe_href(s) for s in (m.get("frames") or [])[:4])
              if h and not re.match(r"https?://", h)]
    link_ = a_ext(m.get("url"), "Open the source") if m.get("url") else ""
    return ('<section class="box s12 rise d5"><div class="media">'
            + (f'<div class="thumbs">{"".join(thumbs)}</div>' if thumbs else "")
            + f'<div><div class="sub">No repo to measure</div><div class="facts">{"".join(facts) or "<span class=small>Only the post itself was reviewed.</span>"}</div>'
            + (f'<p class="small" style="margin-top:.5rem">{link_}</p>' if link_ else "") + "</div></div></section>")

# --------------------------------------------------------------------------------------------
# Dashboard (comp B)
# --------------------------------------------------------------------------------------------


def verdict_head(lv, letter, name, word):
    return (f'<div class="head lv-{lv}">{ring(lv, letter, 38)}'
            f'<div><div class="q">{name}</div><div class="word">{inline(word)}</div></div></div>')


def dash_hype(h):
    lv = level(h.get("level"))
    claims = [c for c in (h.get("claims") or []) if isinstance(c, dict)]
    out = verdict_head(lv, "A", "Hype", h.get("verdict", "Not judged"))
    if claims:
        c = claim_counts(claims)
        segs = "".join(f'<i class="{MARKS.get(str(x.get("result", "")).lower(), MARKS["unverified"])[0]}"></i>' for x in claims)
        out += (f'<div class="score"><span class="big">{c["holds"]}<small>/{len(claims)}</small></span><div style="flex:1">'
                f'<div class="segs" style="grid-template-columns:repeat({len(claims)},1fr)">{segs}</div>'
                f'<div class="legend"><span><b class="dotc ok"></b>{c["holds"]} hold</span><span><b class="dotc part"></b>{c["partly"]} partly</span>'
                f'<span><b class="dotc no"></b>{c["fails"]} don\'t</span>'
                + (f'<span><b class="dotc unk"></b>{c["unverified"]} unverified</span>' if c["unverified"] else "") + "</div></div></div>")
        out += '<ul class="claims">' + "".join(
            f'<li><span class="mark {MARKS.get(str(x.get("result", "")).lower(), MARKS["unverified"])[0]}">{MARKS.get(str(x.get("result", "")).lower(), MARKS["unverified"])[1]}</span>'
            f'{inline(x.get("claim", ""))}<span class="note">{inline(x.get("note", ""))}</span></li>' for x in claims[:6]) + "</ul>"
    elif h.get("why"):
        out += f'<p class="small">{inline(h["why"])}</p>'
    return f'<section class="rise d3 box s4">{out}</section>'


def dash_safety(s):
    lv = level(s.get("level"))
    out = verdict_head(lv, "B", "Safety", s.get("verdict", "Not judged"))
    reach = [r for r in (s.get("reach") or []) if isinstance(r, dict)]
    if s.get("nothing_to_install"):
        out += f'<div class="noinstall">Nothing to install. {inline(s.get("why", ""))}</div>'
    elif reach:
        tiles = []
        for r in reach[:5]:
            key = str(r.get("what", "")).lower()
            name, icon = ICONS.get(key, (r.get("name") or key.title() or "Other", DOT_ICON))
            st = str(r.get("state", "unknown")).lower()
            st = st if st in ("none", "limited", "yes", "unknown") else "unknown"
            tiles.append(f'<div class="reach {st}" title="{html.escape(str(r.get("detail", "")))}"><span class="ico"><svg viewBox="0 0 24 24" fill="none" '
                         f'stroke="currentColor" stroke-width="2">{icon}</svg></span><span class="rl">{inline(r.get("name") or name)}</span>'
                         f'<span class="rs">{inline(r.get("label", st))}</span></div>')
        out += ('<div class="sub2">What it can touch on your computer <span class="hint">(hover a tile for details)</span></div>'
                f'<div class="reachgrid" style="grid-template-columns:repeat({len(tiles)},1fr)">{"".join(tiles)}</div>')
    elif s.get("why"):
        out += f'<p class="small">{inline(s["why"])}</p>'
    scan = s.get("scan") if isinstance(s.get("scan"), dict) else None
    if scan and not s.get("nothing_to_install"):
        out += ('<div class="scanrow"><span class="sl">Scan</span>'
                + "".join(f'<span class="pill"><b class="dotc {c}"></b>{num(scan.get(k))} {k}</span>'
                          for k, c in (("high", "hi"), ("medium", "md"), ("low", "lo"), ("dismissed", "gr"))) + "</div>")
    return f'<section class="rise d4 box s4">{out}</section>'


def dots(n):
    n = max(0, min(3, num(n)))
    return '<span class="dots">' + "".join('<i class="on"></i>' if i < n else "<i></i>" for i in range(3)) + "</span>"


def dash_fit(f):
    lv = level(f.get("level"))
    out = verdict_head(lv, "C", "Fit", f.get("verdict", "Not judged"))
    ov = f.get("overlaps")
    helps = [h for h in (f.get("helps_with") or []) if h]
    if ov is not None or helps:
        out += '<div class="fitgrid">'
        if ov is not None:
            n = num(ov)
            out += (f'<div class="ov"><span class="big{" has" if n else ""}">{n}</span><span class="ol">{"overlap" if n == 1 else "overlaps"} with<br>your tools</span></div>')
        if helps:
            out += '<div><div class="sub2">Helps with</div>' + "".join(f'<span class="use">{inline(h)}</span>' for h in helps[:4]) + "</div>"
        out += "</div>"
    rows = ""
    if f.get("money"):
        rows += f'<div class="cr"><span>Money</span><span class="cv">{inline(f["money"])}</span></div>'
    for key, lab in (("setup", "Setup"), ("upkeep", "Upkeep")):
        v = f.get(key)
        if isinstance(v, dict):
            rows += f'<div class="cr"><span>{lab}</span>{dots(v.get("level"))}<span class="cn">{inline(v.get("note", ""))}</span></div>'
    if rows:
        out += f'<div class="cost">{rows}</div>'
    if not (ov is not None or helps or rows) and f.get("why"):
        out += f'<p class="small">{inline(f["why"])}</p>'
    return f'<section class="rise d5 box s4">{out}</section>'


def next_block(d, cls):
    n = d.get("next") if isinstance(d.get("next"), dict) else {}
    if not (n.get("ask") or n.get("run")):
        return ""
    rows = ""
    if n.get("ask"):
        rows += f'<div class="opt"><span class="lab">Ask Claude</span><span class="ask">"{inline(n["ask"])}"</span></div>'
    if n.get("run"):
        rows += f'<div class="opt"><span class="lab">Or run it</span><code>{html.escape(str(n["run"]))}</code></div>'
    return rows if cls is None else f'<section class="{cls}"><div class="sub">What to do</div>{rows}</section>'


def sources_list(d):
    items = []
    for s in d.get("sources") or []:
        if isinstance(s, dict):
            items.append(f'<li>{a_ext(s.get("url"), s.get("label") or s.get("url") or "")}</li>')
        elif s:
            items.append(f"<li>{inline(s)}</li>")
    return "".join(items)


def render_dashboard(d, st, body, title):
    lv = {k: level(g(d, k, "level")) for k in ("hype", "safety", "fit")}
    meta = hero_meta(d)
    p = [f'<header class="hero rise d1"><div><div class="kicker">vet-this report</div><h1>{inline(d.get("subject") or title)}</h1>'
         + (f'<p class="what">{inline(d["what"])}</p>' if d.get("what") else "") + "</div>"
         f'<div class="meta">{"<br>".join(meta)}</div></header>']
    chips = "".join(f'<span class="sc lv-{lv[k]}"><b>{L}</b> {n} · {inline(g(d, k, "verdict", default="Not judged"))}</span>'
                    for k, L, n in (("hype", "A", "Hype"), ("safety", "B", "Safety"), ("fit", "C", "Fit")))
    p.append(f'<section class="summary rise d2"><div class="slab">Summary</div><div>'
             f'<div class="sverdict">{inline(d.get("recommendation", "See the write-up"))}</div>'
             + (f'<p class="stext">{inline(d["summary"])}</p>' if d.get("summary") else "")
             + f'<div class="schips">{chips}</div></div></section>')
    p.append('<div class="more rise d3"><span>More detail</span></div><div class="band rise d3">Verdicts</div>')
    p.append(dash_hype(d.get("hype") if isinstance(d.get("hype"), dict) else {}))
    p.append(dash_safety(d.get("safety") if isinstance(d.get("safety"), dict) else {}))
    p.append(dash_fit(d.get("fit") if isinstance(d.get("fit"), dict) else {}))
    p.append('<div class="band rise d5">Health</div>')
    if st:
        p += [stars_card(st), age_card(st), commits_card(st), releases_card(st)]
    else:
        p.append(media_card(d))
    lower = []
    nb = next_block(d, "rise d6 box s4 next")
    if nb:
        lower.append(nb)
    ev = [e for e in (d.get("evidence") or []) if isinstance(e, dict)]
    if ev:
        lower.append('<section class="rise d6 box s4"><div class="sub">Evidence</div><table class="ev">'
                     + "".join(f'<tr><td>{inline(e.get("label", ""))}</td><td>{inline(e.get("text", ""))}</td></tr>' for e in ev[:5]) + "</table></section>")
    if d.get("not_checked"):
        lower.append(f'<section class="rise d6 box s2"><div class="sub">Not checked</div><p class="small">{inline(d["not_checked"])}</p></section>')
    src = sources_list(d)
    if src:
        lower.append(f'<section class="rise d6 box s2"><div class="sub">Sources</div><ul class="src">{src}</ul></section>')
    if lower:
        # Spread whatever is present across the 12 columns.
        spans = {4: [4, 4, 2, 2], 3: [4, 4, 4], 2: [6, 6], 1: [12]}[len(lower)]
        p.append('<div class="band rise d6">Next step and proof</div>')
        p += [re.sub(r"\bs[0-9]+\b", f"s{n}", blk, count=1) for blk, n in zip(lower, spans)]
    if body.strip():
        p.append(f'<details class="writeup"><summary>Full write-up</summary><div class="md">{body}</div></details>')
    p.append(footer())
    return page(f"vet-this: {d.get('subject') or title}", DASH_CSS, '<div class="dash">' + "\n".join(p) + "</div>")

# --------------------------------------------------------------------------------------------
# Report page (comp A)
# --------------------------------------------------------------------------------------------


def report_health(st, d):
    if not st:
        m = d.get("media") if isinstance(d.get("media"), dict) else {}
        bits = [f"{k}: {inline(m[k])}" for k in ("channel", "posted", "views") if m.get(k) not in (None, "")]
        return ('<h2 class="sec">Health</h2><p class="read">No repo to measure. '
                + (" · ".join(bits) + "." if bits else "Only the post itself was reviewed.") + "</p>")
    stars, age = num(st.get("stars")), num(st.get("age_days"))
    spark = (f'<svg width="100%" height="26" viewBox="0 0 120 26" preserveAspectRatio="none"><polyline fill="none" stroke="#2b5cff" '
             f'stroke-width="2" points="0,24 120,{24 - 20 * min(1, stars / max(stars, 1)):.0f}"/></svg>')
    rel = [r for r in (st.get("releases") or []) if isinstance(r, dict)]
    latest = sorted(rel, key=lambda r: r.get("date", ""))[-1] if rel else None
    tiles = [(f"{stars:,}", f"stars · about {st.get('stars_per_day', 0)} a day", spark),
             (f"{age} d", f"old · pushed {num(st.get('days_since_push'))} d ago", ""),
             (str(num(st.get("contributors"))), f"contributors · {num(st.get('commits')):,} commits", ""),
             (inline(latest["tag"]) if latest else "none", f"latest release · {inline(latest['date'])}" if latest else "no GitHub releases", "")]
    out = '<h2 class="sec">Health</h2><div class="stats">' + "".join(
        f'<div class="stat"><div class="n">{n}</div><div class="l">{l}</div>{x}</div>' for n, l, x in tiles) + "</div>"
    b = st.get("benchmark")
    if isinstance(b, dict) and num(b.get("total")):
        pct = max(1, math.ceil(100 * num(b.get("at_least_these_stars")) / num(b["total"])))
        older = round(100 * num(b.get("created_after_this")) / num(b["total"]))
        out += f'<p class="read">Top {pct}% by stars and older than {older}% of the {num(b["total"]):,} repos tagged {inline(b.get("topic", ""))}.</p>'
    return out


def render_report(d, st, body, title):
    if not d:  # older reports: the write-up is the whole page
        return page(title, REPORT_CSS, f'<main><div class="md plain">{body}</div>{footer()}</main>')
    lv = {k: level(g(d, k, "level")) for k in ("hype", "safety", "fit")}
    meta = hero_meta(d)
    p = [f'<header class="hero rise d1"><div class="kicker">vet-this report</div><h1>{inline(d.get("subject") or title)}</h1>'
         + (f'<p class="what">{inline(d["what"])}</p>' if d.get("what") else "")
         + (f'<div class="meta">{" · ".join(meta)}</div>' if meta else "") + "</header>"]
    p.append(f'<div class="rec rise d2"><div class="lab">Recommendation</div><div class="val">{inline(d.get("recommendation", "See the write-up"))}</div></div>')
    cards = ""
    for k, L, n in (("hype", "A", "Hype"), ("safety", "B", "Safety"), ("fit", "C", "Fit")):
        why = g(d, k, "why")
        cards += (f'<div class="v lv-{lv[k]}">{ring(lv[k], L, 52)}<div><div class="q">{n}</div>'
                  f'<div class="word">{inline(g(d, k, "verdict", default="Not judged"))}</div>'
                  + (f"<p>{inline(why)}</p>" if why else "") + "</div></div>")
    p.append(f'<div class="verdicts rise d3">{cards}</div>')
    if d.get("summary"):
        p.append(f'<div class="bottom rise d4">{inline(d["summary"])}</div>')
    nb = next_block(d, None)
    if nb:
        p.append(f'<div class="next rise d4"><div class="t">Next step</div>{nb}</div>')
    claims = [c for c in (g(d, "hype", "claims") or []) if isinstance(c, dict)]
    if claims:
        c = claim_counts(claims)
        p.append(f'<h2 class="sec">Hype <span class="tag lv-{lv["hype"]}">{c["holds"]} of {len(claims)} hold</span></h2><ul class="claims">'
                 + "".join(f'<li><span class="mark {MARKS.get(str(x.get("result", "")).lower(), MARKS["unverified"])[0]}">'
                           f'{MARKS.get(str(x.get("result", "")).lower(), MARKS["unverified"])[1]}</span>{inline(x.get("claim", ""))}'
                           f'<span class="note">{inline(x.get("note", ""))}</span></li>' for x in claims) + "</ul>")
    p.append(report_health(st, d))
    s = d.get("safety") if isinstance(d.get("safety"), dict) else {}
    scan = s.get("scan") if isinstance(s.get("scan"), dict) else None
    reach = [r for r in (s.get("reach") or []) if isinstance(r, dict)]
    if scan or reach or s.get("nothing_to_install"):
        issues = num(g(scan or {}, "high")) + num(g(scan or {}, "medium"))
        tag = f'<span class="tag lv-{lv["safety"]}">{plural(issues, "issue")}</span>' if scan else ""
        meter = ""
        if scan:
            top = max(1, *(num(scan.get(k)) for k in ("high", "medium", "low", "dismissed")))
            meter = '<div class="box">' + "".join(
                f'<div class="bar"><span>{k.title()}</span><div class="track"><div class="fill" style="width:{100*num(scan.get(k))/top:.0f}%;background:{col}"></div></div><span>{num(scan.get(k))}</span></div>'
                for k, col in (("high", "#ff3d7f"), ("medium", "#9b5cff"), ("low", "#c4adff"), ("dismissed", "#c3c7cf"))) + "</div>"
        lines = ""
        if s.get("nothing_to_install"):
            lines = f'<div class="box">Nothing to install. {inline(s.get("why", ""))}</div>'
        elif reach:
            lines = '<div class="box"><ul class="reachlist">' + "".join(
                f'<li><b>{inline(r.get("name") or ICONS.get(str(r.get("what", "")).lower(), (str(r.get("what", "")).title(),))[0])}</b>'
                f'<span>{inline(r.get("label", ""))}{": " + inline(r["detail"]) if r.get("detail") else ""}</span></li>' for r in reach) + "</ul></div>"
        p.append(f'<h2 class="sec">Safety {tag}</h2><div class="safety">{meter}{lines}</div>' if meter else f'<h2 class="sec">Safety {tag}</h2>{lines}')
    f = d.get("fit") if isinstance(d.get("fit"), dict) else {}
    cards = []
    if f.get("overlaps") is not None:
        cards.append(("Overlaps", "None." if num(f["overlaps"]) == 0 else plural(num(f["overlaps"]), "tool") + " you have already does this."))
    if f.get("helps_with"):
        cards.append(("Where it helps", ", ".join(str(h) for h in f["helps_with"]) + "."))
    cost = [str(f["money"])] if f.get("money") else []
    cost += [str(g(f, k, "note")) for k in ("setup", "upkeep") if g(f, k, "note")]
    if cost:
        cards.append(("Cost", ". ".join(cost) + "."))
    if cards:
        p.append('<h2 class="sec">Fit</h2><div class="fit">' + "".join(
            f'<div class="box"><h3>{t}</h3><p>{inline(x)}</p></div>' for t, x in cards) + "</div>")
    if body.strip():
        p.append(f'<h2 class="sec">Details</h2><details><summary>Full write-up</summary><div class="md">{body}</div></details>')
    return page(f"vet-this: {d.get('subject') or title}", REPORT_CSS, "<main>" + "\n".join(p) + footer() + "</main>")

# --------------------------------------------------------------------------------------------


def page(title, css, body):
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(title)}</title>{FONTS}<style>{BASE_CSS}{css}</style></head>'
            f"<body>{body}</body></html>")


def main():
    ap = argparse.ArgumentParser(description="report.md to report.html (report page or dashboard)")
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--layout", choices=("report", "dashboard"), default="report")
    ap.add_argument("--stats", help="stats.json from repo_stats.py (default: stats.json next to report.md, if any)")
    a = ap.parse_args()
    dst = a.dst or re.sub(r"\.md$", "", a.src) + ".html"
    data, rest, err = split_vet_data(open(a.src, encoding="utf-8").read())
    if err:
        print(f"warning: {err}; rendering the write-up only", file=sys.stderr)
    stats_path = a.stats or os.path.join(os.path.dirname(os.path.abspath(a.src)), "stats.json")
    st = None
    if os.path.isfile(stats_path):
        try:
            st = json.load(open(stats_path, encoding="utf-8"))
            if not isinstance(st, dict) or "error" in st or "stars" not in st:
                st = None
        except (OSError, json.JSONDecodeError):
            print(f"warning: could not read {stats_path}; Health shows no repo data", file=sys.stderr)
    title, body = convert(rest)
    body = re.sub(r"^<h1>.*?</h1>\s*", "", body) if data else body
    layout = a.layout
    if layout == "dashboard" and not data:
        print("warning: no vet-data block, so the dashboard has nothing to draw; wrote the report page instead", file=sys.stderr)
        layout = "report"
    out = render_dashboard(data, st, body, title) if layout == "dashboard" else render_report(data, st, body, title)
    open(dst, "w", encoding="utf-8").write(out)
    print(dst)


if __name__ == "__main__":
    main()
