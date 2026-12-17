#!/usr/bin/env python3
"""
Faro GEO Audit · report builder.

Turns a report.json (see references/report-schema.md) into one self-contained,
branded HTML page and, optionally, an A4 PDF.

    python build_report.py report.json --out out/faro-audit-example.com.html [--pdf] [--chrome /path/to/chrome]

Everything is inlined (font, logo, screenshot), so the HTML works offline and
can be published or emailed as a single file.
"""
import argparse
import base64
import html
import json
import os
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"

LOGO = ('<svg viewBox="0 0 22.5 32" fill="none" stroke="currentColor" stroke-width="1" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 0.6V2.4"/>'
        '<path d="M7.2 5.6 11 2.4l3.8 3.2"/><path d="M7.2 5.6h7.6"/><path d="M8.6 5.6v1.2M13.8 5.6v1.2"/>'
        '<path d="M7.4 6.8h7.2V10H7.4z"/><path d="M7.7 10 4.5 30.4M14.3 10l3.2 20.4"/>'
        '<path d="M6.55 17.3h8.9M5.36 24.9h11.28"/><path d="M0.6 30.4h20.8"/>'
        '<path stroke="#ffd9a0" d="M16.78 7.39 21.31 5.27M16.78 9.41 21.31 11.53"/></svg>')

L = {
    "it": {
        "eyebrow": "Analisi SEO + GEO", "line2": "vista dalle AI.", "pill": "Report completo",
        "summary": "In sintesi", "score_note": "Valutazione su checklist SEO e GEO, non una misura di traffico.",
        "pages": "Pagine analizzate", "critical": "Critici", "high": "Alti", "medium": "Medi",
        "shot": "La home il", "method": "Il metodo", "method_sub": "Cosa abbiamo controllato, e come.",
        "strengths": "Punti di forza", "strengths_sub": "Quello che il sito fa già bene.",
        "issues": "I problemi", "issues_sub": "In ordine di impatto.",
        "found": "Cosa abbiamo trovato", "why": "Perché conta", "fix": "Come si risolve",
        "evidence": "Prove", "plan": "Piano d'azione", "plan_sub": "90 giorni, legato ai problemi.",
        "w1": "Settimana 1", "d30": "Giorni 1-30", "d60": "Giorni 30-60", "d90": "Giorni 60-90",
        "notes": "Note dell'analista", "limits": "Limiti dell'analisi", "next": "Prossimi passi",
        "analysis_of": "Analisi di", "lvl": {"critical": "Critico", "high": "Alto", "medium": "Medio"},
        "score_label": "Punteggio Faro", "out_of": "su 100",
    },
    "en": {
        "eyebrow": "SEO + GEO audit", "line2": "as AI sees it.", "pill": "Full report",
        "summary": "Summary", "score_note": "Scored against an SEO and GEO checklist, not a traffic measure.",
        "pages": "Pages analysed", "critical": "Critical", "high": "High", "medium": "Medium",
        "shot": "Home page on", "method": "Method", "method_sub": "What we checked, and how.",
        "strengths": "What works", "strengths_sub": "What the site already does well.",
        "issues": "Issues", "issues_sub": "Ordered by impact.",
        "found": "What we found", "why": "Why it matters", "fix": "How to fix it",
        "evidence": "Evidence", "plan": "Action plan", "plan_sub": "90 days, tied to the issues.",
        "w1": "Week 1", "d30": "Days 1-30", "d60": "Days 30-60", "d90": "Days 60-90",
        "notes": "Analyst notes", "limits": "Limits of this audit", "next": "Next steps",
        "analysis_of": "Audit of", "lvl": {"critical": "Critical", "high": "High", "medium": "Medium"},
        "score_label": "Faro score", "out_of": "out of 100",
    },
}

