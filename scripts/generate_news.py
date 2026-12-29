import json
import re
import html
import ssl
from urllib.parse import parse_qsl, quote_plus, urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen
from datetime import datetime, timezone, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data.json"
ARCHIVE_PATH = ROOT / "archive.json"
IST = ZoneInfo("Asia/Kolkata")
NOW_UTC = datetime.now(timezone.utc)
NOW_IST = NOW_UTC.astimezone(IST)
WINDOW = NOW_UTC - timedelta(hours=36)
ARCHIVE_DAYS = 30
ARCHIVE_WINDOW = NOW_UTC - timedelta(days=ARCHIVE_DAYS)
ARCHIVE_PER_QUERY = 20
ARCHIVE_PER_PLATFORM = 100

CATEGORIES = [
    "Google Ads",
    "Microsoft Ads",
    "Meta Ads",
    "Amazon Ads",
    "TikTok Ads",
    "LinkedIn Ads",
    "Search & SEO",
    "Analytics",
    "AI & Agents",
    "Creative AI & Design",
    "MarTech & Automation",
    "Ecommerce",
]

# Mandatory official-source searches run before broader discovery.
# Google News RSS is a discovery/indexing layer, not a guarantee of real-time or exhaustive coverage.
OFFICIAL_SOURCE_QUERIES = {
    "Google Ads": [
        'site:blog.google/products/ads-commerce/ Google Ads OR Demand Gen OR Performance Max OR AI Max',
        'site:ads-developers.googleblog.com Google Ads API release',
        'site:support.google.com/google-ads/ announcement OR feature OR update',
        'site:blog.google/products/marketingplatform/ Display & Video 360 OR measurement',
    ],
    "Microsoft Ads": [
        'site:about.ads.microsoft.com/en/blog Microsoft Advertising update OR AI OR ads',
        'site:learn.microsoft.com/advertising/ release notes API',
    ],
    "Meta Ads": [
        'site:facebook.com/business/news Meta ads advertising update',
        'site:about.fb.com/news/ advertising business AI',
        'site:developers.facebook.com/blog/ Marketing API OR Conversions API',
    ],
    "Amazon Ads": [
        'site:advertising.amazon.com/resources/whats-new Amazon Ads',
        'site:advertising.amazon.com/resources/library advertising AI measurement',
    ],
    "TikTok Ads": [
        'site:ads.tiktok.com/business/en/blog/ TikTok ads update OR Smart+ OR AI',
        'site:ads.tiktok.com/help/ advertising update',
    ],
    "LinkedIn Ads": [
        'site:business.linkedin.com/advertise/ads/product-updates LinkedIn Ads',
        'site:linkedin.com/business/marketing/blog advertising product update',
        'site:learn.microsoft.com/linkedin/marketing/ API release',
    ],
    "Search & SEO": [
        'site:developers.google.com/search/blog Google Search AI update',
        'site:blogs.bing.com/webmaster/ Bing AI search update',
        'site:status.search.google.com/products/rGHU1u87FJnkP6W2GwMi/history Google Search ranking update',
    ],
    "Analytics": [
        'site:support.google.com/analytics/answer/9164320 Google Analytics release notes',
        'site:blog.google/products/marketingplatform/analytics/ GA4 measurement update',
        'site:support.google.com/tagmanager/answer/4620708 tag manager update',
    ],
    "AI & Agents": [
        'site:openai.com/news/ AI agent OR model OR business',
        'site:anthropic.com/news Claude agent OR model OR tools',
        'site:blog.google/technology/ai/ AI agents OR Gemini',
        'site:ai.meta.com/blog/ AI model OR agent',
        'site:blogs.microsoft.com/ai/ Copilot agents',
        'site:modelcontextprotocol.io MCP release OR specification',
        'site:github.blog/changelog/ Copilot agent OR AI',
    ],
    "Creative AI & Design": [
        'site:openai.com/index/ image OR video generation',
        'site:blog.google/technology/google-labs/ video OR image generation',
        'AI creative advertising image video design tool launch',
    ],
    "MarTech & Automation": [
        'site:hubspot.com/new AI marketing automation',
        'site:salesforce.com/releases/ marketing AI agent',
        'site:developers.facebook.com/docs/whatsapp/ WhatsApp Business Platform update',
        'marketing automation AI MCP API update',
    ],
    "Ecommerce": [
        'site:advertising.amazon.com/resources/whats-new ecommerce advertising AI',
        'site:shopify.com/editions AI commerce shopping',
        'site:shopify.dev/changelog/ commerce API update',
        'agentic commerce retail AI announcement',
    ],
}

