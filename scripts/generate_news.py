import json
import re
import html
import ssl
from urllib.parse import urljoin, quote_plus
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
    return {
        "platform": platform,
        "title": title,
        "source": source,
        "official": is_official(platform, source),
        "date": raw["date"],
        "url": raw["url"],
    }

def load_archive():
    try:
        return json.loads(ARCHIVE_PATH.read_text(encoding="utf-8"))["items"]
    except FileNotFoundError:
        return []

def update_archive(candidates):
    """Merge (category, raw item) pairs into archive.json and drop anything past the window."""
    cutoff = ARCHIVE_WINDOW.astimezone(IST).strftime("%Y-%m-%d")
    merged = {archive_key(item["title"]): item for item in load_archive()}
    for category, raw in candidates:
        item = archive_item(category, raw)
        if item:
            # Existing entries win so that repeated runs do not rewrite the file.
            merged.setdefault(archive_key(item["title"]), item)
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
            r"|^(about|use|request|set up|manage|create)\b|\bstocks?\b|\bshares\b|\bweek in\b|\bpast week\b|\bnews and views\b")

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

def is_same_story(a, b):
    first, second = tokens(a["title"]), tokens(b["title"])
    return len(first & second) >= 0.5 * max(1, min(len(first), len(second)))

def select_stories(archive):
    """Pick each section's stories: the best of the past two weeks, or the single best of the past month."""
    chosen = {category: [] for category in CATEGORIES}
    used = []
    for category in CATEGORIES:
        pool = [i for i in archive if i["platform"] == category and fits_section(i)]
        pool.sort(key=lambda i: (story_score(i), i["date"], i["title"]), reverse=True)
        # Evergreen or opinion pieces only appear when a section has nothing better.
        recent = [i for i in pool if age_days(i) <= RECENT_DAYS and story_score(i, 0) >= MIN_QUALITY]
        # When news is quiet, quality matters more than a few days' difference in age.
        fallback = sorted(pool, key=lambda i: story_score(i, 0.1), reverse=True)
        for item in recent or fallback:
            section = chosen[category]
            if any(is_same_story(item, other) for other in used):
                continue
            if sum(other["source"] == item["source"] for other in section) >= STORIES_PER_SOURCE:
                continue
            section.append(item)
            used.append(item)
            if len(section) >= (STORIES_PER_SECTION if recent else 1):
                break
    return chosen

def marketing_impact(category):
    if category in ("Google Ads", "Microsoft Ads", "Meta Ads", "TikTok Ads"):
        return "For marketers, the practical impact is how this changes campaign setup, automation, measurement, creative control or optimization workflows."
    if category == "Search & SEO":
        return "For search teams, the key implication is how this changes visibility, query behavior, content strategy, or measurement in AI-driven search."
    if category == "Analytics":
        return "For performance teams, the important question is how this changes attribution, conversion quality, reporting or optimization signals."
    if category == "Ecommerce":
        return "For ecommerce teams, this can affect discovery, product feeds, agentic shopping, conversion paths or advertising efficiency."
    return "For marketers, the useful angle is whether this creates a practical new capability, workflow, integration or automation opportunity."

def display_date(item):
    return datetime.strptime(item["date"], "%Y-%m-%d").strftime("%-d %b %Y")

def make_story(item, category):
    summary = item["title"]
    if not summary.endswith((".", "!", "?")):
        summary += "."
    story = {
        "title": item["title"],
        "summary": (summary + " " + marketing_impact(category))[:900],
        "source": item["source"],
        "when": display_date(item),
        "url": item["url"],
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

def fetch_relevant_image(title, source=""):
    try:
        query = f"{title} {source}".strip()
        api = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search"
               f"&gsrsearch={quote_plus(query)}&gsrnamespace=6&gsrlimit=5"
               "&prop=imageinfo&iiprop=url&iiurlwidth=1200&format=json&origin=*")
        request = Request(api, headers={"User-Agent": "AI-Marketing-Daily/1.0"})
        with urlopen(request, timeout=12, context=ssl.create_default_context()) as response:
            data = json.loads(response.read(1000000).decode("utf-8", errors="ignore"))
        for page in data.get("query", {}).get("pages", {}).values():
            info = (page.get("imageinfo") or [{}])[0]
            image = info.get("thumburl") or info.get("url")
            if image and re.match(r"^https?://", image):
                return image
    except Exception:
        pass
    return ""

def add_images(payload):
    # Keep frequent refreshes fast: fetch article artwork for the lead and top story per section.
    # The frontend already has a graceful generated fallback for stories without an image.
    items = [payload["lead"]]
    for section in payload["sections"]:
        stories = section.get("stories", [])
        for idx, story in enumerate(stories):
            story["image"] = ""
            if idx == 0:
                items.append(story)
    cache = {}
    for item in items:
        url = clean_url(item.get("url"))
        if url not in cache:
            cache[url] = fetch_og_image(url) if url else ""
        item["image"] = cache[url]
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

    # The archive survives failed searches, so the edition can always be rebuilt from it.
    archive = update_archive(candidates)
    selected = select_stories(archive)
    ranked = sorted(
        (item for items in selected.values() for item in items),
        key=lambda i: (story_score(i), i["date"], i["title"]), reverse=True,
    )
    if not ranked:
        print("No suitable stories found. Preserving the existing edition.")
        return

    lead_item = ranked[0]
    lead = make_story(lead_item, lead_item["platform"])
    payload = {
        "date": NOW_IST.strftime("%-d %B %Y"),
        "lead": {
            "title": lead["title"],
            "deck": lead["summary"],
            "url": lead["url"],
            "source": lead["source"],
            "when": lead["when"],
        },
        "note": "Each section shows the strongest updates from the past two weeks, or the best one from the past month when news was quiet. Search indexing can delay or miss very recent announcements, so coverage is not exhaustive.",
        "ticker": [item["title"] for item in ranked[:8]],
        "sections": [
            {"name": category, "stories": [make_story(item, category) for item in selected[category]]}
            for category in CATEGORIES
        ],
        "summary": build_cross_source_summary(archive),
        "engine": {
            "model": "none",
            "research": "official-domain Google News RSS searches first, then broader news discovery and source-page metadata",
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
