# report.json

Input for `scripts/build_report.py`. Full working example: `examples/farogeo.it/report.json`.

Inline formatting allowed in every text field: `` `code` `` and `**bold**`. Everything else is escaped.

```jsonc
{
  "lang": "en",                       // "en" or "it": built-in labels
  "domain": "example.com",
  "client": "Example Ltd",            // shown on the cover; defaults to domain
  "date": "17 December 2026",
  "subtitle": "One line under the title on the cover.",
  "pill": "Full report",              // optional, top-right of the cover
  "pages_analysed": 52,
  "screenshot": "home.jpg",           // path relative to report.json (or absolute)

  "verdict": "One sentence that sums up the audit.",
  "summary": "A short paragraph. Don't spoil details, point at the big picture.",
  "score": 74,
  "subscores": { "Technical": 92, "Content": 86, "Structured data": 80, "Authority": 48, "Visibility in AI": 42 },

  "method": [ { "title": "Pages", "text": "…" } ],   // optional: 6 default cards per language

  "strengths": [ { "title": "…", "text": "…" } ],    // 5-6 items

  "issues": [
    {
      "n": 1,
      "level": "critical",            // critical | high | medium
      "area": "GEO · Visibility",
      "title": "A sentence that makes sense on its own",
      "found": "Facts, numbers, URLs.",
      "why": "Impact on customers, Google and AI.",
      "fix": ["Step 1", "Step 2", "Step 3"],
      "evidence": "optional raw block (DNS, HTML, JSON-LD)",
      "table": { "head": ["Search", "Who shows up instead"], "rows": [["…", "…"]] }   // optional
    }
  ],

  "plan": {                           // every item points to an issue number
    "w1":  [ { "n": 4, "text": "…" } ],
    "d30": [ { "n": 1, "text": "…" } ],
    "d60": [],
    "d90": []
  },

  "limits": ["…"],                    // optional, analyst notes
  "next_steps": ["…"]                 // optional, analyst notes
}
```
