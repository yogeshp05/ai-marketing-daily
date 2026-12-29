import json
import re
import html
import ssl
from urllib.parse import urljoin, quote_plus
from urllib.request import Request, urlopen
from urllib.parse import urlparse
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

TRUSTED_DOMAINS = (
    "blog.google", "support.google.com", "developers.google.com",
    "about.ads.microsoft.com", "learn.microsoft.com", "business.linkedin.com", "linkedin.com",
    "about.fb.com", "facebook.com", "developers.facebook.com", "ads.tiktok.com", "advertising.amazon.com",
    "ads-developers.googleblog.com", "blog.google", "developers.google.com", "support.google.com",
    "hubspot.com", "salesforce.com", "shopify.com", "shopify.dev", "modelcontextprotocol.io", "github.blog",
    "openai.com", "anthropic.com", "perplexity.ai",
    "reuters.com", "techcrunch.com", "axios.com", "wsj.com",
    "searchengineland.com", "searchenginejournal.com", "martech.org",
)

def clean_url(value):
    value = html.unescape((value or "").strip())
    if not re.match(r"^https?://", value):
        return ""
    return value

def source_name(url, fallback="News"):
    host = urlparse(url).netloc.lower().replace("www.", "")
    mapping = {
        "blog.google": "Google",
        "support.google.com": "Google",
        "developers.google.com": "Google",
        "about.ads.microsoft.com": "Microsoft Advertising",
        "learn.microsoft.com": "Microsoft / Platform Documentation",
        "business.linkedin.com": "LinkedIn Marketing Solutions",
        "linkedin.com": "LinkedIn",
        "ads-developers.googleblog.com": "Google Ads Developer Blog",
        "facebook.com": "Meta for Business",
        "developers.facebook.com": "Meta for Developers",
        "hubspot.com": "HubSpot",
        "salesforce.com": "Salesforce",
        "shopify.com": "Shopify",
        "shopify.dev": "Shopify Developers",
        "modelcontextprotocol.io": "Model Context Protocol",
        "github.blog": "GitHub",
        "about.fb.com": "Meta",
        "ads.tiktok.com": "TikTok",
        "advertising.amazon.com": "Amazon Ads",
        "openai.com": "OpenAI",
        "anthropic.com": "Anthropic",
        "reuters.com": "Reuters",
        "techcrunch.com": "TechCrunch",
        "axios.com": "Axios",
        "wsj.com": "The Wall Street Journal",
        "searchengineland.com": "Search Engine Land",
        "searchenginejournal.com": "Search Engine Journal",
        "martech.org": "MarTech",
    }
    return mapping.get(host, host.split(".")[0].title() if host else fallback)

def resolve_url(url):
    url = clean_url(url)
    if not url:
        return ""
    try:
        request = Request(url, headers={"User-Agent": "Mozilla/5.0 (AI-Marketing-Daily/1.0)"})
        with urlopen(request, timeout=12, context=ssl.create_default_context()) as response:
            return response.geturl()
    except Exception:
        return url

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
    """Return (fresh, month): stories for today's edition and for the 30-day archive."""
    try:
        root = ET.fromstring(google_news_feed(query))
    except Exception:
        return [], []
    items = []
    month = []
    for node in root.findall(".//item"):
        title = html.unescape((node.findtext("title") or "").strip())
        raw_link = (node.findtext("link") or "").strip()
        description = html.unescape(re.sub(r"<[^>]+>", " ", node.findtext("description") or "")).strip()
        published = parse_date(node.findtext("pubDate") or "")
        if not title or not raw_link or not published or published < ARCHIVE_WINDOW:
            continue
        if len(month) < ARCHIVE_PER_QUERY and clean_url(raw_link):
            month.append({
                "title": title,
                "url": clean_url(raw_link),
                "source": (node.findtext("source") or "News").strip(),
                "date": published.astimezone(IST).strftime("%Y-%m-%d"),
            })
        if published < WINDOW or len(items) >= 5:
            continue
        link = resolve_url(raw_link)
        if not link:
            continue
        source = source_name(link)
        if source == "News":
            source_node = node.find("source")
            source = (source_node.text or "News").strip() if source_node is not None else "News"
        items.append({
            "title": re.sub(r"\s+", " ", title),
            "description": re.sub(r"\s+", " ", description),
            "url": link,
            "source": source,
            "published": published,
        })
    return items, month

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
    r"|\(20\d\d\)$|- google ads us$|^how much do\b",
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

def tokens(text):
    words = re.findall(r"[a-z0-9]{3,}", text.lower())
    stop = {"the","and","for","with","from","that","this","into","will","about","after","over","says","said","new","more","than","its","are","has","have","how","what","why","you","their","they","can"}
    return {w for w in words if w not in stop}

