#!/usr/bin/env python3
"""
Faro GEO Audit · data collection.

Collects the raw technical evidence for an SEO + GEO audit of one domain and
writes it to a single JSON file. No API keys, no paid tools: plain HTTP,
Google's public DNS-over-HTTPS resolver and BeautifulSoup.

    python collect.py example.com --out raw/example.com.json [--max-pages 60]

What it checks
  - redirects of http/https x www/non-www to one canonical URL
  - DNS records (A, AAAA, CNAME, NS, MX, TXT) via dns.google
  - security / cache headers
  - robots.txt, sitemap.xml (and sitemap indexes), llms.txt
  - every sitemap page: title, description, canonical, robots, OG, H1/H2,
    JSON-LD types, words visible without JavaScript, images without alt, lang,
    hreflang
  - client-side-only content hints in the home page scripts
  - common URLs (/contact, /blog, /faq, /en ...) and their status
  - home page weight split by asset type
  - how the site answers AI crawlers and search bots (by user-agent)

Requires: requests, beautifulsoup4
"""
import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
BOT_UAS = {
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; GPTBot/1.2; +https://openai.com/gptbot)",
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
    "ChatGPT-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot",
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
    "Google-Extended": "Mozilla/5.0 (compatible; Google-Extended)",
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
}
COMMON_PATHS = [
    "/contatti", "/contact", "/contacts", "/chi-siamo", "/about", "/blog",
    "/faq", "/en", "/it", "/privacy", "/prezzi", "/pricing", "/404-check-faro",
]
CLIENT_SIDE_HINTS = ["fetch(", "pushState", "location.search", "XMLHttpRequest",
                     "__NEXT_DATA__", "window.__NUXT__", "hydrate"]

S = requests.Session()
S.headers["User-Agent"] = BROWSER_UA
TIMEOUT = 20


def get(url, **kw):
    try:
        t = time.time()
        r = S.get(url, timeout=TIMEOUT, **kw)
        r.elapsed_ms = int((time.time() - t) * 1000)
        return r
    except requests.RequestException as e:
        return e


def redirect_chain(url):
    r = get(url, allow_redirects=True)
    if isinstance(r, Exception):
        return {"start": url, "error": type(r).__name__ + ": " + str(r)[:200]}
    hops = [{"url": h.url, "status": h.status_code} for h in r.history]
    return {"start": url, "hops": hops, "final": r.url, "final_status": r.status_code,
            "first_status": hops[0]["status"] if hops else r.status_code}


def dns(name):
    out = {}
    for t in ["A", "AAAA", "CNAME", "NS", "MX", "TXT"]:
        try:
            j = S.get("https://dns.google/resolve", params={"name": name, "type": t},
                      timeout=TIMEOUT).json()
            out[t] = [a.get("data") for a in j.get("Answer", [])]
        except Exception as e:  # noqa: BLE001
            out[t] = ["error: " + str(e)[:80]]
    return out


def sitemap_urls(url, seen=None, depth=0):
    seen = seen or set()
    if url in seen or depth > 2:
        return [], []
    seen.add(url)
    r = get(url)
    if isinstance(r, Exception) or r.status_code != 200:
        return [], [{"url": url, "status": getattr(r, "status_code", str(r))}]
    soup = BeautifulSoup(r.content, "xml")
    comments = re.findall(r"<!--(.*?)-->", r.text, re.S)
    urls, info = [], [{"url": url, "status": 200, "comments": [c.strip()[:300] for c in comments]}]
    for sm in soup.find_all("sitemap"):
        loc = sm.find("loc")
        if loc:
            u, i = sitemap_urls(loc.text.strip(), seen, depth + 1)
            urls += u
            info += i
    for u in soup.find_all("url"):
        loc = u.find("loc")
        if loc:
            urls.append(loc.text.strip())
    return urls, info


