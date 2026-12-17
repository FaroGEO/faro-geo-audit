<div align="center">

<img src="docs/img/logo.svg" width="36" alt="">

# Faro GEO Audit

**An open-source Claude skill that audits a website for SEO and GEO —<br>can AI read your site, and does the web give AI a reason to name you?**

[Live example report](https://farogeo.github.io/faro-geo-audit/example/) · [PDF](examples/farogeo.it/faro-audit-farogeo.it.pdf) · [How it works](#how-it-works) · [Install](#install) · [farogeo.it](https://farogeo.it)

<img src="docs/img/cover.jpg" alt="Cover of a Faro GEO audit report" width="820">

</div>

---

**GEO** (Generative Engine Optimization) is the work of getting a business named and cited in the answers of ChatGPT, Gemini, Claude, Perplexity and Google AI Mode.

This is the audit we run at [Faro](https://farogeo.it) before every first call with a client, packaged as a skill anyone can use. Give Claude a domain; you get back a branded HTML + PDF report with a score, every issue explained in four parts (*what we found · why it matters · how to fix it · evidence*) and a 90-day plan.

No API keys. No paid SEO tools. Plain HTTP, public DNS, BeautifulSoup, Playwright and Claude's own web search.

## What it checks

| | |
|---|---|
| **Domain** | http / https / www / bare redirects, DNS records, HSTS, CSP and security headers |
| **AI crawlers** | robots.txt per user-agent, `llms.txt`, and how the site actually answers GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, PerplexityBot, Google-Extended, Googlebot, bingbot |
| **Pages** | every sitemap URL: title and description length, canonical, H1/H2, OG tags, images without alt, words readable **without JavaScript** |
| **Client-side traps** | content that only exists after `fetch()` — invisible to AI crawlers that don't run JS |
| **Structured data** | JSON-LD types, consistency with positioning, `sameAs` entity links, dates |
| **Off-site visibility** | brand searches and real customer questions: **who shows up instead of you** |

## What you get

<table>
<tr>
<td width="50%"><img src="docs/img/summary.jpg" alt="Summary with score ring and sub-scores"></td>
<td width="50%"><img src="docs/img/issue.jpg" alt="An issue card with findings, fix and competitor table"><br><br><img src="docs/img/plan.jpg" alt="90-day action plan"></td>
</tr>
</table>

- **Score out of 100** with five sub-scores: Technical, Content, Structured data, Authority, Visibility in AI
- **8-12 issues** ranked Critical / High / Medium, each with concrete fix steps and raw evidence
- **"Who shows up instead"** tables from real searches
- **90-day plan** where every action points back to an issue
- **One self-contained HTML file** (font, logo and screenshot inlined, `noindex`) + **A4 PDF**
- Labels in **English and Italian**

The example in [`examples/farogeo.it`](examples/farogeo.it) is Faro auditing its own site. It scores 74: clean on the technical side, weak where it hurts most for a GEO company — off-site authority. We publish it as is.

## How it works

```
skill/faro-geo-audit/
├── SKILL.md                    the method: what to check, how to judge, how to write it up
├── scripts/
│   ├── collect.py              crawl + DNS + headers + robots/sitemap/llms.txt + AI bots  →  raw.json
│   ├── screenshot.py           1440×900 home screenshot (closes cookie banners)
│   └── build_report.py         report.json  →  HTML + PDF
├── references/report-schema.md
└── assets/                     Manrope font (SIL OFL)
```

1. `collect.py` gathers the hard evidence.
2. Claude reads it, digs further where something looks off, and runs brand + category searches.
3. Claude writes `report.json`: issues, strengths, score, plan. The judgement lives in `SKILL.md`.
4. `build_report.py` renders it.

## Install

**Claude Code**

```bash
git clone https://github.com/farogeo/faro-geo-audit
cp -r faro-geo-audit/skill/faro-geo-audit ~/.claude/skills/
pip install -r faro-geo-audit/skill/faro-geo-audit/scripts/requirements.txt && playwright install chromium
```

Then ask: *"Run a GEO audit of example.com"*.

**Claude app** — zip the skill folder and upload it as a custom skill:

```bash
cd skill && zip -r faro-geo-audit.zip faro-geo-audit
```

**Scripts only** — no Claude needed for collection and rendering:

```bash
python skill/faro-geo-audit/scripts/collect.py example.com --out raw.json
python skill/faro-geo-audit/scripts/screenshot.py https://example.com --out home.jpg
# write report.json (see references/report-schema.md)
python skill/faro-geo-audit/scripts/build_report.py report.json --out audit.html --pdf
```

## Limits, honestly

- Web search shows **where AI starts looking**, not how often it names you. Real citation rates need the same questions asked to each engine, repeatedly. That's what [Faro](https://farogeo.it) does every week.
- The crawler test uses user-agents, not the bots' real IP ranges: a CDN or WAF may treat real bots differently.
- The score is a checklist score, not a traffic measure.

## Use it under your own brand

Colours are CSS variables at the top of `build_report.py`, the logo is one SVG constant. Swap them and the `farogeo.it` strings and the report is yours. The code is MIT; the Faro name and lighthouse logo are not part of the licence — please replace them if you ship reports to your own clients.

## In italiano

Faro GEO Audit è la skill con cui [Faro](https://farogeo.it) fa le analisi SEO + GEO dei siti: controlla se le AI possono leggere il sito e se il resto del web dà loro un motivo per nominarlo. Report in italiano o inglese (`"lang": "it"`), HTML + PDF, problemi con soluzione e piano a 90 giorni. Installazione e uso come sopra; chiedi a Claude *"fai un'analisi SEO e GEO di esempio.it"*.

---

<div align="center">

Made in Italy by [Faro GEO](https://farogeo.it) · Marco Iacoboni & Filippo Bertocco · MIT

</div>