DEFAULT_METHOD = {
    "it": [
        ("Pagine", "Tutte le pagine in sitemap: title, description, canonical, titoli, testo leggibile senza JavaScript."),
        ("Dominio", "Redirect di http, https, www e dominio nudo; DNS; header di sicurezza e cache."),
        ("Crawler AI", "robots.txt, llms.txt e risposta del sito a GPTBot, ClaudeBot, PerplexityBot, Googlebot e altri."),
        ("Dati strutturati", "JSON-LD di ogni pagina: tipi, coerenza col posizionamento, collegamenti tra entità."),
        ("Contenuti", "Pagine che rispondono alle domande dei clienti: FAQ, guide, prezzi, chi siamo, contatti."),
        ("Presenza esterna", "Ricerche sul brand e domande di settore: chi compare al posto del sito."),
    ],
    "en": [
        ("Pages", "Every sitemap URL: title, description, canonical, headings, text readable without JavaScript."),
        ("Domain", "Redirects for http, https, www and bare domain; DNS; security and cache headers."),
        ("AI crawlers", "robots.txt, llms.txt and how the site answers GPTBot, ClaudeBot, PerplexityBot, Googlebot and others."),
        ("Structured data", "JSON-LD on every page: types, consistency with positioning, entity links."),
        ("Content", "Pages that answer buyers' questions: FAQ, guides, pricing, about, contact."),
        ("Off-site presence", "Brand searches and category questions: who shows up instead of the site."),
    ],
}