def page_facts(url):
    r = get(url)
    if isinstance(r, Exception):
        return {"url": url, "error": str(r)[:200]}
    f = {"url": url, "status": r.status_code, "final_url": r.url, "ms": r.elapsed_ms,
         "bytes": len(r.content)}
    if "html" not in r.headers.get("content-type", ""):
        return f
    soup = BeautifulSoup(r.text, "html.parser")

    def meta(attr, val):
        t = soup.find("meta", attrs={attr: val})
        return t.get("content", "").strip() if t else None

    title = soup.title.get_text(strip=True) if soup.title else None
    desc = meta("name", "description")
    canon = soup.find("link", rel="canonical")
    ld = []
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(s.string or "")
            items = data if isinstance(data, list) else data.get("@graph", [data])
            for it in items:
                if isinstance(it, dict):
                    ld.append(it)
        except Exception:  # noqa: BLE001
            ld.append({"_parse_error": (s.string or "")[:120]})
    imgs = soup.find_all("img")
    for tag in soup(["script", "style", "noscript", "template", "svg"]):
        tag.decompose()
    words = len(re.findall(r"\w+", soup.get_text(" ", strip=True)))
    f.update({
        "lang": soup.html.get("lang") if soup.html else None,
        "title": title, "title_len": len(title or ""),
        "description": desc, "description_len": len(desc or ""),
        "canonical": canon.get("href") if canon else None,
        "robots": meta("name", "robots"),
        "og_title": meta("property", "og:title"),
        "og_image": meta("property", "og:image"),
        "og_image_alt": meta("property", "og:image:alt"),
        "h1": [h.get_text(" ", strip=True) for h in soup.find_all("h1")],
        "h2": [h.get_text(" ", strip=True) for h in soup.find_all("h2")][:25],
        "jsonld_types": [str(x.get("@type")) for x in ld],
        "jsonld": ld,
        "hreflang": [(l.get("hreflang"), l.get("href")) for l in soup.find_all("link", hreflang=True)],
        "words_no_js": words,
        "img_total": len(imgs),
        "img_missing_alt": sum(1 for i in imgs if not i.has_attr("alt")),
    })
    return f


def home_weight(url):
    r = get(url)
    if isinstance(r, Exception):
        return {"error": str(r)[:200]}
    soup = BeautifulSoup(r.text, "html.parser")
    assets = {"css": set(), "js": set(), "img": set(), "font": set()}
    for l in soup.find_all("link", href=True):
        rel = " ".join(l.get("rel", []))
        href = urljoin(r.url, l["href"])
        if "stylesheet" in rel:
            assets["css"].add(href)
        elif "preload" in rel and l.get("as") == "font":
            assets["font"].add(href)
    for s in soup.find_all("script", src=True):
        assets["js"].add(urljoin(r.url, s["src"]))
    for i in soup.find_all("img", src=True):
        if not i["src"].startswith("data:"):
            assets["img"].add(urljoin(r.url, i["src"]))
    sizes = {"html_compressed_estimate": None, "html_raw": len(r.content)}
    hints = {h: (h in r.text) for h in CLIENT_SIDE_HINTS}
    js_text = ""
    for kind, urls in assets.items():
        total = 0
        for u in list(urls)[:40]:
            a = get(u)
            if not isinstance(a, Exception) and a.status_code == 200:
                total += len(a.content)
                if kind == "js" and len(js_text) < 3_000_000:
                    js_text += a.text
        sizes[kind] = {"count": len(urls), "bytes": total}
    for h in CLIENT_SIDE_HINTS:
        hints[h] = hints[h] or (h in js_text)
    json_refs = sorted(set(re.findall(r"[\"'](/[\w\-/\.]+\.json)[\"']", r.text + js_text)))[:20]
    enc = S.get(url, headers={"Accept-Encoding": "gzip, deflate"}, stream=True, timeout=TIMEOUT)
    sizes["html_compressed_estimate"] = len(enc.raw.read(decode_content=False))
    sizes["content_encoding"] = enc.headers.get("content-encoding")
    enc.close()
    return {"sizes": sizes, "client_side_hints": hints, "json_datasets": json_refs}


def bot_access(url):
    out = {}
    for name, ua in BOT_UAS.items():
        try:
            r = requests.get(url, headers={"User-Agent": ua}, timeout=TIMEOUT)
            out[name] = {"status": r.status_code, "bytes": len(r.content),
                         "challenge": bool(re.search(r"cf-chl|captcha|Just a moment", r.text[:5000], re.I))}
        except requests.RequestException as e:
            out[name] = {"error": str(e)[:120]}
    return out