# Wider industry discovery is deliberately a second pass.
DISCOVERY_QUERIES = {
    "Google Ads": ['Google Ads update announcement AI Max Demand Gen budget allocation', 'Google Ads channel prioritization budget allocation measurement'],
    "Microsoft Ads": ['Microsoft Advertising update announcement AI advertising'],
    "Meta Ads": ['Meta Ads update announcement advertising AI'],
    "Amazon Ads": ['Amazon Ads update announcement retail media AI'],
    "TikTok Ads": ['TikTok Ads update announcement AI advertising'],
    "LinkedIn Ads": ['LinkedIn Ads product update B2B advertising AI'],
    "Search & SEO": ['AI search SEO update Google Bing search visibility'],
    "Analytics": ['marketing analytics attribution conversion measurement update'],
    "AI & Agents": ['AI agent marketing advertising business APIs MCP', 'OpenAI Anthropic Google AI Meta AI Microsoft AI launch'],
    "Creative AI & Design": ['AI creative advertising image video design update', 'generative video ads creative AI launch'],
    "MarTech & Automation": ['marketing automation AI MCP API update CRM martech agent'],
    "Ecommerce": ['ecommerce AI agents shopping advertising update', 'agentic commerce retail AI announcement'],
}

# Extra searches that only feed the 30-day archive, one per ad platform.
ARCHIVE_QUERIES = {
    "Google Ads": '"Google Ads" when:30d',
    "Microsoft Ads": '"Microsoft Advertising" when:30d',
    "Meta Ads": 'Meta ads advertisers when:30d',
    "Amazon Ads": '"Amazon Ads" when:30d',
    "TikTok Ads": 'TikTok ads advertisers when:30d',
    "LinkedIn Ads": '"LinkedIn ads" when:30d',
}

# Publishers' own feeds supply direct article links, descriptions and photos, which Google News does not.
# Only add feeds that the publisher's robots.txt allows automated readers to fetch.
PUBLISHER_FEEDS = {
    "PPC Land": "https://ppc.land/rss/",
    "Search Engine Journal": "https://www.searchenginejournal.com/feed/",
    "Social Media Today": "https://www.socialmediatoday.com/feeds/news/",
    "MarTech": "https://martech.org/feed/",
    "Digiday": "https://digiday.com/feed/",
    "AdExchanger": "https://www.adexchanger.com/feed/",
    "blog.google": "https://blog.google/products/ads-commerce/rss/",
    "Meta Newsroom": "https://about.fb.com/news/feed/",
    "OpenAI": "https://openai.com/news/rss.xml",
}
# These cover far more than marketing, so they only add details to stories found by the searches.
DETAIL_ONLY_FEEDS = {"Meta Newsroom", "OpenAI"}
DESCRIPTION_LIMIT = 220

def clean_url(value):
    value = html.unescape((value or "").strip())
    if not re.match(r"^https?://", value):
        return ""
    return value

def parse_date(value):
    if not value:
        return None
    try:
        from email.utils import parsedate_to_datetime
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None

def google_news_feed(query):
    rss = "https://news.google.com/rss/search?q=" + quote_plus(query) + "&hl=en-US&gl=US&ceid=US:en"
    request = Request(rss, headers={"User-Agent": "Mozilla/5.0 (AI-Marketing-Daily/1.0)"})
    with urlopen(request, timeout=20, context=ssl.create_default_context()) as response:
        return response.read()

def fetch_feed_items(query):
    """Return raw stories from the archive window. Fresh ones are kept even past the per-query limit."""
    try:
        root = ET.fromstring(google_news_feed(query))
    except Exception:
        return []
    items = []
    for node in root.findall(".//item"):
        title = html.unescape((node.findtext("title") or "").strip())
        url = clean_url(node.findtext("link"))
        published = parse_date(node.findtext("pubDate") or "")
        if not title or not url or not published or published < ARCHIVE_WINDOW:
            continue
        if len(items) >= ARCHIVE_PER_QUERY and published < WINDOW:
            continue
        items.append({
            "title": title,
            "url": url,
            "source": (node.findtext("source") or "News").strip(),
            "date": published.astimezone(IST).strftime("%Y-%m-%d"),
        })
    return items