CSS = r"""
@font-face{font-family:Manrope;font-weight:200 800;font-display:swap;src:url(data:font/woff2;base64,__FONT__) format('woff2')}
:root{--wine:#3a1620;--bordeaux:#4a1c28;--bmid:#7c2a3a;--cream:#faf8f5;--ink:#1a1613;--muted:#6b5f57;--line:#e6ddd2;
--champ:#ffd9a0;--glow:#ffb37a;--fix:#fbf6ef;--ok:#2f7a4f;
--crit:#b3261e;--critbg:#fbe5e2;--high:#8a5f17;--highbg:#f7ecd8;--med:#56708f;--medbg:#e3e9f0}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--cream);color:var(--ink);font:15px/1.6 Manrope,system-ui,sans-serif;font-feature-settings:"ss01"}
.wrap{max-width:1040px;margin:0 auto;padding:0 32px}
h1,h2,h3{letter-spacing:-.03em;line-height:1.1;margin:0}
section{padding:72px 0;border-top:1px solid var(--line)}
.kicker{font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--bmid)}
.sec-h{display:flex;align-items:baseline;justify-content:space-between;gap:24px;margin-bottom:28px}
.sec-h h2{font-size:38px;font-weight:700}.sec-h p{margin:0;color:var(--muted)}
.logo{display:inline-flex;align-items:center;gap:10px;font-weight:800;letter-spacing:-.045em;font-size:22px}
.logo svg{width:16px;height:23px}
/* cover */
.cover{color:#fff;background:radial-gradient(60% 70% at 100% 100%,rgba(255,140,80,.55),transparent),linear-gradient(160deg,#3d1820,#2c1117);min-height:620px;display:flex;flex-direction:column}
.cover .wrap{width:100%;flex:1;display:flex;flex-direction:column;padding-top:36px;padding-bottom:40px}
.cover-top{display:flex;justify-content:space-between;align-items:center}
.pill{font-size:12px;font-weight:700;padding:7px 14px;border-radius:99px;background:var(--champ);color:var(--wine)}
.cover-main{margin-top:auto}
.cover .eyebrow{color:var(--champ);font-size:13px;letter-spacing:.16em;text-transform:uppercase;font-weight:700}
.cover h1{font-size:76px;font-weight:800;margin:16px 0 0;letter-spacing:-.05em;word-break:break-word}
.cover h1 span{display:block;color:var(--champ)}
.cover .sub{max-width:620px;font-size:18px;color:rgba(255,255,255,.82);margin:22px 0 0}
.cover .meta{margin-top:40px;padding-top:18px;border-top:1px solid rgba(255,255,255,.18);display:flex;gap:28px;flex-wrap:wrap;font-size:13px;color:rgba(255,255,255,.7)}
.cover .meta b{color:#fff;font-weight:600}
/* summary */
.verdict{font-size:34px;font-weight:700;max-width:820px}
.lead{font-size:17px;max-width:760px;color:#3b332d;margin:18px 0 0}
.scorebox{display:grid;grid-template-columns:200px 1fr;gap:40px;align-items:center;margin-top:40px;padding:32px;background:#fff;border:1px solid var(--line);border-radius:20px}
.ring{position:relative;width:180px;height:180px}.ring svg{width:100%;height:100%;transform:rotate(-90deg)}
.ring .n{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center}
.ring .n b{font-size:52px;font-weight:800;letter-spacing:-.05em;line-height:1}.ring .n small{color:var(--muted);font-size:12px}
.bars{display:grid;gap:14px}.bar{display:grid;grid-template-columns:170px 1fr 36px;gap:14px;align-items:center;font-size:14px}
.bar .t{height:8px;background:#f0e9e0;border-radius:9px;overflow:hidden}.bar .t i{display:block;height:100%;background:linear-gradient(90deg,var(--bmid),var(--glow));border-radius:9px}
.bar b{text-align:right}
.note{font-size:12px;color:var(--muted);margin-top:10px}
.counters{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:18px}
.counter{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px 20px}
.counter b{display:block;font-size:34px;font-weight:800;letter-spacing:-.04em}.counter span{font-size:13px;color:var(--muted)}
.counter.c b{color:var(--crit)}.counter.h b{color:var(--high)}.counter.m b{color:var(--med)}
figure{margin:28px 0 0}figure img{width:100%;border-radius:16px;border:1px solid var(--line);display:block}
figcaption{font-size:12px;color:var(--muted);margin-top:8px}
/* cards */
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.grid.two{grid-template-columns:1fr 1fr}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px 22px}
.card h3{font-size:17px;font-weight:700;margin-bottom:6px}.card p{margin:0;font-size:14px;color:#4a413a}
.card .ix{font-size:12px;font-weight:700;color:var(--bmid);margin-bottom:10px}
.str{display:flex;gap:14px}.str .ck{flex:none;width:26px;height:26px;border-radius:50%;background:#e3f1e8;color:var(--ok);display:flex;align-items:center;justify-content:center;font-weight:800;font-size:14px}
/* issues */
.issue{background:#fff;border:1px solid var(--line);border-radius:20px;padding:28px;margin-bottom:18px}
.ihead{display:flex;gap:18px;align-items:flex-start}
.num{flex:none;width:44px;height:44px;border-radius:12px;background:var(--wine);color:var(--champ);display:flex;align-items:center;justify-content:center;font-weight:800;font-size:18px}
.tags{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px}
.tag{font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;padding:4px 10px;border-radius:99px;background:#f2ece4;color:#5a4f47}
.tag.critical{background:var(--critbg);color:var(--crit)}.tag.high{background:var(--highbg);color:var(--high)}.tag.medium{background:var(--medbg);color:var(--med)}
.issue h3{font-size:22px;font-weight:700}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:20px}
.cols h4,.fixbox h4{margin:0 0 6px;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--bmid)}
.cols p{margin:0;font-size:14.5px}
.fixbox{margin-top:20px;background:var(--fix);border-radius:14px;padding:18px 22px}
.fixbox ol{margin:0;padding-left:20px}.fixbox li{margin:4px 0;font-size:14.5px}
pre{margin:18px 0 0;background:#221519;color:#f3e6da;border-radius:12px;padding:16px 18px;font:12px/1.55 ui-monospace,SFMono-Regular,Menlo,monospace;white-space:pre-wrap;word-break:break-word}
table{width:100%;border-collapse:collapse;margin-top:18px;font-size:13.5px}
th{text-align:left;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);border-bottom:1px solid var(--line);padding:8px 10px}
td{padding:9px 10px;border-bottom:1px solid #f0e9e0;vertical-align:top}
code{font:12.5px ui-monospace,Menlo,monospace;background:#f3ede6;padding:1px 5px;border-radius:5px}
/* plan */
.plan{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.col{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px}
.col h3{font-size:15px;font-weight:800;margin-bottom:12px;color:var(--wine)}
.col ul{list-style:none;margin:0;padding:0}.col li{font-size:13.5px;padding:8px 0;border-top:1px solid #f2ece4;display:flex;gap:10px}
.col li:first-child{border-top:0}
.col li b{flex:none;font-size:11px;background:var(--wine);color:var(--champ);border-radius:6px;padding:2px 6px;height:fit-content}
/* notes */
.dark{background:radial-gradient(50% 60% at 100% 0%,rgba(255,140,80,.25),transparent),var(--wine);color:#fff;border:0}
.dark .kicker{color:var(--champ)}.dark .sec-h p{color:rgba(255,255,255,.7)}
.dark .grid.two .card{background:rgba(255,255,255,.06);border-color:rgba(255,255,255,.12)}
.dark .card h3{color:var(--champ)}.dark li{color:rgba(255,255,255,.86);font-size:14.5px;margin:6px 0}
.dark ul{margin:0;padding-left:18px}
footer{padding:28px 0 40px;color:var(--muted);font-size:13px}
footer .wrap{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
footer .logo{color:var(--wine);font-size:18px}
@media screen and (max-width:820px){.cover h1{font-size:46px}.grid,.grid.two,.cols,.plan,.counters{grid-template-columns:1fr 1fr}.scorebox{grid-template-columns:1fr}.sec-h{display:block}.sec-h h2{font-size:30px}.bar{grid-template-columns:120px 1fr 30px}}
@media screen and (max-width:560px){.grid,.grid.two,.cols,.plan,.counters{grid-template-columns:1fr}.wrap{padding:0 20px}}
/* print */
@page{size:A4;margin:0}
@media print{
 *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
 body{font-size:12.5px}.wrap{max-width:none;padding:0 14mm}
 section{padding:10mm 0 6mm}.sec-h{margin-bottom:16px}.sec-h h2{font-size:28px}.verdict{font-size:28px}.lead{font-size:14px}
 .card{padding:14px 16px}.card p{font-size:12.5px}.grid{gap:10px}
 .plan{grid-template-columns:1fr 1fr}.counters{margin-top:12px}.scorebox{margin-top:22px}
 footer{display:none}.cover{min-height:297mm;break-after:page}
 .card,.issue,.col,.scorebox,.counter,figure,tr,pre{break-inside:avoid}
 .brk{break-before:page;border-top:0}
 figure img{width:64%;margin:0 auto}figure{margin-top:18px}figcaption{text-align:center}
 h2,h3,h4{break-after:avoid}
 .dark{break-inside:avoid}
 .scorebox{grid-template-columns:170px 1fr;padding:24px}.ring{width:150px;height:150px}
 .bar{grid-template-columns:140px 1fr 30px}
 .issue{padding:20px}.cover h1{font-size:64px}
}
"""