def relevance(item):
    text = (item["title"] + " " + item["description"]).lower()
    score = 0
    for term in ["launch","announc","update","rollout","available","introduc","api","agent","ai","ads","advertis","search","marketing","automation","mcp"]:
        if term in text:
            score += 2
    if any(domain in item["url"] for domain in TRUSTED_DOMAINS):
        score += 5
    return score

def dedupe(items):
    chosen = {}
    for item in sorted(items, key=lambda x: (relevance(x), x["published"]), reverse=True):
        key = re.sub(r"[^a-z0-9]+", " ", item["title"].lower()).strip()
        key = " ".join(key.split()[:14])
        if key not in chosen:
            chosen[key] = item
    return list(chosen.values())

def compact_description(text):
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return "A recent development relevant to digital and performance marketing."
    parts = re.split(r"(?<=[.!?])\s+", text)
    useful = [p.strip() for p in parts if len(p.strip()) > 35]
    return " ".join(useful[:2])[:420]

def marketing_impact(category, title, description):
    text = (title + " " + description).lower()
    if category in ("Google Ads", "Microsoft Ads", "Meta Ads", "TikTok Ads"):
        return "For marketers, the practical impact is how this changes campaign setup, automation, measurement, creative control or optimization workflows."
    if category == "Search & SEO":
        return "For search teams, the key implication is how this changes visibility, query behavior, content strategy, or measurement in AI-driven search."
    if category == "Analytics":
        return "For performance teams, the important question is how this changes attribution, conversion quality, reporting or optimization signals."
    if category == "Ecommerce":
        return "For ecommerce teams, this can affect discovery, product feeds, agentic shopping, conversion paths or advertising efficiency."
    return "For marketers, the useful angle is whether this creates a practical new capability, workflow, integration or automation opportunity."

def make_story(item, category):
    desc = compact_description(item["description"])
    summary = desc
    impact = marketing_impact(category, item["title"], desc)
    if not summary.endswith((".", "!", "?")):
        summary += "."
    summary += " " + impact
    return {
        "title": item["title"],
        "summary": summary[:900],
        "source": item["source"],
        "when": item["published"].astimezone(IST).strftime("%-d %b %Y"),
        "url": item["url"],
        "published_dt": item["published"],
    }

def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 35]