def plain_text(value):
    # Some feeds escape their HTML twice.
    text = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(value or "")))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()

def short_description(value, title):
    """A short excerpt of the publisher's own description, or "" when it adds nothing to the headline."""
    text = re.sub(r"\s*The post .{0,300} appeared first on .*$", "", plain_text(value))
    text = re.sub(r"\s*(\[?(…|\.\.\.)\]?|\(?(Read|Continue reading)( the full| more)?\b.{0,60})\s*$", "…", text).strip()
    if len(text) < 40 or archive_key(text) == archive_key(title):
        return ""
    if len(text) <= DESCRIPTION_LIMIT:
        return text
    head = text[:DESCRIPTION_LIMIT]
    sentence = re.match(r"(.{80,}[.!?])\s", head)
    return sentence.group(1) if sentence else head.rsplit(" ", 1)[0].rstrip(" ,;:–—-") + "…"

def without_tracking(url):
    parts = urlsplit(clean_url(url))
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not k.lower().startswith("utm_")]
    return urlunsplit(parts._replace(query=urlencode(query)))

def feed_image(node):
    media = "{http://search.yahoo.com/mrss/}"
    for tag in (media + "content", media + "thumbnail", "enclosure"):
        for found in node.iter(tag):
            kind = found.get("medium") or found.get("type") or "image"
            if kind.startswith("image") and (found.get("url") or "").startswith("https://"):
                return found.get("url")
    text = " ".join(node.findtext(tag) or "" for tag in ("description", "{http://purl.org/rss/1.0/modules/content/}encoded"))
    match = re.search(r"""<img[^>]+src=["'](https://[^"']+)["']""", html.unescape(text))
    return html.unescape(match.group(1)) if match else ""

def read_publisher_feed(url):
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; Adzette/1.0; +https://adzette.vercel.app)"})
    with urlopen(request, timeout=20, context=ssl.create_default_context()) as response:
        return response.read(5_000_000)

def fetch_publisher_items(feed):
    source, feed_url = feed
    try:
        root = ET.fromstring(read_publisher_feed(feed_url))
    except Exception as error:
        print(f"[publisher feed] {source}: unavailable ({type(error).__name__})")
        return []
    items = []
    for node in root.findall(".//item"):
        title = without_byline(plain_text(node.findtext("title")))
        url = without_tracking(node.findtext("link"))
        published = parse_date(node.findtext("pubDate") or "")
        if not title or not url or not published or published < ARCHIVE_WINDOW:
            continue
        items.append({
            "title": title,
            "url": url,
            "source": source,
            "date": published.astimezone(IST).strftime("%Y-%m-%d"),
            "description": short_description(node.findtext("description"), title),
            "image": feed_image(node),
        })
    print(f"[publisher feed] {source}: {len(items)} items")
    return items

# Publisher names, as Google News reports them, that belong to the platforms themselves.
OFFICIAL_PUBLISHERS = {
    "google", "google help", "blog.google", "google blog", "google for developers", "the keyword",
    "google ads developer blog", "microsoft", "microsoft advertising", "microsoft learn", "bing blogs",
    "the official microsoft blog", "facebook", "meta", "about.fb.com", "meta for developers",
    "meta for business", "meta newsroom", "meta ai", "ai at meta", "amazon ads", "tiktok",
    "tiktok for business", "tiktok ads", "linkedin", "openai", "anthropic", "model context protocol",
    "github", "the github blog", "hubspot", "salesforce", "shopify",
}
PLATFORM_TERMS = {
    "Google Ads": r"google|youtube|demand gen|performance max|dv360",
    "Microsoft Ads": r"microsoft|bing|copilot",
    "Meta Ads": r"meta|facebook|instagram|whatsapp",
    "Amazon Ads": r"amazon",
    "TikTok Ads": r"tiktok",
    "LinkedIn Ads": r"linkedin",
}
# Reference pages, forum threads and listicles that are indexed as news but are not updates.
ARCHIVE_NOISE = re.compile(
    r"\b(class|interface|enum)$|: page \d+$|google ads community|\bblog$|^google ads help$|^who's suing ai|^(the )?(top )?\d+ best\b|\balternatives\b"
    r"|marketing api v(\d|1\d|2[0-3])\b|\(20\d\d\)$|- google ads us$|^how much do\b",
    re.I,
)

