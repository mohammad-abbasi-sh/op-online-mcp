"""Domain logic: shape op-online.de's official RSS feeds and article
pages into compact dicts (stdlib only).

Data source: the official Offenbach-Post RSS feeds (no key,
no login) — main feed https://www.op-online.de/rssfeed.rdf
(40 items, newest first, channel title "op-online.de -
Startseite") and the six section feeds
https://www.op-online.de/<section>/rssfeed.rdf (40 items
each: politik, sport, wirtschaft, verbraucher, hessen,
offenbach) — plus article pages, whose full text comes
from the server-rendered <article> paragraphs (verified
live 2026-12-08: a Wirtschaft article yields 6 body
paragraphs / ~250 words, a Sport article 13 body
paragraphs / ~450 words).

Honest limitations (verified live 2026-12-08):
- The feeds carry NO <category> tags — the section is
  derived from the link path (/politik/, /sport/, ...).
- Feed items DO carry an author (dc:creator, on 17 of the
  40 main-feed items sampled today) and an image
  (media:thumbnail, 1200x675, on all 40) — both are
  exposed on the item.
- FOUR section feeds are the main feed verbatim and are NOT
  exposed as sections: /lokales/rssfeed.rdf,
  /kultur/rssfeed.rdf, /wissen/rssfeed.rdf and
  /meinung/rssfeed.rdf each overlap the main feed 40/40
  (their channel title is even "op-online.de - Startseite").
  politik, sport, wirtschaft, verbraucher, hessen and
  offenbach are genuinely distinct (overlap 0-13 of 40).
- Article pages carry ONE JSON-LD block — either a
  top-level NewsArticle or a WebPage whose mainEntity is
  the NewsArticle (headline, description, datePublished,
  author — NO articleBody, NO isAccessibleForFree key),
  so the body is read from the <article> paragraphs. The
  script tag uses an UNQUOTED type attribute
  (<script type=application/ld+json>), so the JSON-LD
  regex tolerates unquoted values. The chrome paragraphs
  are dropped: the "Stand: ..." date line (parsed as the
  date), the "Von: ..." byline (kept as the author —
  "Von: Jörn Polzin" on the Sport sample; the Wirtschaft
  sample has no byline, and its JSON-LD author is the
  Organization "op-online.de", which is ignored — a real
  person author comes from a Person-typed JSON-LD author
  or the Von line), the "KommentareDruckenTeilen..."
  share-widget blob, the standalone teaser paragraph
  (identical to the JSON-LD description — dropped so the
  body does not repeat the teaser) and promo paragraphs
  ("Unser Newsletter versorgt Sie jeden Abend ...",
  "Ihr Qualitäts-Ticket der ..."). The cooperation credit
  ("Dieser Artikel entstand in einer Content-Partnerschaft
  mit ...") is real article text and is kept.
- The date comes from the JSON-LD datePublished (e.g.
  "2026-12-08T11:13:36+0100"), falling back to the Stand
  line and the <time datetime="..."> tag.
- Paywall (defensive, unverified): the pages carry a
  dataLayer "isPaywallContent" flag (false on both sampled
  articles) and NO isAccessibleForFree key; no paywalled
  article could be sampled. The paywall branch
  (isPaywallContent":true or isAccessibleForFree=false +
  empty body -> paywalled=true + teaser) is implemented +
  unit-tested with a synthetic fixture; a page with no
  usable body and no paywall signal raises ValueError,
  never a fabricated paywall claim. A page that IS flagged
  not-free but still carries body text returns paywalled=true
  with that text as the free sample (teaser_only=true).
- No video pages were found in any feed (all 40 main-feed
  links end in .html) — there is no video branch.
- Fixture hygiene: the recorded article pages were grepped
  for API keys (AIza... and similar) before commit — none
  found; no test depends on key strings.
"""
from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

