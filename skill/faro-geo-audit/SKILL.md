---
name: faro-geo-audit
description: Full SEO + GEO audit of a website, the way Faro (farogeo.it) does it - technical crawl, AI-crawler access, structured data, off-site visibility - delivered as a branded HTML + PDF report with issues, fixes and a 90-day plan.
---

# Faro GEO Audit

Use this when someone asks for an SEO/GEO audit of a site: "audit example.com", "is my site ready for ChatGPT?", "why don't AI assistants mention us?", "analisi SEO e GEO di …".

**GEO** (Generative Engine Optimization) = getting a business named and cited in the answers of ChatGPT, Gemini, Claude, Perplexity and Google AI Mode. This audit checks both halves: can AI read the site, and does the rest of the web give AI a reason to name it.

Output: one self-contained HTML report + A4 PDF, with every issue in full.

Report language: the user's language. Built-in labels exist for `it` and `en` (`"lang"` in report.json).

Tone: direct, concrete, short sentences. No filler, no hedging. For every issue keep four things apart: **what we found** (facts, numbers, URLs), **why it matters** (for customers, Google and AI), **how to fix it** (3-5 concrete steps), **evidence** (raw DNS / HTML / JSON-LD when useful).

---

## 1. Collect the data

Work in a scratch folder, e.g. `raw/`.

```bash
pip install -r scripts/requirements.txt
python scripts/collect.py example.com --out raw/example.com.json --max-pages 60
python scripts/screenshot.py https://example.com --out raw/home.jpg   # add --chrome /path/to/chrome if Playwright's Chromium isn't installed
```

`collect.py` gathers, with no API keys:
- redirects of http/https × www/bare → must all end, with one 301/308, on the canonical URL
- DNS (A, AAAA, CNAME, NS, MX, TXT) via dns.google — look for a bare domain parked at the registrar, missing records
- security and cache headers (HSTS, CSP, X-Frame-Options, server, cache)
- robots.txt (grouped by user-agent), sitemap.xml (and indexes, and comments inside), llms.txt / llms-full.txt
- every sitemap page: title + length, description + length, canonical, meta robots, og:image and og:image:alt, H1, H2 (spot empty or placeholder H2s like "Loading…"), JSON-LD types and content, words visible without JavaScript, img without `alt`, lang, hreflang
- client-side-only hints in home scripts (`fetch`, `pushState`, `location.search`, JSON datasets). If content lives only in a JSON dataset, count entries: that is the "X potential pages" number
- common URLs (`/contact`, `/about`, `/faq`, `/pricing`, `/blog`, `/en` and Italian equivalents): status and redirects; mismatches between sitemap and real redirects
- home weight by asset type and response time
- the same page requested as GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, PerplexityBot, Google-Extended, Googlebot, bingbot

Read the raw JSON yourself and dig further with `curl` or a short script where something looks off. Read home, about and legal pages to understand: who they are, sector, B2B/B2C, size, founders, location, stage.

If you're behind a TLS-intercepting proxy, point Python and Chrome at its CA bundle; never disable certificate checks.

### Off-site visibility (GEO)

With web search:
- search the brand name, the domain, and the founder's name
- 5-8 questions a real customer of that sector would ask ("best X for Y", "X near Z", "how to choose X"), one per product or segment
- for each search, note who appears instead of the site → table **"Who shows up instead"**
- flag name collisions (places, other brands, common words)

Do **not** invent citation percentages. Web search shows where AI starts looking, not how often it names the brand. Say so in the limits, and suggest measuring a fixed set of 10 questions across the AI engines over time.

---

## 2. Issues

Find 8-12 issues, ordered by impact. Levels: `critical`, `high`, `medium`. Areas: Technical, Domain, GEO · Visibility, Content, Structured data, Authority, On-page, Positioning, Languages.

Checklist (a starting point, not a fixed list):
- bare domain, http or certificate broken
- brand missing from external sources and from category answers; confusable name
- content loaded only with JavaScript (AI crawlers don't run JS); datasets with no indexable pages
- no page answering the questions buyers actually ask; missing FAQ; no guides or resources
- schema.org incomplete or inconsistent with positioning (Organization description, Service / Product / SoftwareApplication / LocalBusiness, FAQPage, `sameAs` with one link only, og:image off-brand)
- trust signals: customers, case studies, measured results, named people, phone, contact page, company details
- titles over 60 chars, descriptions over 160, brand repeated. Propose rewritten titles with their character count
- two audiences on one site without clear positioning
- one language when the market uses others (hreflang)
- technical inconsistencies: 404s vs sitemap, no llms.txt, missing redirects, identical `dateModified` everywhere

Every issue has: `n`, `level`, `area`, `title` (a sentence that stands on its own), `found`, `why`, `fix` (3-5 steps, with time estimates if short), optional `evidence` (raw block) and optional `table`.

Strengths: 5-6 true cards (speed, security, AI crawlers allowed, SEO basics, copy, existing schema…). Real ones only.

Score out of 100 + sub-scores (Technical, Content, Structured data, Authority, Visibility in AI). Always state: scored against an SEO + GEO checklist, not a traffic measure.

90-day plan in 4 columns: Week 1 · Days 1-30 · Days 30-60 · Days 60-90. Every item points to an issue number.

Analyst notes: limits of the audit and 2-3 next steps.

---

## 3. Build the report

Write `report.json` following `references/report-schema.md` (example: `examples/farogeo.it/report.json` in the repo), then:

```bash
python scripts/build_report.py report.json --out out/faro-audit-example.com.html --pdf
```

The builder inlines font, logo and screenshot, sets `noindex`, and prints an A4 PDF with Playwright. Structure:

1. Cover: domain + "as AI sees it.", subtitle, client · date · farogeo.it
2. Summary: one-line verdict, paragraph, score ring + sub-score bars, 4 counters (pages, critical, high, medium), home screenshot with date
3. Method: 6 cards
4. Strengths
5. Issues in order of impact (found / why side by side, fix box, evidence, competitor table)
6. 90-day plan
7. Analyst notes (limits, next steps)

Check the PDF before delivering: render pages small (`pdftoppm -r 30 -png`) into a contact sheet and look for orphan headings at the bottom of a page or pages holding only a footer. `inline` markdown in report.json: `` `code` `` and `**bold**`.

File names: `faro-audit-<domain>.html` / `.pdf`.

---

## 4. Brand

Default theme is Faro's (Manrope, wine/bordeaux/champagne, lighthouse logo). Colours are CSS variables at the top of `CSS` in `build_report.py`; the logo is the `LOGO` SVG. To use the skill under your own brand, change those two and the `farogeo.it` strings.

- Colours: wine #3a1620, bordeaux #4a1c28, mid bordeaux #7c2a3a, cream #faf8f5, ink #1a1613, line #e6ddd2, champagne #ffd9a0, orange glow #ffb37a. Levels: Critical #b3261e on #fbe5e2, High #8a5f17 on #f7ecd8, Medium #56708f on #e3e9f0.
- Font: Manrope (SIL OFL), latin subset in `assets/`.

---

## 5. Final answer to the user

Score, the 3 main issues in one line each, the limits of the audit, and the files (HTML + PDF).