# Anyone can post here, so only results from the platform's own searches count.
SOCIAL_PUBLISHERS = {"facebook": "Meta Ads", "linkedin": "LinkedIn Ads"}

def is_archive_noise(category, title, source):
    publisher = source.lower()
    if ARCHIVE_NOISE.search(title):
        return True
    if SOCIAL_PUBLISHERS.get(publisher, category) != category:
        return True
    # Protocol reference pages have one- or two-word titles; month indexes are bare dates.
    # PPC Land publishes glossary entries in the same feed as its news.
    if publisher == "ppc land" and len(title.split()) < 6:
        return True
    if publisher == "model context protocol" and len(title.split()) < 3:
        return True
    if re.fullmatch(r"[\d/\s-]+", title):
        return True
    # Help-centre forum threads are phrased as questions or requests.
    if publisher == "google help" and re.search(r"\?$|^(plz|please)\b", title, re.I):
        return True
    # Some publishers put the original date in the headline when old stories are re-indexed.
    stamp = re.search(r"\b(\d{2})/(\d{2})/(\d{4})$", title)
    return bool(stamp) and "-".join(stamp.group(3, 1, 2)) < ARCHIVE_WINDOW.strftime("%Y-%m-%d")

def archive_platform(category, title, source):
    """Return the platform a story really concerns, or "" when it does not fit an ad platform."""
    def mentions(name, text):
        return re.search(r"\b(?:" + PLATFORM_TERMS[name] + r")\b", text, re.I)
    if category not in PLATFORM_TERMS:
        # Ad news about exactly one platform belongs with that platform.
        named = [name for name in PLATFORM_TERMS if mentions(name, title)]
        if len(named) == 1 and re.search(r"\bads?\b|\badvertis", title, re.I):
            return named[0]
        return category
    for text in (title, source):
        for name in [category] + [n for n in PLATFORM_TERMS if n != category]:
            if mentions(name, text):
                return name
    return ""

def is_official(platform, source):
    """On an ad platform's list, only that platform's own publishers count as official."""
    publisher = source.lower()
    if publisher not in OFFICIAL_PUBLISHERS:
        return False
    if platform not in PLATFORM_TERMS:
        return True
    extra = {"Google Ads": r"|the keyword", "Meta Ads": r"|about\.fb\.com"}.get(platform, "")
    return bool(re.search(PLATFORM_TERMS[platform] + extra, publisher))

def without_byline(title):
    """Search Engine Journal's feed ends its headlines with "via @sejournal, @author"."""
    return re.sub(r"\s+via @sejournal\b.*$", "", title)

def archive_key(title):
    return re.sub(r"\W+", " ", title.lower()).strip()

def archive_item(category, raw):
    source = re.sub(r"^https?://(www\.)?|/$", "", raw["source"].strip())
    title = re.sub(r"\s+", " ", raw["title"]).strip()
    # Google News appends " - Publisher"; the publisher is shown separately.
    for suffix in (raw["source"].strip(), source):
        if title.endswith(" - " + suffix):
            title = title[: -len(suffix) - 3].strip()
    if not archive_key(title) or is_archive_noise(category, title, source):
        return None
    platform = archive_platform(category, title, source)
    if not platform:
        return None
    # Microsoft's own feed is mostly cloud and security news, so keep only the advertising part.
    if platform == "Microsoft Ads" and source.lower() == "microsoft" and not re.search(
        r"\b(ads?|advertis\w*|campaigns?|bing|performance max|monetize|geo|clarity)\b", title, re.I
    ):
        return None
    item = {
        "platform": platform,
        "title": title,
        "source": source,
        "official": is_official(platform, source),
        "date": raw["date"],
        "url": raw["url"],
    }
    item.update({key: raw[key] for key in ("description", "image") if raw.get(key)})
    return item