BASE = "https://www.op-online.de"
MAIN_FEED = f"{BASE}/rssfeed.rdf"
SECTION_FEEDS = {
    "politik": f"{BASE}/politik/rssfeed.rdf",
    "sport": f"{BASE}/sport/rssfeed.rdf",
    "wirtschaft": f"{BASE}/wirtschaft/rssfeed.rdf",
    "verbraucher": f"{BASE}/verbraucher/rssfeed.rdf",
    "hessen": f"{BASE}/hessen/rssfeed.rdf",
    "offenbach": f"{BASE}/offenbach/rssfeed.rdf",
}
SECTION_LABELS = {
    "politik": "Politik",
    "sport": "Sport",
    "wirtschaft": "Wirtschaft",
    "verbraucher": "Verbraucher",
    "hessen": "Hessen",
    "offenbach": "Offenbach",
}
SECTIONS = tuple(SECTION_FEEDS)
# Feeds searched by op_online_search_news / op_online_by_author:
# main + all section feeds (7 x 40 items; the section feeds
# carry distinct items — the main feed overlaps politik by
# only 13 of 40, sport by 0, wirtschaft by 7, verbraucher
# by 3, hessen by 1, offenbach by 0).
SEARCH_FEEDS = (MAIN_FEED, *SECTION_FEEDS.values())
BERLIN_TZ = ZoneInfo("Europe/Berlin")


def validate_limit(limit: int) -> int:
    """Clamp/validate the page size (feeds carry 40 items)."""
    if not 1 <= limit <= 40:
        raise ValueError(f"limit out of range: {limit} (expected 1..40)")
    return limit


def validate_section(section: str) -> str:
    """Section slug, case-insensitively: politik, sport,
    wirtschaft, verbraucher, hessen or offenbach. lokales,
    kultur, wissen and meinung are NOT sections: their feeds
    return HTTP 200 but carry the main feed verbatim (40/40
    overlap, verified live 2026-12-08)."""
    key = (section or "").strip().casefold()
    if key not in SECTION_FEEDS:
        raise ValueError(
            "unknown section: "
            f"{section!r} (expected one of {', '.join(SECTIONS)})"
        )
    return key


_TAG_RE = re.compile(r"<[^>]+>")


def _strip_tags(raw: str) -> str:
    text = _TAG_RE.sub("", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _rfc822(date_text: str) -> str | None:
    if not date_text:
        return None
    try:
        dt = parsedate_to_datetime(date_text.strip())
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError):
        return None


def _german_datetime(date_text: str) -> str | None:
    """'03.12.2026, 11:18 Uhr' or '2026-12-03 11:18' (Europe/
    Berlin) or an ISO datetime such as '2026-12-08T11:13:36+0100'
    (the JSON-LD datePublished form on op-online.de pages) or
    '2026-12-07T10:19:16Z' (the <time datetime> form) -> UTC ISO
    string."""
    if not date_text:
        return None
    text = date_text.strip()
    if "T" in text:
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=BERLIN_TZ)
        return dt.astimezone(timezone.utc).isoformat()
    for fmt in ("%d.%m.%Y, %H:%M Uhr", "%Y-%m-%d %H:%M"):
        try:
            dt = datetime.strptime(text, fmt)
        except ValueError:
            continue
        return dt.replace(tzinfo=BERLIN_TZ).astimezone(timezone.utc).isoformat()
    return None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def canonical_link(link: str) -> str:
    """Strip tracking query params from a feed link."""
    parsed = urlparse(link)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def _section_from_link(link: str) -> str:
    """First path segment of an op-online.de article URL, e.g.
    'wirtschaft' for /wirtschaft/koalition-....html, 'sport'
    for /sport/eintracht-frankfurt/....html — '' when there is
    no segment (e.g. the channel's home-page link)."""
    parts = [p for p in urlparse(link).path.split("/") if p]
    if not parts:
        return ""
    return parts[0].casefold()


def compact_item(item: ET.Element) -> dict | None:
    """One RSS <item>: title, canonical link, teaser (the plain-
    text description), publish time, section (from the link
    path), author (dc:creator, "" when absent) and image_url
    (media:thumbnail, "" when absent).

    Returns None for off-site links (none seen in the feeds as
    of 2026-12-08 — all 40 sampled links are op-online.de —
    but the guard stays) and for the channel's own home-page
    link.
    """
    link = ""
    for child in item:
        if _local(child.tag) == "link" and (child.text or "").strip():
            link = canonical_link(child.text.strip())
            break
    if not link.startswith("https://www.op-online.de/"):
        return None
    if urlparse(link).path.rstrip("/") in ("", "/index.html"):
        return None
    title = ""
    description = ""
    published = None
    author = ""
    image_url = ""
    for child in item:
        name = _local(child.tag)
        if name == "title":
            title = html.unescape((child.text or "").strip())
        elif name == "description":
            description = _strip_tags(child.text or "")
        elif name == "pubDate":
            published = _rfc822(child.text or "")
        elif name == "creator":
            author = html.unescape((child.text or "").strip())
        elif name == "thumbnail":
            image_url = (child.get("url") or "").strip()
    if not title:
        title = description
    return {
        "title": title,
        "link": link,
        "description": description,
        "published": published,
        "section": _section_from_link(link),
        "author": author,
        "image_url": image_url,
    }