def robots_rules(text):
    groups, cur = {}, []
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if not line or ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            cur = [v] if not cur or groups.get(cur[-1]) else cur + [v]
            for c in cur:
                groups.setdefault(c, [])
        elif k in ("allow", "disallow") and cur:
            for c in cur:
                groups[c].append(f"{k}: {v}")
    return groups


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("domain")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-pages", type=int, default=60)
    a = ap.parse_args()
    dom = re.sub(r"^https?://", "", a.domain).strip("/").split("/")[0]
    bare = dom[4:] if dom.startswith("www.") else dom
    print(f"[faro] auditing {bare}", file=sys.stderr)

    data = {"domain": bare, "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    variants = [f"{p}://{h}" for p in ("http", "https") for h in (bare, "www." + bare)]
    data["redirects"] = [redirect_chain(v) for v in variants]
    finals = [r.get("final") for r in data["redirects"] if r.get("final_status") == 200]
    canonical = max(set(finals), key=finals.count) if finals else f"https://{bare}/"
    data["canonical_home"] = canonical
    origin = f"{urlparse(canonical).scheme}://{urlparse(canonical).netloc}"

    data["dns"] = {bare: dns(bare), "www." + bare: dns("www." + bare)}
    h = get(canonical)
    keep = ["server", "strict-transport-security", "content-security-policy", "x-frame-options",
            "x-content-type-options", "referrer-policy", "cache-control", "age", "x-vercel-cache",
            "cf-cache-status", "x-powered-by", "content-encoding"]
    data["headers"] = {} if isinstance(h, Exception) else {k: v for k, v in h.headers.items() if k.lower() in keep}
    data["home_ms"] = None if isinstance(h, Exception) else h.elapsed_ms

    print("[faro] robots, sitemap, llms.txt", file=sys.stderr)
    rb = get(origin + "/robots.txt")
    rb_text = rb.text if not isinstance(rb, Exception) and rb.status_code == 200 else ""
    data["robots"] = {"status": getattr(rb, "status_code", None), "text": rb_text[:4000],
                      "groups": robots_rules(rb_text),
                      "sitemaps": re.findall(r"(?im)^sitemap:\s*(\S+)", rb_text)}
    for p in ("/llms.txt", "/llms-full.txt"):
        r = get(origin + p)
        ok = not isinstance(r, Exception) and r.status_code == 200 and "html" not in r.headers.get("content-type", "")
        data[p.strip("/")] = {"status": getattr(r, "status_code", None), "present": ok,
                              "head": r.text[:1500] if ok else None}
    sm_list = data["robots"]["sitemaps"] or [origin + "/sitemap.xml"]
    urls, sm_info = [], []
    for sm in sm_list:
        u, i = sitemap_urls(sm)
        urls += u
        sm_info += i
    urls = list(dict.fromkeys(urls))
    data["sitemap"] = {"files": sm_info, "url_count": len(urls), "urls": urls}

    crawl = urls[: a.max_pages] if urls else [canonical]
    if canonical not in crawl:
        crawl.insert(0, canonical)
    print(f"[faro] crawling {len(crawl)} pages", file=sys.stderr)
    data["pages"] = [page_facts(u) for u in crawl]

    data["common_paths"] = {}
    for p in COMMON_PATHS:
        r = get(origin + p, allow_redirects=False)
        data["common_paths"][p] = {"status": getattr(r, "status_code", str(r)[:80]),
                                   "location": getattr(r, "headers", {}).get("location") if not isinstance(r, Exception) else None}

    print("[faro] home weight + client-side hints", file=sys.stderr)
    data["home"] = home_weight(canonical)
    print("[faro] AI crawler access", file=sys.stderr)
    data["bots"] = bot_access(canonical)
    data["bots_note"] = ("User-agent test only: it does not reproduce the crawlers' real IP ranges, "
                         "so CDNs/WAFs (e.g. Cloudflare) may behave differently in production.")

    with open(a.out, "w") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print(f"[faro] saved {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
