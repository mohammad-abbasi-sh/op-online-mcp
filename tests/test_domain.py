"""Offline tests — parse the recorded op-online.de fixtures only,
no network.

Run:  pytest tests/test_domain.py -v
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from op_online_mcp import domain as dom

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def _read(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


class TestParseRss(unittest.TestCase):
    def setUp(self):
        self.feed = dom.parse_rss(_read("feed.xml"))
        self.items = self.feed["items"]

    def test_feed_shape(self):
        # 40 items in the XML; the channel <link> is not an item.
        self.assertEqual(self.feed["count"], 40)
        self.assertEqual(len(self.items), 40)
        self.assertEqual(self.feed["feed_title"], "op-online.de - Startseite")

    def test_first_item_fields(self):
        first = self.items[0]
        self.assertEqual(
            first["title"],
            "Royal-Experten schlagen Alarm – Kate könnte die Monarchie "
            "ins Chaos stürzen",
        )
        self.assertEqual(
            first["link"],
            "https://www.op-online.de/unterhaltung/royal-experten-"
            "schlagen-alarm-kate-koennte-die-monarchie-ins-chaos-"
            "stuerzen-zr-94628464.html",
        )
        self.assertEqual(
            first["description"],
            "Kate gilt als Hoffnungsträgerin der Windsors und ist "
            "aus dem britischen Königshaus kaum noch wegzudenken. "
            "Doch genau das könnte zur Gefahr werden.",
        )
        self.assertEqual(first["published"], "2026-12-08T10:38:14+00:00")
        self.assertEqual(first["section"], "unterhaltung")
        self.assertEqual(first["author"], "")
        self.assertEqual(
            first["image_url"],
            "https://www.op-online.de/assets/images/44/999/"
            "44999086-unliebsame-ueberraschung-fuer-prinzessin-"
            "kate-und-prinz-william-auf-dem-landsitz-des-paares-"
            "in-norfolk-haben-sich-unbefugte-personen-zutritt-"
            "42ef.jpg",
        )

    def test_authors_and_images(self):
        # 16 of 40 items carry a dc:creator; all 40 carry a
        # media:thumbnail image.
        self.assertEqual(
            sum(1 for i in self.items if i["author"]), 16
        )
        self.assertEqual(
            sum(1 for i in self.items if i["image_url"]), 40
        )

    def test_descriptions_never_empty(self):
        self.assertTrue(all(i["description"] for i in self.items))

    def test_section_from_link_path(self):
        counts = {}
        for i in self.items:
            counts[i["section"]] = counts.get(i["section"], 0) + 1
        self.assertEqual(counts.get("politik"), 11)
        self.assertEqual(counts.get("wirtschaft"), 6)
        self.assertEqual(counts.get("deutschland"), 5)
        self.assertEqual(counts.get("welt"), 5)
        self.assertEqual(counts.get("unterhaltung"), 4)
        self.assertEqual(counts.get("verbraucher"), 4)
        self.assertEqual(counts.get("region"), 2)
        self.assertEqual(counts.get("sport"), 1)
        self.assertEqual(counts.get("hessen"), 1)
        self.assertEqual(counts.get("leben"), 1)

    def test_no_offsite_links(self):
        self.assertTrue(all(
            i["link"].startswith("https://www.op-online.de/")
            for i in self.items
        ))

    def test_no_query_params_in_links(self):
        self.assertTrue(all("?" not in i["link"] for i in self.items))

    def test_dedupe_sort_newest_first(self):
        merged = dom.dedupe_sort(self.items * 2)
        self.assertEqual(len(merged), 40)
        pubs = [i["published"] for i in merged]
        self.assertEqual(pubs, sorted(pubs, reverse=True))

    def test_invalid_xml(self):
        with self.assertRaises(ValueError):
            dom.parse_rss("<not xml")


class TestSectionFeeds(unittest.TestCase):
    def test_politik_feed(self):
        feed = dom.parse_rss(_read("feed-politik.xml"))
        self.assertEqual(feed["count"], 40)
        self.assertEqual(feed["feed_title"], "op-online.de - Politik")
        self.assertTrue(all(i["section"] == "politik" for i in feed["items"]))


class TestValidation(unittest.TestCase):
    def test_validate_limit(self):
        self.assertEqual(dom.validate_limit(10), 10)
        self.assertEqual(dom.validate_limit(40), 40)
        with self.assertRaises(ValueError):
            dom.validate_limit(0)
        with self.assertRaises(ValueError):
            dom.validate_limit(41)

    def test_validate_section(self):
        self.assertEqual(dom.validate_section("Politik"), "politik")
        self.assertEqual(dom.validate_section("OFFENBACH"), "offenbach")
        self.assertEqual(dom.validate_section("hessen"), "hessen")
        with self.assertRaises(ValueError):
            dom.validate_section("hamburg")
        # lokales, kultur, wissen and meinung are NOT sections:
        # their feeds return HTTP 200 but carry the main feed
        # verbatim (40/40 overlap, verified live 2026-12-08).
        with self.assertRaises(ValueError):
            dom.validate_section("lokales")
        with self.assertRaises(ValueError):
            dom.validate_section("kultur")
        with self.assertRaises(ValueError):
            dom.validate_section("wissen")
        with self.assertRaises(ValueError):
            dom.validate_section("meinung")


class TestSearch(unittest.TestCase):
    def setUp(self):
        self.items = dom.parse_rss(_read("feed.xml"))["items"]

    def test_search_title(self):
        found = dom.search_items(self.items, "Kate")
        self.assertEqual(len(found), 1)
        self.assertTrue(all(
            "kate" in (i["title"] + i["description"]).casefold()
            for i in found
        ))

    def test_search_section(self):
        # 11 items are IN the politik section; none mention
        # "Politik" elsewhere (search matches title +
        # description + section + author).
        found = dom.search_items(self.items, "politik")
        self.assertEqual(len(found), 11)

    def test_search_keyword(self):
        found = dom.search_items(self.items, "Energie")
        self.assertEqual(len(found), 2)

    def test_search_empty_query(self):
        with self.assertRaises(ValueError):
            dom.search_items(self.items, "  ")


class TestFilterByAuthor(unittest.TestCase):
    def setUp(self):
        self.items = dom.parse_rss(_read("feed.xml"))["items"]

    def test_by_author(self):
        authors = [i["author"] for i in self.items if i["author"]]
        self.assertTrue(authors)
        first = authors[0]
        found = dom.filter_by_author(self.items, first)
        self.assertGreaterEqual(len(found), 1)
        self.assertTrue(all(
            first.casefold() in i["author"].casefold() for i in found
        ))

    def test_by_author_case_insensitive(self):
        authors = [i["author"] for i in self.items if i["author"]]
        found = dom.filter_by_author(self.items, authors[0].lower())
        self.assertGreaterEqual(len(found), 1)

    def test_by_author_no_match(self):
        self.assertEqual(dom.filter_by_author(self.items, "Niemand"), [])

    def test_by_author_empty(self):
        with self.assertRaises(ValueError):
            dom.filter_by_author(self.items, "  ")


class TestSectionsDirectory(unittest.TestCase):
    def test_directory(self):
        entries = dom.sections_directory()
        self.assertEqual(len(entries), 6)
        slugs = [e["slug"] for e in entries]
        self.assertEqual(
            slugs,
            ["politik", "sport", "wirtschaft", "verbraucher",
             "hessen", "offenbach"],
        )
        self.assertTrue(all(
            e["feed"].startswith("https://www.op-online.de/")
            and e["feed"].endswith("/rssfeed.rdf")
            for e in entries
        ))


class TestJsonLd(unittest.TestCase):
    def test_webpage_main_entity(self):
        # The Wirtschaft sample carries a WebPage block whose
        # mainEntity is the NewsArticle — and the script tag
        # uses an UNQUOTED type attribute
        # (<script type=application/ld+json>).
        ld = dom._json_ld_news(_read("article-wirtschaft.html"))
        self.assertEqual(
            ld["headline"],
            "Koalition steuert auf Einigung bei Energiereformen zu",
        )
        # The author is the Organization "op-online.de" —
        # not a person author, so it is ignored.
        self.assertEqual(ld["author"], "")
        self.assertEqual(ld["datePublished"], "2026-12-08T11:13:36+0100")
        # op-online.de carries NO isAccessibleForFree key.
        self.assertIsNone(ld["isAccessibleForFree"])
        self.assertTrue(ld["description"].startswith("Nach langem Ringen"))

    def test_top_level_news_article(self):
        # The Sport sample carries a top-level NewsArticle
        # block with a Person author.
        ld = dom._json_ld_news(_read("article-sport.html"))
        self.assertEqual(ld["author"], "Jörn Polzin")
        self.assertEqual(ld["datePublished"], "2026-12-08T08:42:17+0100")
        self.assertIsNone(ld["isAccessibleForFree"])

    def test_unquoted_ld_json(self):
        # The op-online form: unquoted type attribute.
        html = (
            "<html><head></head><body>"
            "<script type=application/ld+json>"
            '{"@context":"https://schema.org","@type":"NewsArticle",'
            '"headline":"Test","description":"Teaser.",'
            '"datePublished":"2026-12-08T10:00:00+0100",'
            '"author":{"@type":"Person","name":"Anna Test"}}'
            "</script></body></html>"
        )
        ld = dom._json_ld_news(html)
        self.assertEqual(ld["headline"], "Test")
        self.assertEqual(ld["author"], "Anna Test")


class TestParseArticle(unittest.TestCase):
    def test_wirtschaft_agency_piece(self):
        # A short agency piece: 6 body paragraphs / 289 words.
        # The Stand date line, the share-widget blob and the
        # standalone teaser paragraph are filtered out; the
        # headline, teaser and date come from the JSON-LD
        # NewsArticle; there is no byline and the JSON-LD
        # author is the Organization "op-online.de", so the
        # author is "".
        art = dom.parse_article(
            _read("article-wirtschaft.html"),
            "https://www.op-online.de/wirtschaft/koalition-steuert-"
            "auf-einigung-bei-energiereformen-zu-zr-94628403.html",
        )
        self.assertEqual(
            art["title"],
            "Koalition steuert auf Einigung bei Energiereformen zu",
        )
        self.assertEqual(art["word_count"], 289)
        self.assertEqual(art["body"].count("\n\n") + 1, 6)
        self.assertTrue(art["body"].startswith(
            "Berlin - Die schwarz-rote Koalition steuert nach "
            "einem langen Ringen auf eine Einigung bei "
            "Energiereformen zu."
        ))
        self.assertNotIn("KommentareDruckenTeilen", art["body"])
        self.assertNotIn("function(a,b)", art["body"])
        self.assertNotIn("Stand:", art["body"])
        # The teaser paragraph is dropped from the body.
        self.assertNotIn(art["description"], art["body"])
        self.assertEqual(
            art["description"],
            "Nach langem Ringen könnten Energiereformen doch "
            "noch in dieser Woche vom Bundestag verabschiedet "
            "werden. Die Zeit für eine Einigung drängt.",
        )
        self.assertEqual(art["author"], "")
        self.assertEqual(art["kind"], "article")
        self.assertFalse(art["teaser_only"])
        self.assertFalse(art["paywalled"])
        self.assertEqual(art["published"], "2026-12-08T10:13:00+00:00")
        self.assertEqual(art["section"], "wirtschaft")

    def test_sport_bylined_piece(self):
        # A bylined piece: 12 body paragraphs / 561 words.
        # "Von: Jörn Polzin" is kept as the author. (The
        # headline carries the site's own truncation:
        # "Eintracht-Frankfur" — asserted as-is.)
        art = dom.parse_article(
            _read("article-sport.html"),
            "https://www.op-online.de/sport/eintracht-frankfurt/"
            "der-aufschwung-des-ansgar-knauff-bei-eintracht-"
            "frankfur-94628012.html",
        )
        self.assertEqual(
            art["title"],
            "Der Aufschwung des Ansgar Knauff bei Eintracht-Frankfur",
        )
        self.assertEqual(art["word_count"], 561)
        self.assertEqual(art["body"].count("\n\n") + 1, 12)
        self.assertTrue(art["body"].startswith(
            "Frankfurt – Manchmal macht es den Anschein, als ob "
            "Ansgar Knauff dieser Wirbel um seine Person etwas "
            "unheimlich ist."
        ))
        self.assertNotIn("KommentareDruckenTeilen", art["body"])
        self.assertNotIn("Von: Jörn", art["body"])
        self.assertEqual(art["author"], "Jörn Polzin")
        self.assertEqual(art["kind"], "article")
        self.assertFalse(art["teaser_only"])
        self.assertFalse(art["paywalled"])
        self.assertEqual(art["published"], "2026-12-08T07:42:00+00:00")
        self.assertEqual(art["section"], "sport")

    def test_paywalled_synthetic(self):
        # Defensive branch: dataLayer isPaywallContent=true +
        # empty body -> paywalled, teaser from the JSON-LD
        # description, never fabricated text.
        html = (
            "<html><head><title>Test | op-online.de</title>"
            '<meta name="description" content="Teaser text here.">'
            "</head><body>"
            "<script>var x = {\"isPaywallContent\":true};</script>"
            "<script type=application/ld+json>"
            '{"@context":"https://schema.org","@type":"NewsArticle",'
            '"headline":"Test","description":"Teaser text here.",'
            '"datePublished":"2026-12-08T10:00:00+0100"}'
            "</script>"
            "<article>"
            '<time datetime="2026-12-08 10:00"></time>'
            "</article></body></html>"
        )
        art = dom.parse_article(html, "https://www.op-online.de/welt/x.html")
        self.assertTrue(art["paywalled"])
        self.assertTrue(art["teaser_only"])
        self.assertEqual(art["body"], "")
        self.assertEqual(art["description"], "Teaser text here.")
        self.assertEqual(art["word_count"], 0)

    def test_paywalled_with_sample(self):
        # A flagged page that still carries body text returns
        # that text as the free sample (teaser_only=true).
        html = (
            "<html><head><title>Test | op-online.de</title></head><body>"
            "<script>var x = {\"isPaywallContent\":true};</script>"
            "<script type=application/ld+json>"
            '{"@context":"https://schema.org","@type":"NewsArticle",'
            '"headline":"Test","description":"Teaser.",'
            '"datePublished":"2026-12-08T10:00:00+0100"}'
            "</script>"
            "<article><p>Free sample paragraph one.</p>"
            "<p>Free sample paragraph two.</p></article>"
            "</body></html>"
        )
        art = dom.parse_article(html, "https://www.op-online.de/welt/x.html")
        self.assertTrue(art["paywalled"])
        self.assertTrue(art["teaser_only"])
        self.assertEqual(art["word_count"], 8)
        self.assertIn("Free sample paragraph one", art["body"])

    def test_no_body_no_marker_raises(self):
        with self.assertRaises(ValueError):
            dom.parse_article("<html><body>nothing here</body></html>")


if __name__ == "__main__":
    unittest.main()
