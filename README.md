# op-online-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/op-online-mcp

Unofficial **read-only** MCP server for **[op-online.de](https://www.op-online.de)** (Offenbach-Post) — the Offenbach regional daily (Ippen group), the news portal for Offenbach and the Rhine-Main region — via its official RSS feeds (no key, no login) and article pages, whose full text comes from the server-rendered `<article>` paragraphs. Latest news, news by section, keyword search, news by author, the sections directory, and full article text. No key, no login.

> Built by Mohammad Abbasi as part of the "Germany MCP factory". Not affiliated with op-online.de.

## For AI agents

Add to your MCP client config (stdio):

```json
{
  "mcpServers": {
    "op-online": {
      "command": "uvx",
      "args": ["op-online-mcp==0.1.0"]
    }
  }
}
```

Or run locally: `python -m op_online_mcp.server` (needs `mcp<2`, `httpx`).

## Tools

| Tool | Description |
|------|-------------|
| `op_online_latest` | Latest op-online.de news (the official main RSS feed, 40 items), newest first — `limit` 1..40. Every item carries a title, a per-article link, a teaser, the section (from the link path), the author (dc:creator — empty on about half of the items), an image URL (media:thumbnail, 1200x675) and publish time |
| `op_online_by_section` | Latest op-online.de news from one section (the official section RSS feed, 40 items) — `section`: `politik`, `sport`, `wirtschaft`, `verbraucher`, `hessen` or `offenbach`; `limit` 1..40. lokales, kultur, wissen and meinung are NOT sections (their feeds return HTTP 200 but carry the main feed verbatim) |
| `op_online_search_news` | Search op-online.de news by keyword (title + teaser + section + author) across the official main RSS feed and the six section feeds — `query` (e.g. "Offenbach" or "Eintracht"), `limit` 1..40. Newest first, de-duplicated by link |
| `op_online_by_author` | Latest op-online.de news by one author (the feeds' dc:creator field) across the main + section feeds — `author` (e.g. "Jörn Polzin", substring match, case-insensitive), `limit` 1..40. About half of the feed items carry no author, so those never match |
| `op_online_sections` | The op-online.de sections with their official RSS feed URLs — politik, sport, wirtschaft, verbraucher, hessen, offenbach |
| `op_online_get_article` | Full text of one op-online.de article page (the server-rendered `<article>` paragraphs) — `url`: an op-online.de article URL (/wirtschaft/<slug>-zr-<id>.html). Returns title, publish time, author ("" on agency pieces without a byline), section, body text and word count. A paywalled page, if one appears, returns `paywalled: true` with the teaser only (or the free sample, when the page carries one). Feed URLs, the home page and off-site links are refused |
| `op_online_health` | Reachability probe (ok / blocked / error) — one polite request |

Example output (`op_online_latest`, `limit` 1):

```json
{"feed_title": "op-online.de - Startseite", "total_results": 40, "count": 1,
 "items": [
  {"title": "Royal-Experten schlagen Alarm – Kate könnte die Monarchie ins Chaos stürzen",
   "link": "https://www.op-online.de/unterhaltung/royal-experten-schlagen-alarm-kate-koennte-die-monarchie-ins-chaos-stuerzen-zr-94628464.html",
   "description": "Kate gilt als Hoffnungsträgerin der Windsors und ist aus dem britischen Königshaus kaum noch wegzudenken. Doch genau das könnte zur Gefahr werden.",
   "published": "2026-12-08T10:38:14+00:00",
   "section": "unterhaltung", "author": "",
   "image_url": "https://www.op-online.de/assets/images/44/999/44999086-unliebsame-ueberraschung-fuer-prinzessin-kate-und-prinz-william-auf-dem-landsitz-des-paares-in-norfolk-haben-sich-unbefugte-personen-zutritt-42ef.jpg"},
  ...]}
```

Notes:
- The server reads the official **RSS feeds** — main feed `https://www.op-online.de/rssfeed.rdf` (40 items, channel title "op-online.de - Startseite", verified live 2026-12-08) and the six section feeds `https://www.op-online.de/<section>/rssfeed.rdf` (40 items each: politik, sport, wirtschaft, verbraucher, hessen, offenbach — all verified live 2026-12-08; section feeds carry distinct items, the main feed overlaps politik by only 13 of 40 items, sport by 0, wirtschaft by 7, verbraucher by 3, hessen by 1, offenbach by 0).
- **Four feeds are the main feed verbatim and are NOT sections:** /lokales/rssfeed.rdf, /kultur/rssfeed.rdf, /wissen/rssfeed.rdf and /meinung/rssfeed.rdf each overlap the main feed 40/40 (their channel title is even "op-online.de - Startseite"). They are rejected by `op_online_by_section`, like tz.de's empty wetter feed.
- **Feed items carry an author and an image, but no category** — the section is derived from the link path (/politik/, /sport/, …). 16 of 40 main-feed items carry a `dc:creator` author; all 40 carry a `media:thumbnail` image (1200x675). All 40 sampled feed links are on op-online.de — no off-site links were seen, but the guard stays. The main feed's link-path sections also include `unterhaltung`, `deutschland`, `welt`, `region` and `leben`, which have no section feed of their own.
- **Article text, honestly:** op-online.de pages carry **one JSON-LD block — either a top-level NewsArticle or a WebPage whose mainEntity is a NewsArticle** (headline, description, datePublished, author — NO articleBody, NO isAccessibleForFree key) — the body is read from the `<article>` paragraphs. The script tag uses an **unquoted** type attribute (`<script type=application/ld+json>`), so the JSON-LD regex tolerates unquoted values. The chrome paragraphs are filtered out: the "Stand: …" date line (parsed as the date), the "Von: …" byline (kept as the author — "Von: Jörn Polzin" on the Sport sample), the "KommentareDruckenTeilen…" share-widget blob, the standalone teaser paragraph (identical to the JSON-LD description — dropped so the body does not repeat the teaser) and promo paragraphs ("Ihr Qualitäts-Ticket der …", "Unser Newsletter versorgt Sie jeden Abend …"). The teaser comes from the JSON-LD description. The cooperation credit ("Dieser Artikel entstand in einer Content-Partnerschaft mit …") is real article text and is kept. Sampled: a Wirtschaft article 6 paragraphs / 289 words, a Sport article 12 paragraphs / 561 words. The JSON-LD author is a Person on bylined pieces but the Organization "op-online.de" on agency pieces — the Organization name is ignored, so agency pieces report author "".
- **The date comes from the JSON-LD datePublished** ("2026-12-08T11:13:36+0100"), falling back to the Stand line and the `<time datetime="…">` tag.
- **Paywall (defensive, unverified):** the pages carry a dataLayer `isPaywallContent` flag (false on both sampled articles) and NO isAccessibleForFree key in the JSON-LD — no paywalled article could be sampled. The paywall branch (`isPaywallContent":true` or `isAccessibleForFree=false` + empty body → `paywalled: true` + teaser; a flagged page that still carries body text returns that text as the free sample) is implemented and unit-tested with synthetic fixtures; a page with no usable body and no paywall signal raises an error, never a fabricated paywall claim.
- **No video pages:** no video links were found in any feed (all 40 main-feed links end in `.html`) — there is no video branch.
- **Name note:** `op-online-mcp` is free on PyPI and npm (both 404) and the official MCP registry lists no op-online.de server — a totally free lane.
- Data: op-online.de's public RSS feeds and article pages — no key, no login, read-only.

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parses the real captured feeds (main 40 items, Politik 40) plus two real article pages (Wirtschaft, Sport) and synthetic paywall fixtures
- `tests/test_live.py` — cautious live requests against op-online.de

Tests: 38/38 green (29 offline + 9 live, 2026-12-08).

## License

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — free for personal and non-commercial use; commercial use needs a separate license (see LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
