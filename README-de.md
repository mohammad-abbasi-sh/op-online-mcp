# op-online-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/op-online-mcp

Inoffizieller **schreibgeschützter** MCP-Server für **[op-online.de](https://www.op-online.de)** (Offenbach-Post) — die Offenbacher Regionalzeitung (Ippen-Gruppe), das Nachrichtenportal für Offenbach und das Rhein-Main-Gebiet — über die offiziellen RSS-Feeds (kein Schlüssel, kein Login) und Artikelseiten, deren Volltext aus den serverseitig gerenderten `<article>`-Absätzen stammt. Neueste Meldungen, Nachrichten nach Rubrik, Stichwortsuche, Nachrichten nach Autor, das Rubrikenverzeichnis und Artikeltexte. Kein Schlüssel, kein Login.

> Gebaut von Mohammad Abbasi im Rahmen der „Germany MCP factory". Nicht mit op-online.de verbunden.

## Für KI-Agenten

In die MCP-Client-Konfiguration eintragen (stdio):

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

Oder lokal starten: `python -m op_online_mcp.server` (benötigt `mcp<2`, `httpx`).

## Tools

| Tool | Beschreibung |
|------|-------------|
| `op_online_latest` | Neueste op-online.de-Meldungen (der offizielle Haupt-RSS-Feed, 40 Einträge), neueste zuerst — `limit` 1..40. Jeder Eintrag hat Titel, Link zum Artikel, Teaser, Rubrik (aus dem Linkpfad), Autor (dc:creator — bei etwa der Hälfte der Einträge leer), Bild-URL (media:thumbnail, 1200x675) und Veröffentlichungszeit |
| `op_online_by_section` | Neueste op-online.de-Meldungen aus einer Rubrik (der offizielle Rubriken-RSS-Feed, 40 Einträge) — `section`: `politik`, `sport`, `wirtschaft`, `verbraucher`, `hessen` oder `offenbach`; `limit` 1..40. Lokales, Kultur, Wissen und Meinung sind KEINE Rubriken (ihre Feeds liefern HTTP 200, enthalten aber den Haupt-Feed wortwörtlich) |
| `op_online_search_news` | op-online.de-Meldungen nach Stichwort suchen (Titel + Teaser + Rubrik + Autor) im Haupt-Feed und den sechs Rubriken-Feeds — `query` (z. B. „Offenbach" oder „Eintracht"), `limit` 1..40. Neueste zuerst, nach Link dedupliziert |
| `op_online_by_author` | Neueste op-online.de-Meldungen eines Autors (das dc:creator-Feld der Feeds) im Haupt- und Rubriken-Feed — `author` (z. B. „Jörn Polzin", Teilstring, Groß-/Kleinschreibung egal), `limit` 1..40. Etwa die Hälfte der Feed-Einträge hat keinen Autor und trifft nie |
| `op_online_sections` | Die op-online.de-Rubriken mit ihren offiziellen RSS-Feed-URLs — politik, sport, wirtschaft, verbraucher, hessen, offenbach |
| `op_online_get_article` | Volltext einer op-online.de-Artikelseite (die serverseitig gerenderten `<article>`-Absätze) — `url`: eine op-online.de-Artikel-URL (/wirtschaft/<slug>-zr-<id>.html). Liefert Titel, Veröffentlichungszeit, Autor ("" bei Agenturmeldungen ohne Byline), Rubrik, Text und Wortzahl. Eine Paywall-Seite liefert, falls sie auftritt, `paywalled: true` mit nur dem Teaser (oder der kostenlosen Leseprobe, wenn die Seite eine trägt). Feed-URLs, Startseite und externe Links werden abgelehnt |
| `op_online_health` | Erreichbarkeitsprüfung (ok / blocked / error) — eine höfliche Anfrage |

Beispielausgabe (`op_online_latest`, `limit` 1):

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

Hinweise:
- Der Server liest die offiziellen **RSS-Feeds** — Haupt-Feed `https://www.op-online.de/rssfeed.rdf` (40 Einträge, Kanal-Titel „op-online.de - Startseite", live geprüft am 2026-12-08) und die sechs Rubriken-Feeds `https://www.op-online.de/<section>/rssfeed.rdf` (je 40 Einträge: politik, sport, wirtschaft, verbraucher, hessen, offenbach — alle live geprüft am 2026-12-08; die Rubriken-Feeds enthalten eigene Einträge, der Haupt-Feed überschneidet sich mit Politik nur bei 13 von 40 Einträgen, mit Sport bei 0, mit Wirtschaft bei 7, mit Verbraucher bei 3, mit Hessen bei 1, mit Offenbach bei 0).
- **Vier Feeds sind der Haupt-Feed wortwörtlich und KEINE Rubriken:** /lokales/rssfeed.rdf, /kultur/rssfeed.rdf, /wissen/rssfeed.rdf und /meinung/rssfeed.rdf überschneiden sich jeweils 40/40 mit dem Haupt-Feed (ihr Kanal-Titel lautet sogar „op-online.de - Startseite"). Sie werden von `op_online_by_section` abgelehnt — wie der leere Wetter-Feed bei tz.de.
- **Feed-Einträge haben Autor und Bild, aber keine Kategorie** — die Rubrik wird aus dem Linkpfad abgeleitet (/politik/, /sport/, …). 16 von 40 Haupt-Feed-Einträgen haben einen `dc:creator`-Autor; alle 40 haben ein `media:thumbnail`-Bild (1200x675). Alle 40 geprüften Feed-Links liegen auf op-online.de — keine externen Links gesehen, die Prüfung bleibt trotzdem. Die Linkpfad-Rubriken des Haupt-Feeds enthalten außerdem `unterhaltung`, `deutschland`, `welt`, `region` und `leben`, die keinen eigenen Rubriken-Feed haben.
- **Artikeltext, ehrlich:** op-online.de-Seiten haben **einen JSON-LD-Block — entweder einen NewsArticle auf oberster Ebene oder eine WebPage, deren mainEntity ein NewsArticle ist** (headline, description, datePublished, author — KEIN articleBody, KEIN isAccessibleForFree-Schlüssel) — der Text stammt aus den `<article>`-Absätzen. Das Script-Tag nutzt ein **unquotiertes** type-Attribut (`<script type=application/ld+json>`), daher toleriert der JSON-LD-Regex auch unquotierte Werte. Herausgefiltert werden: die „Stand: …"-Datumszeile (als Datum geparst), die „Von: …"-Byline (als Autor behalten — „Von: Jörn Polzin" im Sport-Beispiel), der „KommentareDruckenTeilen…"-JavaScript-Blob des Teilen-Widgets, der eigenständige Teaser-Absatz (identisch mit der JSON-LD-Description — entfällt, damit der Text den Teaser nicht wiederholt) sowie Werbeabsätze („Ihr Qualitäts-Ticket der …", „Unser Newsletter versorgt Sie jeden Abend …"). Der Teaser stammt aus der JSON-LD-Description. Der Kooperationshinweis („Dieser Artikel entstand in einer Content-Partnerschaft mit …") ist echter Artikeltext und bleibt. Geprüft: ein Wirtschaft-Artikel 6 Absätze / 289 Wörter, ein Sport-Artikel 12 Absätze / 561 Wörter. Der JSON-LD-Autor ist bei namentlichen Stücken eine Person, bei Agenturmeldungen dagegen die Organisation „op-online.de" — der Organisationsname wird ignoriert, Agenturmeldungen melden Autor "".
- **Das Datum kommt aus dem JSON-LD-datePublished** („2026-12-08T11:13:36+0100"), ersatzweise aus der Stand-Zeile und dem `<time datetime="…">`-Tag.
- **Paywall (defensiv, ungeprüft):** Die Seiten tragen ein dataLayer-Flag `isPaywallContent` (auf beiden geprüften Seiten false) und KEINEN isAccessibleForFree-Schlüssel im JSON-LD — kein Paywall-Artikel konnte geprüft werden. Der Paywall-Zweig (`isPaywallContent":true` oder `isAccessibleForFree=false` + leerer Text → `paywalled: true` + Teaser; eine markierte Seite mit Text liefert den Text als kostenlose Leseprobe) ist implementiert und mit synthetischen Fixtures getestet; eine Seite ohne verwertbaren Text und ohne Paywall-Signal wirft einen Fehler, nie eine erfundene Paywall-Behauptung.
- **Keine Videoseiten:** In keinem Feed wurden Videolinks gefunden (alle 40 Haupt-Feed-Links enden auf `.html`) — es gibt keinen Video-Zweig.
- **Namenshinweis:** `op-online-mcp` ist auf PyPI und npm frei (beide 404), und die offizielle MCP-Registry listet keinen op-online.de-Server — eine völlig freie Spur.
- Daten: die öffentlichen RSS-Feeds und Artikelseiten von op-online.de — kein Schlüssel, kein Login, nur lesend.

## Entwicklung

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parst die echten aufgezeichneten Feeds (Haupt-Feed 40 Einträge, Politik 40) plus zwei echte Artikelseiten (Wirtschaft, Sport) und synthetische Paywall-Fixtures
- `tests/test_live.py` — vorsichtige Live-Anfragen an op-online.de

Tests: 38/38 grün (29 offline + 9 live, 2026-12-08).

## Lizenz

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — kostenlos für persönliche und nicht-kommerzielle Nutzung; kommerzielle Nutzung braucht eine separate Lizenz (siehe LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