def parse_rss(xml_text: str) -> dict:
    """Parse an op-online.de RSS feed into {feed_title, count,
    items}. Raises ValueError on malformed XML or a non-RSS
    document."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ValueError(f"invalid RSS XML: {e}") from e
    if _local(root.tag) != "rss":
        raise ValueError("unexpected feed shape: no <rss> element")
    channel = root.find("channel")
    if channel is None:
        raise ValueError("unexpected feed shape: no <channel> element")
    title_elem = channel.find("title")
    feed_title = (
        html.unescape((title_elem.text or "").strip())
        if title_elem is not None
        else ""
    )
    items = []
    for item in channel.findall("item"):
        compacted = compact_item(item)
        if compacted is not None:
            items.append(compacted)
    return {
        "feed_title": feed_title,
        "count": len(items),
        "items": items,
    }


def sections_directory() -> list:
    """The sections with their official feed URLs — static (the
    feeds carry no category data to derive this from live)."""
    return [
        {
            "slug": slug,
            "label": SECTION_LABELS[slug],
            "feed": SECTION_FEEDS[slug],
        }
        for slug in SECTIONS
    ]


_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S | re.I)
_TIME_RE = re.compile(r'<time[^>]*datetime="([^"]+)"', re.I)
_ARTICLE_OPEN_RE = re.compile(r"<article\b[^>]*>", re.S | re.I)
_META_DESC_RE = re.compile(
    r'<meta[^>]*name="description"[^>]*content="([^"]*)"',
    re.S | re.I,
)
_META_DESC_RE2 = re.compile(
    r'<meta[^>]*content="([^"]*)"[^>]*name="description"',
    re.S | re.I,
)
# op-online.de uses an UNQUOTED type attribute:
# <script type=application/ld+json> — the regex tolerates
# quoted or unquoted values.
_LD_JSON_RE = re.compile(
    r'<script[^>]*type=["\']?application/ld\+json["\']?[^>]*>'
    r"(.*?)</script>",
    re.S | re.I,
)
# Paywall markers (defensive — no paywalled article could be
# sampled: the dataLayer "isPaywallContent" flag is false on
# both sampled articles and there is NO isAccessibleForFree
# key in the JSON-LD at all). The bare word "Paywall" is NOT
# a marker: it can appear in a dataLayer key name even on
# free pages. The primary paywall signal is the dataLayer
# isPaywallContent flag (see _has_paywall_marker) plus a
# JSON-LD isAccessibleForFree=false, if one ever appears.
_PAYWALL_MARKERS = ('isPaywallContent":true', "idjs-Paywall")
# The share-widget blob lives inside a <p> — it starts
# with this. On op-online it is its OWN <p> (unlike hna,
# where it is merged with the caption and the lede).
_JS_BLOB_PREFIX = "KommentareDruckenTeilen"
# Promo paragraphs that live inside <article> on some pages
# (Ippen pattern; none seen inside op-online's <article>
# blocks on the sampled pages, kept as a defensive filter).
_PROMO_PREFIXES = (
    "Unser Newsletter versorgt Sie",
    "Ihr Qualitäts-Ticket der",
)


def _article_block(html_text: str) -> str:
    """The <article> block, found by depth-counting <article>
    tags. Returns "" when there is no such block."""
    m = _ARTICLE_OPEN_RE.search(html_text)
    if not m:
        return ""
    start = m.start()
    depth = 0
    for mm in re.finditer(r"</?article\b", html_text[start:]):
        if mm.group(0) == "<article":
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return html_text[start:start + mm.end()]
    return html_text[start:]


def _ssr_body(html_text: str, teaser: str = "") -> tuple[str, str, str | None]:
    """Body text from the page's <article> paragraphs, in
    document order, plus the byline author and the Stand date.

    Drops the chrome paragraphs: the "Stand: ..." date line
    (parsed as the date), the "Von: <author>" / "Von <author>."
    byline (kept as the author — "Von: Jörn Polzin" on the
    Sport sample; the Wirtschaft sample has no byline), the
    "KommentareDruckenTeilen..." share-widget blob, the
    standalone teaser paragraph (identical to the JSON-LD
    description — dropped so the body does not repeat the
    teaser) and promo paragraphs ("Unser Newsletter versorgt
    Sie jeden Abend ...", "Ihr Qualitäts-Ticket der ...").
    De-duplicates identical paragraphs. Returns (body,
    author, published).

    Raises ValueError when no usable body paragraphs are found.
    """
    block = _article_block(html_text)
    if not block:
        raise ValueError(
            "no article text found on this page (no <article> block)"
        )
    paras: list[str] = []
    seen: set[str] = set()
    author = ""
    published = None
    for pm in re.finditer(r"<p[^>]*>(.*?)</p>", block, re.S | re.I):
        text = _strip_tags(pm.group(1))
        if not text:
            continue
        if text.startswith("Stand:"):
            parsed = _german_datetime(text[len("Stand:"):].strip())
            if parsed and not published:
                published = parsed
            continue
        if text.startswith("Von:"):
            if not author:
                author = text[len("Von:"):].strip().rstrip(".")
            continue
        if text.startswith("Von ") and len(text) < 60:
            # "Von Gretchen Reynolds." — byline at the end.
            if not author:
                author = text[len("Von "):].strip().rstrip(".")
            continue
        if text.startswith(_JS_BLOB_PREFIX) or "function(a,b)" in text:
            continue  # share-widget blob, not article text
        if teaser and text == teaser:
            continue  # the teaser paragraph repeats the description
        if any(text.startswith(p) for p in _PROMO_PREFIXES):
            continue  # promo paragraph inside <article>, not text
        if text in seen:
            continue  # repeated paragraph
        seen.add(text)
        paras.append(text)
    body = "\n\n".join(paras).strip()
    if not body:
        raise ValueError(
            "no article text found on this page (the <article> body is "
            "empty after filtering)"
        )
    return body, author, published


def _meta_description(html_text: str) -> str:
    for rx in (_META_DESC_RE, _META_DESC_RE2):
        m = rx.search(html_text)
        if m:
            return html.unescape(m.group(1)).strip()
    return ""


def _author_name(author) -> str:
    """Normalise a JSON-LD author value to a plain person name.

    op-online.de's JSON-LD author is a Person on bylined
    pieces ("Jörn Polzin") but an Organization on agency
    pieces ({"@type": "Organization", "name":
    "op-online.de"}) — the Organization name is NOT a person
    author and is ignored ("")."""
    if isinstance(author, str):
        return author.strip()
    if isinstance(author, dict):
        if author.get("@type") == "Organization":
            return ""
        return str(author.get("name") or "").strip()
    if isinstance(author, list):
        for entry in author:
            name = _author_name(entry)
            if name:
                return name
    return ""


def _json_ld_news(html_text: str) -> dict:
    """The NewsArticle data from the page's JSON-LD block.

    op-online.de carries ONE JSON-LD block — either a
    top-level NewsArticle (the Sport sample) or a WebPage
    whose mainEntity is the NewsArticle (the Wirtschaft
    sample) — with headline, description, datePublished and
    author, but NO articleBody and NO isAccessibleForFree
    key. A top-level NewsArticle block is accepted, as is
    the WebPage/mainEntity form, for robustness. Returns {}
    when no usable block is found. author is normalised to
    a plain person name ("" when absent or Organization —
    the Wirtschaft sample's author is the Organization
    "op-online.de")."""
    for m in _LD_JSON_RE.finditer(html_text):
        try:
            data = json.loads(m.group(1))
        except (ValueError, TypeError):
            continue
        if not isinstance(data, dict):
            continue
        news = data
        if data.get("@type") == "WebPage":
            main = data.get("mainEntity")
            if isinstance(main, dict):
                news = main
            else:
                continue
        if news.get("@type") != "NewsArticle":
            continue
        return {
            "headline": str(news.get("headline") or "").strip(),
            "description": str(news.get("description") or "").strip(),
            "datePublished": str(news.get("datePublished") or "").strip(),
            "author": _author_name(news.get("author")),
            "isAccessibleForFree": news.get("isAccessibleForFree"),
        }
    return {}


def _has_paywall_marker(html_text: str) -> bool:
    return any(m in html_text for m in _PAYWALL_MARKERS)


def parse_article(html_text: str, url: str = "") -> dict:
    """Extract the article from an op-online.de page.

    The body comes from the <article> paragraphs (the Stand
    date line, the Von byline, the share-widget blob, the
    standalone teaser paragraph and promo paragraphs are
    filtered out); the headline, teaser, date and author
    come from the JSON-LD NewsArticle (top-level or
    mainEntity of the WebPage block), falling back to the
    <h1>, the meta description, the Stand line and the Von
    line. Returns {title, description, body, author,
    published, section, word_count, teaser_only, kind,
    paywalled}. Raises ValueError when no usable text is
    found and the page shows no paywall signal. A paywalled
    page (marker or isAccessibleForFree=false + empty body)
    returns paywalled=true with the teaser only, never
    fabricated text; a flagged page that still carries body
    text returns that text as the free sample
    (teaser_only=true).
    """
    ld = _json_ld_news(html_text)
    free = ld.get("isAccessibleForFree")
    flagged = free is False or _has_paywall_marker(html_text)
    article_html = _article_block(html_text) or html_text
    h1 = _H1_RE.search(article_html)
    title = ld.get("headline") or (_strip_tags(h1.group(1)) if h1 else "")
    if not title:
        title_match = re.search(
            r"<title[^>]*>(.*?)</title>", html_text, re.S | re.I
        )
        if title_match:
            title = _strip_tags(title_match.group(1))
            title = re.sub(r"\s*\|\s*op-online\.de.*$", "", title)
    teaser = ld.get("description") or _meta_description(html_text)
    try:
        body, author, published = _ssr_body(html_text, teaser=teaser)
    except ValueError:
        if flagged:
            return {
                "title": title,
                "description": teaser,
                "body": "",
                "author": ld.get("author") or "",
                "published": (
                    _german_datetime(ld.get("datePublished") or "")
                    if ld.get("datePublished")
                    else None
                ),
                "section": _section_from_link(url),
                "word_count": 0,
                "teaser_only": True,
                "kind": "article",
                "paywalled": True,
            }
        raise
    if not published:
        if ld.get("datePublished"):
            published = _german_datetime(ld["datePublished"])
        if not published:
            time_m = _TIME_RE.search(article_html) or _TIME_RE.search(html_text)
            if time_m:
                published = _german_datetime(time_m.group(1)) or _rfc822(
                    time_m.group(1)
                )
    if not author:
        author = ld.get("author") or ""
    # The teaser is the JSON-LD description (the standalone
    # teaser paragraph is dropped from the body); fall back
    # to the meta description, then the first body paragraph.
    description = (
        ld.get("description")
        or _meta_description(html_text)
        or (body.split("\n\n", 1)[0] if body else "")
    )
    paywalled = flagged
    return {
        "title": title,
        "description": description,
        "body": body,
        "author": author,
        "published": published,
        "section": _section_from_link(url),
        "word_count": len(body.split()),
        "teaser_only": paywalled,
        "kind": "article",
        "paywalled": paywalled,
    }


def search_items(items: list, query: str) -> list:
    """Case-insensitive substring match over title + description
    + section + author."""
    q = (query or "").strip().casefold()
    if not q:
        raise ValueError("query must not be empty")
    return [
        it for it in items
        if q in (it.get("title") or "").casefold()
        or q in (it.get("description") or "").casefold()
        or q in (it.get("section") or "").casefold()
        or q in (it.get("author") or "").casefold()
    ]


def filter_by_author(items: list, author: str) -> list:
    """Case-insensitive substring match over the dc:creator
    author field."""
    q = (author or "").strip().casefold()
    if not q:
        raise ValueError("author must not be empty")
    return [
        it for it in items
        if q in (it.get("author") or "").casefold()
    ]


def dedupe_sort(items: list) -> list:
    """De-duplicate by canonical link, newest first (empty publish
    time sorts last)."""
    seen: dict[str, dict] = {}
    order: list[dict] = []
    for it in items:
        if it["link"] not in seen:
            seen[it["link"]] = it
            order.append(it)
    order.sort(key=lambda it: it.get("published") or "", reverse=True)
    return order