def esc(s):
    return html.escape(str(s or ""), quote=True)


def rich(s):
    """Escape, then allow `code` spans and **bold**."""
    import re
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    return s


def b64(path):
    return base64.b64encode(pathlib.Path(path).read_bytes()).decode()


def ring(score):
    c = 2 * 3.14159 * 70
    off = c * (1 - max(0, min(100, score)) / 100)
    return (f'<svg viewBox="0 0 160 160"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="#7c2a3a"/><stop offset="1" stop-color="#ffb37a"/></linearGradient></defs>'
            f'<circle cx="80" cy="80" r="70" fill="none" stroke="#f0e9e0" stroke-width="12"/>'
            f'<circle cx="80" cy="80" r="70" fill="none" stroke="url(#g)" stroke-width="12" stroke-linecap="round" '
            f'stroke-dasharray="{c:.1f}" stroke-dashoffset="{off:.1f}"/></svg>')


def build(d, base_dir):
    lang = d.get("lang", "it")
    t = L[lang]
    issues = d["issues"]
    cnt = {k: sum(1 for i in issues if i["level"] == k) for k in ("critical", "high", "medium")}
    font = ASSETS / "Manrope-latin.woff2"
    css = CSS.replace("__FONT__", b64(font) if font.exists() else "")
    out = []
    w = out.append
    w(f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
      f'<meta name="viewport" content="width=device-width,initial-scale=1">'
      f'<meta name="robots" content="noindex,nofollow">'
      f'<title>{esc(t["eyebrow"])} · {esc(d["domain"])} · Faro</title><style>{css}</style></head><body>')

    # cover
    w(f'<header class="cover"><div class="wrap"><div class="cover-top"><span class="logo">{LOGO}Faro</span>'
      f'<span class="pill">{esc(d.get("pill", t["pill"]))}</span></div><div class="cover-main">'
      f'<div class="eyebrow">{esc(t["eyebrow"])}</div><h1>{esc(d["domain"])}<span>{esc(t["line2"])}</span></h1>'
      f'<p class="sub">{rich(d.get("subtitle", ""))}</p>'
      f'<div class="meta"><span><b>{esc(d.get("client", d["domain"]))}</b></span><span>{esc(d["date"])}</span>'
      f'<span>Faro · farogeo.it</span></div></div></div></header>')

    # summary
    w('<section><div class="wrap">')
    w(f'<div class="kicker">{esc(t["summary"])}</div><h2 class="verdict" style="margin-top:12px">{rich(d["verdict"])}</h2>')
    w(f'<p class="lead">{rich(d["summary"])}</p>')
    w(f'<div class="scorebox"><div class="ring">{ring(d["score"])}<div class="n"><b>{d["score"]}</b>'
      f'<small>{esc(t["out_of"])}</small></div></div><div><div class="bars">')
    for k, v in d["subscores"].items():
        w(f'<div class="bar"><span>{esc(k)}</span><span class="t"><i style="width:{v}%"></i></span><b>{v}</b></div>')
    w(f'</div><div class="note">{esc(t["score_note"])}</div></div></div>')
    w(f'<div class="counters"><div class="counter"><b>{d.get("pages_analysed", "–")}</b><span>{t["pages"]}</span></div>'
      f'<div class="counter c"><b>{cnt["critical"]}</b><span>{t["critical"]}</span></div>'
      f'<div class="counter h"><b>{cnt["high"]}</b><span>{t["high"]}</span></div>'
      f'<div class="counter m"><b>{cnt["medium"]}</b><span>{t["medium"]}</span></div></div>')
    if d.get("screenshot"):
        p = pathlib.Path(d["screenshot"])
        p = p if p.is_absolute() else base_dir / p
        w(f'<figure><img alt="{esc(t["shot"])} {esc(d["date"])}" src="data:image/jpeg;base64,{b64(p)}">'
          f'<figcaption>{esc(t["shot"])} {esc(d["date"])} · desktop 1440×900</figcaption></figure>')
    w('</div></section>')

    # method
    method = d.get("method") or [{"title": a, "text": b} for a, b in DEFAULT_METHOD[lang]]
    w(f'<section class="brk"><div class="wrap"><div class="sec-h"><div><div class="kicker">01</div>'
      f'<h2>{t["method"]}</h2></div><p>{t["method_sub"]}</p></div><div class="grid">')
    for i, m in enumerate(method, 1):
        w(f'<div class="card"><div class="ix">0{i}</div><h3>{esc(m["title"])}</h3><p>{rich(m["text"])}</p></div>')
    w('</div></div></section>')

    # strengths
    w(f'<section><div class="wrap"><div class="sec-h"><div><div class="kicker">02</div><h2>{t["strengths"]}</h2></div>'
      f'<p>{t["strengths_sub"]}</p></div><div class="grid two">')
    for s in d["strengths"]:
        w(f'<div class="card str"><span class="ck">✓</span><div><h3>{esc(s["title"])}</h3><p>{rich(s["text"])}</p></div></div>')
    w('</div></div></section>')

    # issues
    w(f'<section class="brk"><div class="wrap"><div class="sec-h"><div><div class="kicker">03</div><h2>{t["issues"]}</h2></div>'
      f'<p>{t["issues_sub"]}</p></div>')
    for i in issues:
        w(f'<article class="issue" id="p{i["n"]}"><div class="ihead"><div class="num">{i["n"]}</div><div>'
          f'<div class="tags"><span class="tag {i["level"]}">{t["lvl"][i["level"]]}</span><span class="tag">{esc(i["area"])}</span></div>'
          f'<h3>{rich(i["title"])}</h3></div></div>'
          f'<div class="cols"><div><h4>{t["found"]}</h4><p>{rich(i["found"])}</p></div>'
          f'<div><h4>{t["why"]}</h4><p>{rich(i["why"])}</p></div></div>'
          f'<div class="fixbox"><h4>{t["fix"]}</h4><ol>' + "".join(f"<li>{rich(x)}</li>" for x in i["fix"]) + '</ol></div>')
        if i.get("table"):
            tb = i["table"]
            w('<table><thead><tr>' + "".join(f"<th>{esc(h)}</th>" for h in tb["head"]) + '</tr></thead><tbody>'
              + "".join("<tr>" + "".join(f"<td>{rich(c)}</td>" for c in r) + "</tr>" for r in tb["rows"]) + '</tbody></table>')
        if i.get("evidence"):
            w(f'<pre>{esc(i["evidence"])}</pre>')
        w('</article>')
    w('</div></section>')

    # plan
    w(f'<section class="brk"><div class="wrap"><div class="sec-h"><div><div class="kicker">04</div><h2>{t["plan"]}</h2></div>'
      f'<p>{t["plan_sub"]}</p></div><div class="plan">')
    for key in ("w1", "d30", "d60", "d90"):
        w(f'<div class="col"><h3>{t[key]}</h3><ul>')
        for it in d["plan"].get(key, []):
            w(f'<li><b>#{it["n"]}</b><span>{rich(it["text"])}</span></li>')
        w('</ul></div>')
    w('</div></div></section>')

    # analyst notes
    if d.get("limits") or d.get("next_steps"):
        w(f'<section class="dark"><div class="wrap"><div class="sec-h"><div><div class="kicker">05</div>'
          f'<h2>{t["notes"]}</h2></div></div><div class="grid two">')
        for key, lab in (("limits", t["limits"]), ("next_steps", t["next"])):
            if d.get(key):
                w(f'<div class="card"><h3>{lab}</h3><ul>' + "".join(f"<li>{rich(x)}</li>" for x in d[key]) + '</ul></div>')
        w('</div></div></section>')

    w(f'<footer><div class="wrap"><span class="logo">{LOGO}Faro</span>'
      f'<span>{t["analysis_of"]} {esc(d["domain"])} · {esc(d["date"])} · farogeo.it</span></div></footer>')
    w('</body></html>')
    return "".join(out)


def to_pdf(html_path, pdf_path, chrome=None):
    from playwright.sync_api import sync_playwright
    launch = {"headless": True}
    if chrome:
        launch["executable_path"] = chrome
    with sync_playwright() as p:
        b = p.chromium.launch(**launch)
        pg = b.new_page()
        pg.goto(pathlib.Path(html_path).resolve().as_uri(), wait_until="load")
        pg.emulate_media(media="print")
        pg.pdf(path=pdf_path, format="A4", print_background=True,
               margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--out", required=True)
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--chrome", default=None)
    a = ap.parse_args()
    rp = pathlib.Path(a.report)
    d = json.loads(rp.read_text())
    os.makedirs(pathlib.Path(a.out).parent, exist_ok=True)
    pathlib.Path(a.out).write_text(build(d, rp.parent))
    print(f"[faro] wrote {a.out}")
    if a.pdf:
        pdf = str(pathlib.Path(a.out).with_suffix(".pdf"))
        to_pdf(a.out, pdf, a.chrome)
        print(f"[faro] wrote {pdf}")


if __name__ == "__main__":
    main()