def build_cross_source_summary(all_items):
    clusters = []
    for item in all_items:
        title_tokens = tokens(item["title"])
        best = None
        best_score = 0
        for cluster in clusters:
            score = len(title_tokens & cluster["tokens"])
            if score >= 2 and score > best_score:
                best = cluster
                best_score = score
        if best:
            best["items"].append(item)
            best["tokens"] |= title_tokens
        else:
            clusters.append({"tokens": set(title_tokens), "items": [item]})

    topics = []
    for cluster in clusters:
        if len(cluster["items"]) < 2:
            continue
        cluster_items = sorted(cluster["items"], key=lambda x: x["published"], reverse=True)
        topic = cluster_items[0]["title"]
        common = cluster_items[0]["description"] or cluster_items[0]["title"]
        unique_points = []
        corpus = [tokens(x["title"] + " " + x["description"]) for x in cluster_items]
        for idx, item in enumerate(cluster_items[:4]):
            sentences = split_sentences(item["description"]) or [item["title"]]
            best_sentence = sentences[0]
            best_unique = -1
            for sentence in sentences:
                st = tokens(sentence)
                overlap = max([len(st & other) for j, other in enumerate(corpus) if j != idx] or [0])
                score = len(st) - overlap
                if score > best_unique:
                    best_unique = score
                    best_sentence = sentence
            unique_points.append({
                "source": item["source"],
                "when": item["published"].astimezone(IST).strftime("%-d %b %Y"),
                "point": best_sentence[:500],
                "url": item["url"],
            })
        topics.append({
            "topic": topic,
            "status": "Cross-source coverage",
            "common_context": compact_description(common),
            "unique_points": unique_points,
            "bottom_line": "The coverage overlaps on the core development, but the points above are the incremental details surfaced by each source. Treat the source-specific details as the items to verify before acting.",
        })
    return {
        "title": "Summary — What’s Actually New",
        "intro": "Repeated facts are compressed so the edition highlights what each source adds beyond the common story.",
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
    try:
        items, month = fetch_feed_items(query)
    except Exception:
        items, month = [], []
    return category, query, method, items, month

def main():
    # Preserve the latest useful YTD coverage when rolling 36-hour discovery has no story
    # for a platform. Without this fallback, sparse RSS results create blank sections.
    previous_payload = {}
    try:
        previous_payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    except Exception:
        previous_payload = {}
    previous_by_category = {
        section.get("name"): section.get("stories", [])
        for section in previous_payload.get("sections", [])
        if isinstance(section, dict)
    }

    collected = {category: [] for category in CATEGORIES}
    archive_candidates = []
    audit = []
    tasks = []
    for category, queries in OFFICIAL_SOURCE_QUERIES.items():
        tasks.extend((category, query, "official-domain Google News RSS discovery") for query in queries)
    for category, queries in DISCOVERY_QUERIES.items():
        tasks.extend((category, query, "broader Google News RSS discovery") for query in queries)
    tasks.extend((category, query, "30-day archive") for category, query in ARCHIVE_QUERIES.items())

    # Run bounded parallel searches so the frequent refresh schedule is practical.
    with ThreadPoolExecutor(max_workers=8) as pool:
        for category, query, method, items, month in pool.map(run_research_query, tasks):
            archive_candidates.extend((category, raw) for raw in month)
            if method == "30-day archive":
                continue
            collected[category].extend(items)
            audit.append({
                "category": category, "query": query, "method": method,
                "candidate_count": len(items),
                "status": "results_found" if items else "zero_results_or_search_failure",
            })
    # Runs before the early return below so the archive stays current on quiet days too.
    update_archive(archive_candidates)

    for category in CATEGORIES:
        collected[category] = dedupe(collected[category])[:6]

    stories_by_category = {}
    all_items = []
    for category in CATEGORIES:
        stories = [make_story(item, category) for item in collected[category]]
        # Only use dated fallback stories when no verified fresh story was found for
        # this category. Keep the source/date and explicitly label it as YTD coverage.
        if not stories:
            stories = []
            for prior in previous_by_category.get(category, []):
                if not isinstance(prior, dict) or not prior.get("url") or not prior.get("title"):
                    continue
                carried = dict(prior)
                carried["status"] = carried.get("status") or "YTD UPDATE — carried forward because no fresh update was verified"
                carried["when"] = carried.get("when") or "2026 YTD"
                carried["summary"] = (carried.get("summary") or "").strip()
                stories.append(carried)
            stories = stories[:4]
        stories_by_category[category] = stories
        all_items.extend(collected[category])

    all_items = dedupe(all_items)
    all_story_items = [make_story(item, next((c for c in CATEGORIES if item in collected[c]), "AI & Agents")) for item in all_items]

    if not all_story_items:
        # All current feeds can fail temporarily; keep the existing edition rather than
        # publishing a blank or fabricated front page.
        if previous_payload and previous_payload.get("sections"):
            print("No fresh RSS stories found. Preserving the existing edition and its YTD coverage.")
            return
        raise RuntimeError("No recent stories could be retrieved and no previous edition is available")

    lead_story = max(all_story_items, key=lambda x: relevance({
        "title": x["title"], "description": x["summary"], "url": x["url"]
    }))

    payload = {
        "date": NOW_IST.strftime("%-d %B %Y"),
        "lead": {
            "title": lead_story["title"],
            "deck": lead_story["summary"],
            "url": lead_story["url"],
            "source": lead_story["source"],
            "when": lead_story["when"],
        },
        "note": "Rolling news edition refreshed frequently. Official-source searches run first, followed by broader discovery. Search indexing and source availability can delay or omit very recent announcements; this is not a guarantee of instant or exhaustive coverage.",
        "ticker": [x["title"] for x in all_story_items[:8]],
        "sections": [
            {"name": category, "stories": stories_by_category[category][:4]}
            for category in CATEGORIES
        ],
        "summary": build_cross_source_summary(all_items),
        "engine": {
            "model": "none",
            "research": "official-domain Google News RSS searches first, then broader news discovery and source-page metadata",
            "window": "rolling 36 hours; no minimum story age",
            "refresh_target": "every 5 minutes; scheduled runs and search indexing may be delayed",
            "api_credits_required": False,
        },
    }

    # Remove internal datetime objects before serialization.
    for section in payload["sections"]:
        for story in section["stories"]:
            story.pop("published_dt", None)

    payload = validate(payload)
    payload = add_images(payload)
    DATA_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    count = len([x for s in payload["sections"] for x in s["stories"]])
    print(f"Published {count} stories for {payload['date']} without an AI API dependency")
    official_count = sum(1 for x in audit if x["method"] == "official-domain Google News RSS discovery")
    found_count = sum(1 for x in audit if x["candidate_count"] > 0)
    print(f"Coverage audit: {official_count} official-source queries and {len(audit)-official_count} discovery queries; {found_count}/{len(audit)} returned candidates.")
    for item in audit:
        print(f"[{item['status']}] {item['category']}: {item['query']} (candidates={item['candidate_count']})")
    print("Audit caveat: zero results can mean no indexed story or a search failure; it does not prove there was no announcement.")

if __name__ == "__main__":
    main()
