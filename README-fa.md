# op-online-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/op-online-mcp

سرور MCP **فقط‌خواندنی** و غیررسمی برای **[op-online.de](https://www.op-online.de)** (اوفنباخ-پست) — روزنامهٔ منطقه‌ای اوفنباخ (گروه ایپن)، پورتال خبری اوفنباخ و منطقهٔ راین-ماین — از طریق فیدهای رسمی RSS (بدون کلید، بدون ورود) و صفحات مقالات که متن کامل آن‌ها از پاراگراف‌های `<article>` رندرشده در سرور می‌آید. تازه‌ترین خبرها، خبرها بر اساس بخش، جست‌وجوی کلیدواژه، خبرها بر اساس نویسنده، فهرست بخش‌ها و متن کامل مقالات. بدون کلید، بدون ورود.

> ساختهٔ محمد عباسی، بخشی از «کارخانهٔ MCP آلمان». وابسته به op-online.de نیست.

## برای ایجنت‌های هوش مصنوعی

به پیکربندی کلاینت MCP اضافه کنید (stdio):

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

یا به‌صورت محلی اجرا کنید: `python -m op_online_mcp.server` (نیازمند `mcp<2` و `httpx`).

## ابزارها

| ابزار | توضیح |
|------|-------------|
| `op_online_latest` | تازه‌ترین خبرهای op-online.de (فید اصلی RSS، ۴۰ مورد)، جدیدترین اول — `limit` بین ۱ تا ۴۰. هر مورد عنوان، لینک مقاله، خلاصه، بخش (از مسیر لینک)، نویسنده (dc:creator — در حدود نیمی از موارد خالی)، آدرس تصویر (media:thumbnail، ۱۲۰۰×۶۷۵) و زمان انتشار دارد |
| `op_online_by_section` | تازه‌ترین خبرهای op-online.de از یک بخش (فید RSS همان بخش، ۴۰ مورد) — `section`: `politik`، `sport`، `wirtschaft`، `verbraucher`، `hessen` یا `offenbach`؛ `limit` بین ۱ تا ۴۰. محلی، فرهنگ، دانش و نظر بخش نیستند (فید آن‌ها HTTP 200 می‌دهد ولی عین فید اصلی است) |
| `op_online_search_news` | جست‌وجوی خبرهای op-online.de با کلیدواژه (عنوان + خلاصه + بخش + نویسنده) در فید اصلی و شش فید بخش — `query` (مثلاً «Offenbach» یا «Eintracht»)، `limit` بین ۱ تا ۴۰. جدیدترین اول، بدون تکرار لینک |
| `op_online_by_author` | تازه‌ترین خبرهای op-online.de از یک نویسنده (فیلد dc:creator فیدها) در فید اصلی و بخش‌ها — `author` (مثلاً «Jörn Polzin»، تطابق زیررشته‌ای، بدون حساسیت به بزرگی و کوچکی حروف)، `limit` بین ۱ تا ۴۰. حدود نیمی از موارد فید نویسنده ندارند و هرگز تطابق نمی‌یابند |
| `op_online_sections` | بخش‌های op-online.de با آدرس فیدهای رسمی RSS آن‌ها — politik, sport, wirtschaft, verbraucher, hessen, offenbach |
| `op_online_get_article` | متن کامل یک صفحهٔ مقالهٔ op-online.de (پاراگراف‌های `<article>` رندرشده در سرور) — `url`: آدرس مقالهٔ op-online.de (‎/wirtschaft/<slug>-zr-<id>.html). عنوان، زمان انتشار، نویسنده (در خبرهای خبرگزاری بدون بایلاین خالی است)، بخش، متن و تعداد واژه‌ها را برمی‌گرداند. صفحهٔ پولی، در صورت وجود، فقط `paywalled: true` با خلاصه را برمی‌گرداند (یا نمونهٔ رایگان، اگر صفحه نمونه داشته باشد). آدرس‌های فید، صفحهٔ اصلی و لینک‌های خارجی رد می‌شوند |
| `op_online_health` | بررسی دسترسی (ok / blocked / error) — یک درخواست مؤدبانه |

خروجی نمونه (`op_online_latest` با `limit` برابر ۱):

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

نکته‌ها:
- سرور فیدهای رسمی **RSS** را می‌خواند — فید اصلی `https://www.op-online.de/rssfeed.rdf` (۴۰ مورد، عنوان کانال «op-online.de - Startseite»، بررسی زنده در ۸ دسامبر ۲۰۲۶) و شش فید بخش `https://www.op-online.de/<section>/rssfeed.rdf` (هر کدام ۴۰ مورد: politik, sport, wirtschaft, verbraucher, hessen, offenbach — همه بررسی زنده در ۸ دسامبر ۲۰۲۶؛ فیدهای بخش موارد متفاوتی دارند، فید اصلی فقط در ۱۳ مورد از ۴۰ مورد با سیاست، در ۰ مورد با ورزش، در ۷ مورد با اقتصاد، در ۳ مورد با مصرف‌کننده، در ۱ مورد با هسن و در ۰ مورد با اوفنباخ هم‌پوشانی دارد).
- **چهار فید عین فید اصلی‌اند و بخش نیستند:** ‎/lokales/rssfeed.rdf‎، ‎/kultur/rssfeed.rdf‎، ‎/wissen/rssfeed.rdf‎ و ‎/meinung/rssfeed.rdf‎ هر کدام ۴۰ از ۴۰ مورد با فید اصلی هم‌پوشانی دارند (عنوان کانال آن‌ها حتی «op-online.de - Startseite» است). `op_online_by_section` آن‌ها را رد می‌کند، مثل فید خالی آب‌وهوای tz.de.
- **موارد فید نویسنده و تصویر دارند، ولی دسته‌بندی ندارند** — بخش از مسیر لینک به دست می‌آید (‎/politik/‎، ‎/sport/‎ و …). ۱۶ مورد از ۴۰ مورد فید اصلی نویسندهٔ `dc:creator` دارند؛ هر ۴۰ مورد تصویر `media:thumbnail` (۱۲۰۰×۶۷۵) دارند. هر ۴۰ لینک نمونه‌برداری‌شدهٔ فید در op-online.de هستند — لینک خارجی دیده نشد، ولی محافظ باقی می‌ماند. بخش‌های مسیر لینک فید اصلی `unterhaltung`، `deutschland`، `welt`، `region` و `leben` را هم شامل می‌شود که فید بخش جداگانه ندارند.
- **متن مقاله، صادقانه:** صفحات op-online.de **یک بلوک JSON-LD دارند — یا یک NewsArticle در سطح بالا، یا یک WebPage که mainEntity آن یک NewsArticle است** (headline، description، datePublished، author — بدون articleBody و بدون کلید isAccessibleForFree) — متن از پاراگراف‌های `<article>` خوانده می‌شود. تگ اسکریپت از ویژگی type **بدون نقل‌قول** استفاده می‌کند (`<script type=application/ld+json>`)، پس عبارت منظم JSON-LD مقادیر بدون نقل‌قول را هم می‌پذیرد. پاراگراف‌های اضافی حذف می‌شوند: خط تاریخ «Stand: …» (به‌عنوان تاریخ تجزیه می‌شود)، بایلاین «Von: …» (به‌عنوان نویسنده نگه داشته می‌شود — «Von: Jörn Polzin» در نمونهٔ ورزش)، قطعهٔ جاوااسکریپت دکمهٔ اشتراک‌گذاری «KommentareDruckenTeilen…»، پاراگراف مستقل خلاصه (عین description در JSON-LD است — حذف می‌شود تا متن خلاصه را تکرار نکند) و پاراگراف‌های تبلیغاتی («Ihr Qualitäts-Ticket der …»، «Unser Newsletter versorgt Sie jeden Abend …»). خلاصه از description در JSON-LD می‌آید. اعتبار همکاری («Dieser Artikel entstand in einer Content-Partnerschaft mit …») متن واقعی مقاله است و نگه داشته می‌شود. نمونه‌ها: مقالهٔ اقتصاد با ۶ پاراگراف / ۲۸۹ واژه، مقالهٔ ورزش با ۱۲ پاراگراف / ۵۶۱ واژه. نویسندهٔ JSON-LD در مطالب دارای نام، یک شخص است («Jörn Polzin») ولی در خبرهای خبرگزاری، سازمان «op-online.de» است — نام سازمان نادیده گرفته می‌شود، پس خبرهای خبرگزاری نویسندهٔ «» دارند.
- **تاریخ از datePublished در JSON-LD می‌آید** («2026-12-08T11:13:36+0100») و در صورت نبود، از خط Stand و تگ `<time datetime="…">`.
- **پی‌وال (دفاعی، تأییدنشده):** صفحات یک پرچم dataLayer با نام `isPaywallContent` دارند (در هر دو مقالهٔ نمونه false است) و هیچ کلید isAccessibleForFree در JSON-LD نیست — هیچ مقالهٔ پولی برای نمونه‌برداری یافت نشد. شاخهٔ پی‌وال (`isPaywallContent":true` یا `isAccessibleForFree=false` + متن خالی ← `paywalled: true` + خلاصه؛ صفحهٔ نشانه‌دار که هنوز متن دارد، آن متن را به‌عنوان نمونهٔ رایگان برمی‌گرداند) پیاده شده و با فیکسچرهای مصنوعی تست شده است؛ صفحه‌ای بدون متن قابل‌استفاده و بدون نشانگر پی‌وال خطا می‌دهد، هرگز ادعای پی‌وال ساختگی نمی‌سازد.
- **صفحهٔ ویدیویی نیست:** در هیچ فیدی لینک ویدیو یافت نشد (هر ۴۰ لینک فید اصلی به `.html` ختم می‌شوند) — شاخهٔ ویدیو وجود ندارد.
- **یادداشت نام:** `op-online-mcp` در PyPI و npm آزاد است (هر دو ۴۰۴) و رجیستری رسمی MCP هیچ سروری برای op-online.de فهرست نمی‌کند — مسیری کاملاً آزاد.
- داده‌ها: فیدهای عمومی RSS و صفحات مقالات op-online.de — بدون کلید، بدون ورود، فقط‌خواندنی.

## توسعه

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — آفلاین، فیدهای واقعی ضبط‌شده (فید اصلی ۴۰ مورد، سیاست ۴۰ مورد) به‌علاوهٔ دو صفحهٔ مقالهٔ واقعی (اقتصاد، ورزش) و فیکسچرهای مصنوعی پی‌وال را تجزیه می‌کند
- `tests/test_live.py` — درخواست‌های زندهٔ محتاطانه به op-online.de

تست‌ها: ۳۸ از ۳۸ سبز (۲۹ آفلاین + ۹ زنده، ۸ دسامبر ۲۰۲۶).

## مجوز

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — رایگان برای استفادهٔ شخصی و غیرتجاری؛ استفادهٔ تجاری به مجوز جداگانه نیاز دارد (به LICENSE مراجعه کنید).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