def add_publisher_details(item, raw):
    """Swap a Google News redirect for the publisher's own link, and fill in missing details."""
    if is_google_redirect(item["url"]):
        item["url"] = raw["url"]
    for key in ("description", "image"):
        if raw.get(key) and not item.get(key):
            item[key] = raw[key]

def is_google_redirect(url):
    return urlsplit(url).netloc == "news.google.com"

def load_archive():
    try:
        return json.loads(ARCHIVE_PATH.read_text(encoding="utf-8"))["items"]
    except FileNotFoundError:
        return []

def update_archive(candidates, publisher_items=()):
    """Merge new stories into archive.json and drop anything past the window.

    candidates are (category, raw item) pairs from the searches; publisher_items come from PUBLISHER_FEEDS.
    """
    cutoff = ARCHIVE_WINDOW.astimezone(IST).strftime("%Y-%m-%d")
    merged = {}
    for item in load_archive():
        item["title"] = without_byline(item["title"])
        merged.setdefault(archive_key(item["title"]), item)
    for category, raw in candidates:
        item = archive_item(category, raw)
        if item:
            # Existing entries win so that repeated runs do not rewrite the file.
            merged.setdefault(archive_key(item["title"]), item)
    for raw in publisher_items:
        existing = merged.get(archive_key(raw["title"]))
        if existing:
            add_publisher_details(existing, raw)
        elif raw["source"] not in DETAIL_ONLY_FEEDS:
            category = feed_category(raw["title"])
            item = archive_item(category, raw) if category else None
            if item and fits_section(item):
                merged[archive_key(item["title"])] = item
    recent = sorted((i for i in merged.values() if i["date"] >= cutoff), key=lambda i: i["title"])
    recent.sort(key=lambda i: i["date"], reverse=True)
    items = []
    for category in CATEGORIES:
        items.extend([i for i in recent if i["platform"] == category][:ARCHIVE_PER_PLATFORM])
    ARCHIVE_PATH.write_text(
        json.dumps({"window_days": ARCHIVE_DAYS, "items": items}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    print(f"30-day archive: {len(items)} updates")
    return items

def tokens(text):
    words = re.findall(r"[a-z0-9]{3,}", text.lower())
    stop = {"the","and","for","with","from","that","this","into","will","about","after","over","says","said","new","more","than","its","are","has","have","how","what","why","you","their","they","can"}
    return {w for w in words if w not in stop}

# --- Choosing stories for the Today page -------------------------------------------------
STORIES_PER_SECTION = 3
STORIES_PER_SOURCE = 2
RECENT_DAYS = 14
MIN_QUALITY = 3
DESCRIPTION_BONUS = 3
CROSS_SOURCE_DAYS = 7

# A headline must match its section's topic to appear there.
AD_TOPIC = (r"ads?|advertis\w*|campaigns?|marketing|marketers?|brands?|conversions?|bidding|budgets?|targeting|sponsored"
            r"|demand gen|performance max|ai max|dv360|measurement|merchants?|retail media|commerce media|lead gen\w*|creators?")
SECTION_TOPICS = {
    "Search & SEO": r"search|seo|geo|aeo|bing|rankings?|crawl\w*|index\w*|ai overviews?|ai mode|ai visibility|citations?|serps?",
    "Analytics": r"analytics|attribution|measure\w*|ga4|conversions?|tag manager|incrementality|marketing mix|mmm|tracking",
    "AI & Agents": r"agents?|agentic|mcp|claude|chatgpt|gemini|copilot|muse|codex|gpt\S*|llms?|ai models?|assistants?",
    "Creative AI & Design": r"creatives?|images?|videos?|design\w*|visuals?|avatars?",
    "MarTech & Automation": r"martech|marketing|marketers?|crm|salesforce|hubspot|whatsapp|advertis\w*|dv360|newsletters?|emails?",
    "Ecommerce": r"e-?commerce|commerce|shopping|shoppers?|retail\w*|shopify|merchants?|checkout|sellers?",
}
UPDATE_TERMS = (r"launch\w*|announc\w*|introduc\w*|updat\w*|roll(?:s|ed|ing)? ?out|rollout|adds?|adding|expands?|releas\w*|available|beta"
                r"|tests?|testing|brings?|clarifies|pauses?|will bar|opens?|lets|unveils?|debuts?|now|new|gets?|hands|puts|connects?|ends?|requires?")
TRADE_PRESS = {
    "search engine land", "search engine journal", "search engine roundtable", "ppc land", "martech", "social media today",
    "digiday", "adweek", "ad age", "adexchanger", "marketing brew", "marketing dive", "retail dive", "modern retail",
    "practical ecommerce", "emarketer", "reuters", "techcrunch", "axios", "cnbc", "the verge", "the wall street journal", "wsj",
    "bloomberg", "wersm", "thekeyword.co", "about amazon", "storyboard18",
}
# Share-price commentary is about investors, not marketers.
INVESTOR_PRESS = {"tradingview", "24/7 wall st.", "the motley fool", "seeking alpha", "simply wall st", "zacks", "yahoo finance",
                  "investing.com", "stocktwits", "benzinga", "barron's", "barchart.com", "marketbeat", "tipranks"}
NOT_NEWS = (r"^(how|why|what|when|where|which|who|is|are|can|should|do|does)\b|\?$|\breviews?\b(?!.*insight)|\bvs\.?\b|\btips?\b|\bguide\b"
            r"|\bbest\b|\bcagr\b|\bmarket to reach\b|\btop \d+|\bexplained\b|\bideas\b|\bstrategist|\bhighlights\b|\brecap\b|\byear in review\b|\bappoints\b|\bbrings on\b"
            r"|^\d+ (ways|tips|ideas|signals|reasons|steps|things)\b|\bpredictions?\b|\bresolutions\b|^(about|use|request|set up|manage|create)\b|\bstocks?\b|\bshares\b|\bweek in\b|\bpast week\b|\bnews and views\b")

def has_term(pattern, text):
    return bool(re.search(r"\b(?:" + pattern + r")(?!\w)", text, re.I))

def fits_section(item):
    title = item["title"]
    if item["source"].lower() in INVESTOR_PRESS or is_archive_noise(item["platform"], title, item["source"]):
        return False
    if item["platform"] in PLATFORM_TERMS:
        return has_term(PLATFORM_TERMS[item["platform"]], title + " " + item["source"]) and has_term(AD_TOPIC, title)
    if item["platform"] == "Creative AI & Design" and not has_term(r"ai|generative|muse|sora|veo|firefly|gemini|gpt\S*", title):
        return False
    return has_term(SECTION_TOPICS[item["platform"]], title)

def feed_category(title):
    """Section for a story from a general feed: the platform its ad news concerns, or the first topic it names."""
    def first_match(patterns):
        found = [(match.start(), name) for name, pattern in patterns.items()
                 if (match := re.search(r"\b(?:" + pattern + r")(?!\w)", title, re.I))]
        return min(found)[1] if found else ""
    platform = first_match(PLATFORM_TERMS)
    if platform and has_term(AD_TOPIC, title):
        return platform
    return first_match(SECTION_TOPICS)

def age_days(item):
    return max(0, (NOW_IST.date() - datetime.strptime(item["date"], "%Y-%m-%d").date()).days)

def story_score(item, daily_decay=0.3):
    """Favour recent product updates from the platforms and the trade press over evergreen and opinion pieces."""
    title = item["title"]
    score = 3 if item["official"] or item["source"].lower() in TRADE_PRESS else 0
    score += 3 if has_term(UPDATE_TERMS, title) else 0
    score += 2 if has_term(AD_TOPIC, title) else 0
    score -= 5 if re.search(NOT_NEWS, title, re.I) else 0
    return score - daily_decay * age_days(item)

def story_rank(item, daily_decay=0.3):
    """Sort order among suitable stories: a described story beats a slightly stronger bare headline."""
    return story_score(item, daily_decay) + (DESCRIPTION_BONUS if item.get("description") else 0)

def is_same_story(a, b):
    first, second = tokens(a["title"]), tokens(b["title"])
    return len(first & second) >= 0.5 * max(1, min(len(first), len(second)))

def select_stories(archive):
    """Pick each section's stories: the best of the past two weeks, or the single best of the past month."""
    chosen = {category: [] for category in CATEGORIES}
    used = []
    for category in CATEGORIES:
        pool = [i for i in archive if i["platform"] == category and fits_section(i)]
        pool.sort(key=lambda i: (story_rank(i), i["date"], i["title"]), reverse=True)
        # Evergreen or opinion pieces only appear when a section has nothing better.
        recent = [i for i in pool if age_days(i) <= RECENT_DAYS and story_score(i, 0) >= MIN_QUALITY]
        # When news is quiet, quality matters more than a few days' difference in age.
        fallback = sorted(pool, key=lambda i: story_rank(i, 0.1), reverse=True)
        candidates = recent or fallback
        for item in candidates:
            section = chosen[category]
            if not item.get("description"):
                # Another publisher may have covered the same news and supplied a description.
                item = next((i for i in candidates if i.get("description") and is_same_story(i, item)), item)
            if any(is_same_story(item, other) for other in used):
                continue
            if sum(other["source"] == item["source"] for other in section) >= STORIES_PER_SOURCE:
                continue
            section.append(item)
            used.append(item)
            if len(section) >= (STORIES_PER_SECTION if recent else 1):
                break
    return chosen

def display_date(item):
    return datetime.strptime(item["date"], "%Y-%m-%d").strftime("%-d %b %Y")

def make_story(item):
    story = {
        "title": item["title"],
        "summary": item.get("description", ""),
        "source": item["source"],
        "when": display_date(item),
        "url": item["url"],
        "image": item.get("image", ""),
    }
    if age_days(item) > 1:
        story["status"] = "Earlier update"
    return story

def build_cross_source_summary(items):
    """Group recent stories that different publishers ran about the same development."""
    recent = [i for i in items if age_days(i) <= CROSS_SOURCE_DAYS and fits_section(i)]
    clusters = []
    for item in recent:
        words = tokens(item["title"])
        for cluster in clusters:
            # Compared with the first story only, so that a cluster cannot drift between topics.
            shared = words & cluster["words"]
            if len(shared) >= 4 and len(shared) >= 0.5 * min(len(words), len(cluster["words"])):
                if item["source"] not in {other["source"] for other in cluster["items"]}:
                    cluster["items"].append(item)
                break
        else:
            clusters.append({"words": words, "items": [item]})
    topics = [{
        "topic": cluster["items"][0]["title"],
        "status": "Cross-source coverage",
        "common_context": f"{len(cluster['items'])} publishers covered this development.",
        "unique_points": [
            {"source": i["source"], "when": display_date(i), "point": i["title"], "url": i["url"]}
            for i in cluster["items"][:4]
        ],
        "bottom_line": "Compare the sources before acting, because each may report different details.",
    } for cluster in clusters if len(cluster["items"]) > 1]
    return {
        "title": "Summary — What’s Actually New",
        "intro": "Developments from the past week that more than one publisher covered.",
        "topics": topics[:6],
    }

def fetch_og_image(url):
    try:
        request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; AI-Marketing-Daily/1.0)"})
        with urlopen(request, timeout=6, context=ssl.create_default_context()) as response:
            if "text/html" not in response.headers.get("content-type", ""):
                return ""
            raw = response.read(500000).decode("utf-8", errors="ignore")
        patterns = [
            r"""<meta[^>]+property=["'](?:og:image|og:image:url)["'][^>]+content=["']([^"']+)["']""",
            r"""<meta[^>]+content=["']([^"']+)["'][^>]+property=["'](?:og:image|og:image:url)["']""",
            r"""<meta[^>]+name=["'](?:twitter:image|twitter:image:src)["'][^>]+content=["']([^"']+)["']""",
            r"""<meta[^>]+content=["']([^"']+)["'][^>]+name=["'](?:twitter:image|twitter:image:src)["']""",
        ]
        for pattern in patterns:
            match = re.search(pattern, raw, flags=re.I)
            if match:
                image = urljoin(url, html.unescape(match.group(1).strip()))
                if re.match(r"^https?://", image):
                    return image
    except Exception:
        pass
    return ""

def add_images(payload):
    """Look up a photo on the article page when the feed had none. Google News links lead to no article page."""
    try:
        previous = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        known = {s["url"]: s.get("image") for section in previous["sections"] for s in section["stories"]}
    except (OSError, ValueError, KeyError):
        known = {}
    stories = [story for section in payload["sections"] for story in section["stories"]]
    missing = [s for s in stories if not s["image"] and not is_google_redirect(s["url"])]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for story, image in zip(missing, pool.map(lambda s: known.get(s["url"]) or fetch_og_image(s["url"]), missing)):
            story["image"] = image
    payload["lead"]["image"] = next((s["image"] for s in stories if s["url"] == payload["lead"]["url"]), "")
    return payload

def validate(payload):
    if len(payload.get("sections", [])) != len(CATEGORIES):
        raise ValueError(f"Expected exactly {len(CATEGORIES)} sections")
    names = [s.get("name") for s in payload["sections"]]
    if names != CATEGORIES:
        raise ValueError(f"Unexpected section order: {names}")
    stories = [story for section in payload["sections"] for story in section["stories"]]
    if not stories:
        raise ValueError("No current stories were found")
    for story in stories:
        story["url"] = clean_url(story["url"])
        if not story["url"]:
            raise ValueError(f"Invalid source URL for: {story.get('title')}")
    payload["lead"]["url"] = clean_url(payload["lead"]["url"])
    if not payload["lead"]["url"]:
        raise ValueError("Invalid lead source URL")
    return payload

def run_research_query(task):
    category, query, method = task
    return category, query, method, fetch_feed_items(query)

def main():
    candidates = []
    audit = []
    tasks = []
    for category, queries in OFFICIAL_SOURCE_QUERIES.items():
        tasks.extend((category, query, "official-domain Google News RSS discovery") for query in queries)
    for category, queries in DISCOVERY_QUERIES.items():
        tasks.extend((category, query, "broader Google News RSS discovery") for query in queries)
    tasks.extend((category, query, "30-day archive") for category, query in ARCHIVE_QUERIES.items())

    # Run bounded parallel searches so the frequent refresh schedule is practical.
    with ThreadPoolExecutor(max_workers=8) as pool:
        for category, query, method, items in pool.map(run_research_query, tasks):
            candidates.extend((category, raw) for raw in items)
            audit.append((category, query, method, len(items)))
        publisher_items = [item for items in pool.map(fetch_publisher_items, PUBLISHER_FEEDS.items()) for item in items]

    # The archive survives failed searches, so the edition can always be rebuilt from it.
    archive = update_archive(candidates, publisher_items)
    selected = select_stories(archive)
    ranked = sorted(
        (item for items in selected.values() for item in items),
        key=lambda i: (story_rank(i), i["date"], i["title"]), reverse=True,
    )
    if not ranked:
        print("No suitable stories found. Preserving the existing edition.")
        return

    lead_item = ranked[0]
    lead = make_story(lead_item)
    payload = {
        "date": NOW_IST.strftime("%-d %B %Y"),
        "lead": {
            "title": lead["title"],
            "deck": lead["summary"] or f"Reported by {lead['source']} on {lead['when']}.",
            "url": lead["url"],
            "source": lead["source"],
            "when": lead["when"],
        },
        "note": "Each section shows the strongest updates from the past two weeks, or the best one from the past month when news was quiet. Search indexing can delay or miss very recent announcements, so coverage is not exhaustive.",
        "ticker": [item["title"] for item in ranked[:8]],
        "sections": [
            {"name": category, "stories": [make_story(item) for item in selected[category]]}
            for category in CATEGORIES
        ],
        "summary": build_cross_source_summary(archive),
        "engine": {
            "model": "none",
            "research": "official-domain and broader Google News RSS searches, plus publishers' own feeds",
            "window": f"best of the past {RECENT_DAYS} days per section, falling back to {ARCHIVE_DAYS} days",
            "refresh_target": "every 5 minutes; scheduled runs and search indexing may be delayed",
            "api_credits_required": False,
        },
    }

    payload = validate(payload)
    payload = add_images(payload)
    DATA_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Published {len(ranked)} stories for {payload['date']} without an AI API dependency")
    found = sum(1 for entry in audit if entry[3])
    print(f"Coverage audit: {found}/{len(audit)} queries returned candidates.")
    for category, query, method, count in audit:
        print(f"[{method}] {category}: {query} (candidates={count})")
    print("Audit caveat: zero results can mean no indexed story or a search failure; it does not prove there was no announcement.")

if __name__ == "__main__":
    main()
