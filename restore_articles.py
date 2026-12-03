#!/usr/bin/env python3
"""Restore real article feeds from articles/ HTML files."""
import html
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

PT = ZoneInfo('America/Los_Angeles')

ROOT = Path(__file__).parent
ARTICLES_DIR = ROOT / 'articles'
SCRIPTS = ROOT / 'scripts'
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
from article_lib import is_source_article, public_article_href, sync_all_articles, write_redirect_map
from seo_lib import extract_article_metadata
from sitemap_lib import write_sitemaps

HUBS = {
    'nba.html': 'nba',
    'wnba.html': 'wnba',
    'nfl.html': 'nfl',
    'ufc.html': 'ufc',
    'boxing.html': 'boxing',
    'soccer.html': 'soccer',
    'mlb.html': 'mlb',
}
HUBS_BY_SPORT = {sport: hub for hub, sport in HUBS.items()}

# Prefer a pinned lead story per hub (relative path under articles/).
# NBA is newest-first, so it is not pinned.
LEAD_ORDER = {
    'wnba': 'articles/wnba/awa-fam-breakout-mercury.html',
    'nfl': 'articles/nfl/chiefs-rams-week-13-preview-dec-3-2026.html',
    'ufc': 'articles/ufc/adesanya-magomedov-riyadh-dec-5.html',
    'boxing': 'articles/boxing/fury-joshua-cardiff-dec-11-preview.html',
    'soccer': 'articles/soccer/barcelona-la-liga-lead-mourinho-real-madrid.html',
    'mlb': 'articles/mlb/mlb-lockout-salary-cap-dec-1-2026.html',
}

# Homepage center spotlight (first featured article).
HOME_SPOTLIGHT = 'articles/nba/seattle-sonics-return-closer-than-ever.html'

# Homepage main column. The right-hand LATEST sidebar is HOME_LATEST_ORDER.
HOME_WNBA_ORDER = [
    'articles/wnba/awa-fam-breakout-mercury.html',
    'articles/wnba/mystics-storm-physicality.html',
    'articles/wnba/awa-fam-storm-debut.html',
]

# Homepage LATEST sidebar seed list. Final render sorts these by publish date
# descending across all sports. Do not shorten slugs (for example, giannis or zion).
HOME_LATEST_ORDER = [
    'articles/nba/seattle-sonics-return-closer-than-ever.html',
    'articles/nfl/chiefs-rams-week-13-preview-dec-3-2026.html',
    'articles/nfl/nfl-week-12-roundup-playoff-picture-dec-1-2026.html',
    'articles/nfl/seahawks-49ers-20-17-week-12-2026.html',
    'articles/nfl/bills-chiefs-13-10-thanksgiving-2026.html',
    'articles/nfl/eagles-cowboys-39-38-thanksgiving-2026.html',
    'articles/nfl/bears-lions-39-35-thanksgiving-2026.html',
    'articles/nfl/seahawks-raiders-21-13-week-10-2026.html',
    'articles/nfl/seahawks-bears-34-17-week-8-2026.html',
    'articles/nfl/seahawks-chiefs-20-3-week-7-2026.html',
    'articles/nfl/seahawks-49ers-32-29-week-5-2026.html',
    'articles/mlb/mlb-lockout-salary-cap-dec-1-2026.html',
    'articles/soccer/barcelona-la-liga-lead-mourinho-real-madrid.html',
    'articles/mlb/padres-offseason-suzuki-king-miller-duran.html',
    'articles/soccer/champions-league-dec-8-9-preview-2026.html',
    'articles/soccer/psg-barcelona-4-2-kvaratskhelia-acl.html',
    'articles/nba/pistons-nuggets-john-collins-112-99.html',
    'articles/nba/thunder-nets-sga-109-101.html',
    'articles/nba/rockets-lakers-sengun-110-105.html',
    'articles/nba/celtics-mavericks-tatum-scheierman-125-101.html',
    'articles/nba/bucks-spurs-rollins-132-125.html',
    'articles/nba/pelicans-kings-zion-williamson-113-105.html',
    'articles/mlb/mariners-jose-caballero-yankees-trade-2026.html',
    'articles/soccer/arsenal-manchester-city-2-2-dec-29-2026.html',
    'articles/soccer/messi-inter-miami-columbus-playoffs-2026.html',
    'articles/mlb/freddy-peralta-orioles-125-million-2026.html',
    'articles/mlb/cubs-rogers-sato-240-million-2026.html',
    'articles/mlb/tarik-skubal-mets-450-million-2026.html',
    'articles/soccer/kansas-city-current-nwsl-championship-2026.html',
    'articles/soccer/seattle-sounders-real-salt-lake-penalties-2026.html',
    'articles/soccer/usmnt-haiti-pochettino-final-game-2-0.html',
    'articles/mlb/yordan-alvarez-al-mvp-2026.html',
    'articles/mlb/pete-crow-armstrong-nl-mvp-2026.html',
    'articles/mlb/misiorowski-schlittler-cy-young-2026.html',
    'articles/nba/lakers-blazers-luka-doncic-124-118.html',
    'articles/nba/blazers-nuggets-denver-118-110.html',
    'articles/mlb/brewers-rays-world-series-game-5-2026.html',
]

HOME_SPORT_RAIL_ORDER = (
    'nba',
    'wnba',
    'nfl',
    'ufc',
    'boxing',
    'mlb',
    'soccer',
)
HOME_SPORT_RAIL_LABELS = {
    'nba': 'NBA',
    'wnba': 'WNBA',
    'nfl': 'NFL',
    'ufc': 'UFC',
    'boxing': 'Boxing',
    'mlb': 'MLB',
    'soccer': 'Soccer',
}
HOME_SPORT_RAIL_LIMIT = 9

INDEX_FEATURED_ORDER = [
    'articles/nba/seattle-sonics-return-closer-than-ever.html',
    'articles/nba/hornets-wizards-coby-white-115-103.html',
    'articles/nba/pistons-nuggets-john-collins-112-99.html',
    'articles/nba/thunder-nets-sga-109-101.html',
    'articles/nba/rockets-lakers-sengun-110-105.html',
    'articles/nba/celtics-mavericks-tatum-scheierman-125-101.html',
    'articles/nba/bucks-spurs-rollins-132-125.html',
    'articles/nba/pelicans-kings-zion-williamson-113-105.html',
    'articles/nba/lakers-blazers-luka-doncic-124-118.html',
    'articles/nba/blazers-nuggets-denver-118-110.html',
    'articles/wnba/awa-fam-breakout-mercury.html',
    'articles/wnba/mystics-storm-physicality.html',
    'articles/wnba/awa-fam-storm-debut.html',
    'articles/nba/curry-under-armour.html',
    'articles/soccer/emma-hayes-shebelieves-roster.html',
    'articles/nba/basketball-sucks-fix.html',
    'articles/nfl/2023-draft-winners-losers.html',
    'articles/boxing/how-to-fix-boxing.html',
]


def parse_article(path: Path) -> dict:
    text = path.read_text(encoding='utf-8')
    rel = path.relative_to(ROOT).as_posix()

    title_m = re.search(r'<h1 class="article-title">(.*?)</h1>', text, re.S)
    tag_m = re.search(r'<span class="article-tag">(.*?)</span>', text, re.S)
    meta_m = re.search(r'<div class="article-meta"[^>]*>(.*?)</div>', text, re.S)
    img_m = re.search(
        r'<figure class="article-hero">.*?<img src="([^"]+)" alt="([^"]*)"',
        text,
        re.S,
    )
    body_m = re.search(r'<div class="article-body">\s*<p>(.*?)</p>', text, re.S)
    deck_m = re.search(r'<p class="article-deck">(.*?)</p>', text, re.S)
    cap_m = re.search(
        r'<figcaption class="article-hero-caption">(.*?)</figcaption>',
        text,
        re.S,
    )

    title = html.unescape(re.sub(r'\s+', ' ', title_m.group(1))).strip() if title_m else path.stem
    tag_raw = html.unescape(tag_m.group(1)).strip() if tag_m else 'News'
    tag_parts = [p.strip() for p in tag_raw.replace('·', '·').split('·')]
    story_tag = tag_parts[0] if tag_parts else 'News'
    league = tag_parts[-1].upper() if len(tag_parts) > 1 else path.parent.name.upper()

    seo_meta = extract_article_metadata(text) or {}
    author = seo_meta.get('author') or 'Matthew Robi'
    date_iso = seo_meta.get('date_published') or ''
    date_label = seo_meta.get('date_display') or ''
    read_time = ''
    if meta_m:
        meta = meta_m.group(1)
        read_m = re.search(r'<span>(\d+\s*min read)</span>', meta)
        if read_m:
            read_time = read_m.group(1)

    hero_src = img_m.group(1) if img_m else ''
    alt = html.unescape(img_m.group(2)).strip() if img_m else title
    photo_credit = (
        html.unescape(re.sub(r'\s+', ' ', cap_m.group(1))).strip() if cap_m else ''
    )
    excerpt_raw = deck_m.group(1) if deck_m else (body_m.group(1) if body_m else '')
    lead_paragraph = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', html.unescape(excerpt_raw))).strip()
    excerpt = lead_paragraph
    if len(excerpt) > 500:
        excerpt = excerpt[:497].rsplit(' ', 1)[0] + '...'

    sport = path.parent.name
    return {
        'rel': rel,
        'href': public_article_href(path),
        'sport': sport,
        'title': title,
        'story_tag': story_tag,
        'league': league,
        'author': author,
        'date_iso': date_iso,
        'date_label': date_label,
        'read_time': read_time,
        'hero_src': hero_src,
        'alt': alt,
        'photo_credit': photo_credit,
        'excerpt': excerpt,
        'lead_paragraph': lead_paragraph,
    }


def resize_wix(url: str, w: int, h: int) -> str:
    if not url:
        return url
    return re.sub(r'/v1/fill/w_\d+,h_\d+', f'/v1/fill/w_{w},h_{h}', url)


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def parse_iso_dt(date_iso: str) -> datetime | None:
    if not date_iso:
        return None
    try:
        normalized = date_iso.replace('Z', '+00:00')
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(PT)
    except ValueError:
        return None


def relative_time_label(date_iso: str, now: datetime | None = None) -> str:
    now = now or datetime.now(PT)
    dt = parse_iso_dt(date_iso)
    if not dt:
        return ''
    delta = now - dt
    if delta.total_seconds() < 0:
        return dt.strftime('%b %d, %Y') + ' PT'
    seconds = int(delta.total_seconds())
    if seconds < 60:
        return 'Just now'
    minutes = seconds // 60
    if minutes < 60:
        suffix = 's' if minutes != 1 else ''
        return f'{minutes} minute{suffix} ago'
    hours = minutes // 60
    if hours < 24:
        suffix = 's' if hours != 1 else ''
        return f'{hours} hour{suffix} ago'
    days = hours // 24
    if days < 7:
        suffix = 's' if days != 1 else ''
        return f'{days} day{suffix} ago'
    return dt.strftime('%b %d, %Y') + ' PT'


def is_live_story(date_iso: str, now: datetime | None = None) -> bool:
    now = now or datetime.now(PT)
    dt = parse_iso_dt(date_iso)
    if not dt:
        return False
    return (now - dt) <= timedelta(hours=12)


def editorial_badge_html(a: dict, now: datetime | None = None) -> str:
    if is_live_story(a.get('date_iso', ''), now):
        return '<span class="editorial-badge editorial-badge--live">LIVE</span>'
    label = esc(a.get('league') or a.get('story_tag') or 'News')
    return f'<span class="editorial-badge">{label}</span>'


def editorial_time_html(a: dict, now: datetime | None = None) -> str:
    date_iso = a.get('date_iso') or ''
    dt = parse_iso_dt(date_iso)
    title = dt.strftime('%b %d, %Y %I:%M %p PT') if dt else ''
    label = relative_time_label(date_iso, now)
    if not label:
        return ''
    dt_attr = esc(date_iso)
    title_attr = esc(title)
    return (
        f'<time class="editorial-time" datetime="{dt_attr}" '
        f'data-published="{dt_attr}" title="{title_attr}">{esc(label)}</time>'
    )


def editorial_left_item_html(a: dict, now: datetime | None = None) -> str:
    return f'''          <li class="editorial-list-item">
            <a href="{esc(a["href"])}" class="editorial-list-link">
              {editorial_badge_html(a, now)}
              <span class="editorial-list-headline">{esc(a["title"])}</span>
              {editorial_time_html(a, now)}
            </a>
          </li>'''


def listing_meta_html(a: dict, now: datetime | None = None) -> str:
    """Deck + byline + Pacific date + read time for listing cards."""
    bits = [
        f'<p class="listing-deck">{esc(a.get("excerpt") or "")}</p>' if a.get('excerpt') else '',
        '<p class="listing-byline">',
        f'<span class="listing-author">{esc(a.get("author") or "Matthew Robi")}</span>',
    ]
    time_html = editorial_absolute_time_html(a) or editorial_time_html(a, now)
    if time_html:
        bits.append('<span class="listing-sep" aria-hidden="true">·</span>')
        bits.append(time_html)
    if a.get('read_time'):
        bits.append('<span class="listing-sep" aria-hidden="true">·</span>')
        bits.append(f'<span class="listing-read">{esc(a["read_time"])}</span>')
    bits.append('</p>')
    return '\n              '.join(part for part in bits if part)


def editorial_sidebar_item_html(a: dict, now: datetime | None = None) -> str:
    return f'''          <li class="editorial-sidebar-item">
            <a href="{esc(a["href"])}" class="editorial-sidebar-link">
              <span class="editorial-sidebar-headline">{esc(a["title"])}</span>
              {listing_meta_html(a, now)}
            </a>
          </li>'''


def editorial_spotlight_html(a: dict, now: datetime | None = None) -> str:
    img = resize_wix(a['hero_src'], 1200, 675)
    kicker_bits = [esc(a['league'])]
    if a.get('story_tag') and a['story_tag'].upper() != a['league']:
        kicker_bits.append(esc(a['story_tag']))
    kicker = ' · '.join(kicker_bits)
    return f'''        <article class="editorial-spotlight">
          <a href="{esc(a["href"])}" class="editorial-spotlight-link">
            <figure class="editorial-spotlight-media">
              <img src="{esc(img)}" alt="{esc(a["alt"])}" loading="lazy" />
            </figure>
            <div class="editorial-spotlight-body">
              <p class="editorial-kicker">{kicker}</p>
              <h3 class="editorial-spotlight-title">{esc(a["title"])}</h3>
              <p class="editorial-spotlight-dek">{esc(a["excerpt"])}</p>
              {editorial_time_html(a, now)}
            </div>
          </a>
        </article>'''


def hub_feed_published_dt(a: dict) -> datetime | None:
    date_iso = a.get('date_iso') or ''
    if not date_iso:
        return None
    if 'T' not in date_iso and re.match(r'^\d{4}-\d{2}-\d{2}$', date_iso):
        day = datetime.fromisoformat(date_iso)
        return day.replace(tzinfo=PT, hour=9, minute=1)
    return parse_iso_dt(date_iso)


def hub_feed_time_html(a: dict) -> str:
    dt = hub_feed_published_dt(a)
    if dt:
        hour = dt.strftime('%I').lstrip('0') or '12'
        minute = dt.strftime('%M')
        ampm = dt.strftime('%p').lower()
        label = f'{dt.strftime("%B")} {dt.day}, {dt.year} at {hour}:{minute} {ampm} PT'
        dt_attr = esc(a.get('date_iso') or '')
        return f'<time class="hub-feed-time" datetime="{dt_attr}">{esc(label)}</time>'
    if a.get('date_label'):
        return f'<time class="hub-feed-time">{esc(a["date_label"])}</time>'
    return ''


def hub_feed_category(a: dict) -> str:
    league = (a.get('league') or a.get('sport') or 'News').upper()
    return f'SPORTS | {league}'


def hub_feed_row_html(a: dict) -> str:
    img = resize_wix(a['hero_src'], 440, 280)
    excerpt = a.get('excerpt') or ''
    if len(excerpt) > 500:
        excerpt = excerpt[:497].rsplit(' ', 1)[0] + '...'
    author = esc(a.get('author') or 'Matthew Robi')
    read_time = esc(a.get('read_time') or '')
    read_html = (
        f'\n              <p class="hub-feed-byline"><span>{author}</span>'
        + (f'<span class="dot" aria-hidden="true"></span><span>{read_time}</span>' if read_time else '')
        + '</p>'
    )
    return f'''        <article class="hub-feed-item">
          <a href="{esc(a["href"])}" class="hub-feed-link">
            <div class="hub-feed-thumb">
              <img src="{esc(img)}" alt="{esc(a["alt"])}" width="440" height="280" loading="lazy" decoding="async" />
            </div>
            <div class="hub-feed-body">
              <p class="hub-feed-category">{esc(hub_feed_category(a))}</p>
              {hub_feed_time_html(a)}
              <h3 class="hub-feed-title">{esc(a["title"])}</h3>
              <p class="hub-feed-excerpt">{esc(excerpt)}</p>{read_html}
            </div>
          </a>
        </article>'''


def lead_html(a: dict) -> str:
    img = resize_wix(a['hero_src'], 960, 540)
    meta_bits = [f'<strong>{esc(a["author"])}</strong>']
    if a['date_label']:
        meta_bits.append(f'<span class="dot"></span><span>{esc(a["date_label"])}</span>')
    if a['read_time']:
        meta_bits.append(f'<span class="dot"></span><span>{esc(a["read_time"])}</span>')
    return f'''      <article class="lead-story">
        <a href="{esc(a["href"])}">
        <div class="lead-story-image">
          <img src="{esc(img)}" alt="{esc(a["alt"])}" />
        </div>
        <div class="lead-story-body">
          <span class="story-tag">{esc(a["story_tag"])}</span>
          <h2>{esc(a["title"])}</h2>
          <p class="subtitle">{esc(a["excerpt"])}</p>
          <div class="author-meta">
            {' '.join(meta_bits)}
          </div>
        </div>
        </a>
      </article>'''


def news_row_html(a: dict) -> str:
    img = resize_wix(a['hero_src'], 280, 210)
    meta = a['story_tag']
    if a['read_time']:
        meta += f' · {a["read_time"]}'
    return f'''        <article class="news-row">
          <a href="{esc(a["href"])}" class="news-row-link">
          <div class="news-row-thumb">
            <img src="{esc(img)}" alt="{esc(a["alt"])}" />
          </div>
          <div class="news-row-body">
            <h3>{esc(a["title"])}</h3>
            <p>{esc(a["excerpt"])}</p>
            <div class="news-row-meta">{esc(meta)}</div>
          </div>
          </a>
        </article>'''


def card_html(a: dict, featured: bool = False) -> str:
    w, h = (900, 506) if featured else (600, 375)
    img = resize_wix(a['hero_src'], w, h)
    cls = 'card card-featured' if featured else 'card'
    meta_bits = [f'<span>{esc(a["league"])}</span>']
    if a['read_time']:
        meta_bits.append(f'<span class="dot"></span><span>{esc(a["read_time"])}</span>')
    if a['date_label']:
        meta_bits.append(f'<span class="dot"></span><span>{esc(a["date_label"])}</span>')
    return f'''      <article class="{cls}">
        <a href="{esc(a["href"])}">
        <div class="card-image">
          <img src="{esc(img)}" alt="{esc(a["alt"])}" />
          <span class="card-tag">{esc(a["league"] if not featured else a["story_tag"])}</span>
        </div>
        <div class="card-body">
          <div class="card-meta">
            {' '.join(meta_bits)}
          </div>
          <h3>{esc(a["title"])}</h3>
          <p>{esc(a["excerpt"])}</p>
        </div>
        </a>
      </article>'''


def hub_center_html(articles: list[dict], sport: str) -> str:
    if not articles:
        return '''    <section class="hub-center">
      <div class="articles-feed-header">
        <h2>LATEST ANALYSIS &amp; ARTICLES</h2>
      </div>
      <div class="articles-empty">
        <div class="articles-empty-card">
          <h3>Written Coverage Coming Soon</h3>
          <p>In-depth editorial breakdowns, film studies, and features are currently in production. In the meantime, check out our original video series and podcast coverage.</p>
          <a href="standard-of-greatness.html" class="btn btn-primary btn-lg">Watch &lsquo;The Standard of Greatness&rsquo;</a>
        </div>
      </div>
    </section>'''

    by_rel = {a['rel']: a for a in articles}
    lead_rel = LEAD_ORDER.get(sport)
    if lead_rel in by_rel:
        lead = by_rel[lead_rel]
        rest = [a for a in articles if a['rel'] != lead['rel']]
        rest.sort(key=lambda x: x.get('date_iso') or '', reverse=True)
        ordered = [lead, *rest]
    else:
        ordered = sorted(
            articles,
            key=lambda a: hub_feed_published_dt(a) or datetime.min.replace(tzinfo=PT),
            reverse=True,
        )

    rows = '\n'.join(hub_feed_row_html(a) for a in ordered)
    stack = f'\n      <div class="hub-feed-list">\n{rows}\n      </div>'

    return f'''    <section class="hub-center hub-feed">
      <div class="articles-feed-header">
        <h2>LATEST ANALYSIS &amp; ARTICLES</h2>
      </div>
{stack}
    </section>'''


def editorial_absolute_time_html(a: dict) -> str:
    """WNBA index date style. No data-published, so the homepage script leaves it."""
    dt = hub_feed_published_dt(a)
    if not dt:
        return ''
    hour = dt.strftime('%I').lstrip('0') or '12'
    minute = dt.strftime('%M')
    ampm = dt.strftime('%p').lower()
    label = f'{dt.strftime("%B")} {dt.day}, {dt.year} at {hour}:{minute} {ampm} PT'
    dt_attr = esc(a.get('date_iso') or '')
    return f'<time class="editorial-time" datetime="{dt_attr}">{esc(label)}</time>'


def short_display_title(title: str, *, min_words: int = 8, max_words: int = 12) -> str:
    """Homepage side-rail title: 8-12 words, drop colon/second statement."""
    cleaned = re.sub(r'\s+', ' ', html.unescape(title or '')).strip()
    if not cleaned:
        return ''
    primary = re.split(r'\s*[:：]\s*', cleaned, maxsplit=1)[0].strip()
    primary = re.sub(r'[\s]+[\u2013\u2014-]+[\s]+.*$', '', primary).strip() or primary
    words = primary.split()
    if len(words) > max_words:
        words = words[:max_words]
    # If the pre-colon clause is very short, keep it; do not reattach the second statement.
    if len(words) < min_words and len(words) >= 4:
        pass
    return ' '.join(words)


def editorial_wnba_left_item_html(a: dict) -> str:
    return editorial_plaintext_headline_html(a)


def editorial_plaintext_headline_html(a: dict) -> str:
    """Text-only left-rail headline (no image, badge, or dek)."""
    label = short_display_title(a.get('title') or '')
    return f'''          <li class="editorial-list-item">
            <a href="{esc(a["href"])}" class="editorial-list-link">
              <span class="editorial-list-headline">{esc(label)}</span>
            </a>
          </li>'''


def editorial_latest_headline_html(a: dict, now: datetime | None = None) -> str:
    """Text-only LATEST rail item: headline + relative time."""
    label = short_display_title(a.get('title') or '')
    return f'''          <li class="editorial-sidebar-item">
            <a href="{esc(a["href"])}" class="editorial-sidebar-link">
              <span class="editorial-sidebar-headline">{esc(label)}</span>
              {editorial_time_html(a, now)}
            </a>
          </li>'''


def select_diversified(pool: list[dict], count: int) -> list[dict]:
    """Newest-first picks that avoid same-sport runs when alternatives exist."""
    selected: list[dict] = []
    remaining = list(pool)
    while remaining and len(selected) < count:
        last_sport = selected[-1].get('sport') if selected else None
        pick_i = 0
        if last_sport:
            for i, article in enumerate(remaining[:14]):
                if article.get('sport') != last_sport:
                    pick_i = i
                    break
        selected.append(remaining.pop(pick_i))
    return selected


def pick_mixed_side_lists(
    pool: list[dict],
    *,
    left_n: int = 8,
    right_n: int = 10,
) -> tuple[list[dict], list[dict]]:
    """Most recent articles with sport variety across both side rails."""
    by_sport: dict[str, list[dict]] = {}
    for article in pool:
        by_sport.setdefault(article.get('sport') or 'news', []).append(article)

    seeds: list[dict] = []
    for sport in ('nba', 'wnba', 'nfl', 'ufc', 'boxing', 'soccer', 'mlb'):
        items = by_sport.get(sport) or []
        if items:
            seeds.append(items[0])
    seed_rels = {article['rel'] for article in seeds}
    remaining = [article for article in pool if article['rel'] not in seed_rels]
    need = max(0, left_n + right_n - len(seeds))
    chosen = seeds + select_diversified(remaining, need)
    chosen.sort(key=lambda article: article.get('date_iso') or '', reverse=True)

    left: list[dict] = []
    right: list[dict] = []
    max_per_sport = 2
    used: set[str] = set()

    def sport_count(side: list[dict], sport: str | None) -> int:
        return sum(1 for item in side if item.get('sport') == sport)

    def place(article: dict, *, respect_cap: bool) -> bool:
        sport = article.get('sport')
        left_full = len(left) >= left_n
        right_full = len(right) >= right_n
        left_ok = (not left_full) and (
            (not respect_cap) or sport_count(left, sport) < max_per_sport
        )
        right_ok = (not right_full) and (
            (not respect_cap) or sport_count(right, sport) < max_per_sport
        )
        if left_ok and right_ok:
            if sport_count(left, sport) < sport_count(right, sport) or (
                sport_count(left, sport) == sport_count(right, sport) and len(left) <= len(right)
            ):
                left.append(article)
            else:
                right.append(article)
            return True
        if left_ok:
            left.append(article)
            return True
        if right_ok:
            right.append(article)
            return True
        return False

    for article in chosen:
        if place(article, respect_cap=True):
            used.add(article['rel'])

    if len(left) < left_n or len(right) < right_n:
        # Soft fill: still prefer underrepresented sports (cap 3) before unrestricted.
        max_per_sport = 3
        for article in pool:
            if article['rel'] in used:
                continue
            if place(article, respect_cap=True):
                used.add(article['rel'])
            if len(left) >= left_n and len(right) >= right_n:
                break
    if len(left) < left_n or len(right) < right_n:
        for article in pool:
            if article['rel'] in used:
                continue
            if place(article, respect_cap=False):
                used.add(article['rel'])
            if len(left) >= left_n and len(right) >= right_n:
                break

    left.sort(key=lambda article: article.get('date_iso') or '', reverse=True)
    right.sort(key=lambda article: article.get('date_iso') or '', reverse=True)
    return left[:left_n], right[:right_n]


def editorial_wnba_spotlight_html(a: dict) -> str:
    return editorial_home_spotlight_html(a)


def editorial_home_spotlight_html(a: dict, kicker: str | None = None) -> str:
    """Center top story: image on top, then headline, dek, author, date, read time."""
    del kicker  # Seattle Times-style center story does not use a kicker chip.
    img = resize_wix(a['hero_src'], 1200, 675)
    dek = a.get('lead_paragraph') or a.get('excerpt') or ''
    author = esc(a.get('author') or 'Matthew Robi')
    read_time = esc(a.get('read_time') or '')
    meta_bits = [f'<span class="listing-author">{author}</span>']
    date_html = editorial_absolute_time_html(a)
    if date_html:
        meta_bits.append('<span class="listing-sep" aria-hidden="true">·</span>')
        meta_bits.append(date_html)
    if read_time:
        meta_bits.append('<span class="listing-sep" aria-hidden="true">·</span>')
        meta_bits.append(f'<span class="listing-read">{read_time}</span>')
    meta = f'<p class="listing-byline">{"".join(meta_bits)}</p>'
    return f'''        <article class="editorial-spotlight">
          <a href="{esc(a["href"])}" class="editorial-spotlight-link">
            <figure class="editorial-spotlight-media">
              <img src="{esc(img)}" alt="{esc(a["alt"])}" width="1600" height="900" loading="lazy" decoding="async" />
            </figure>
            <div class="editorial-spotlight-body">
              <h3 class="editorial-spotlight-title">{esc(a["title"])}</h3>
              <p class="editorial-spotlight-dek">{esc(dek)}</p>
              {meta}
            </div>
          </a>
        </article>'''


def sport_rail_card_html(a: dict) -> str:
    img = resize_wix(a['hero_src'], 640, 360)
    return f'''          <article class="sport-rail-card">
            <a href="{esc(a["href"])}" class="sport-rail-link">
              <div class="sport-rail-thumb">
                <img src="{esc(img)}" alt="{esc(a["alt"])}" width="640" height="360" loading="lazy" decoding="async" />
              </div>
              <div class="sport-rail-body">
                <h3 class="sport-rail-title">{esc(a["title"])}</h3>
                {listing_meta_html(a)}
              </div>
            </a>
          </article>'''


def sport_rails_html(by_sport: dict[str, list[dict]]) -> str:
    sections = []
    for sport in HOME_SPORT_RAIL_ORDER:
        items = list(by_sport.get(sport) or [])
        items.sort(key=lambda x: x.get('date_iso') or '', reverse=True)
        rail_limit = HOME_SPORT_RAIL_LIMIT
        if sport == 'nba':
            # Homepage NBA rail lists the full December 2, 2026 slate.
            rail_limit = max(rail_limit, 11)
        items = items[:rail_limit]
        if not items:
            continue
        label = HOME_SPORT_RAIL_LABELS.get(sport, sport.upper())
        hub = HUBS_BY_SPORT.get(sport, f'{sport}.html')
        cards = '\n'.join(sport_rail_card_html(a) for a in items)
        sections.append(
            f'''    <section class="sport-rail" aria-labelledby="sport-rail-{sport}">
      <div class="sport-rail-header">
        <h2 id="sport-rail-{sport}">{esc(label)}</h2>
        <a href="{esc(hub)}" class="sport-rail-more">View all {esc(label)} &gt;</a>
      </div>
      <div class="sport-rail-shell">
        <button type="button" class="sport-rail-nav sport-rail-nav--prev" aria-controls="sport-rail-viewport-{sport}" aria-label="Previous {esc(label)} articles">&#8249;</button>
        <div class="sport-rail-viewport" id="sport-rail-viewport-{sport}" tabindex="0" aria-label="{esc(label)} articles">
          <div class="sport-rail-grid">
{cards}
          </div>
        </div>
        <button type="button" class="sport-rail-nav sport-rail-nav--next" aria-controls="sport-rail-viewport-{sport}" aria-label="Next {esc(label)} articles">&#8250;</button>
      </div>
    </section>'''
        )
    if not sections:
        return ''
    return '\n\n  <section class="sport-rails" aria-label="Latest by sport">\n' + '\n\n'.join(sections) + '\n  </section>'


def index_featured_html(all_articles: dict[str, dict], by_sport: dict[str, list[dict]] | None = None) -> str:
    ordered = []
    seen = set()
    for rel in INDEX_FEATURED_ORDER:
        if rel in all_articles:
            ordered.append(all_articles[rel])
            seen.add(rel)
    for rel, a in sorted(all_articles.items(), key=lambda kv: kv[1]['date_iso'], reverse=True):
        if rel not in seen:
            ordered.append(a)

    if not ordered:
        return '''  <section class="featured articles-feed" id="featured">
    <div class="articles-feed-header">
      <h2>LATEST ANALYSIS &amp; ARTICLES</h2>
    </div>
    <div class="articles-empty">
      <div class="articles-empty-card">
        <h3>Written Coverage Coming Soon</h3>
        <p>In-depth editorial breakdowns, film studies, and features are currently in production. In the meantime, check out our original video series and podcast coverage.</p>
        <a href="standard-of-greatness.html" class="btn btn-primary btn-lg">Watch &lsquo;The Standard of Greatness&rsquo;</a>
      </div>
    </div>
  </section>'''

    now = datetime.now(PT)
    spotlight_rel = HOME_SPOTLIGHT if HOME_SPOTLIGHT in all_articles else ''
    lead = all_articles[spotlight_rel] if spotlight_rel else ordered[0]
    exclude = {lead['rel']}

    # Left rail: NBA-only headlines (exclude center). Right rail: mixed sports,
    # no overlap with center or left.
    nba_pool = [
        a
        for a in sorted(all_articles.values(), key=lambda x: x.get('date_iso') or '', reverse=True)
        if a['rel'] not in exclude and (a.get('sport') or '') == 'nba'
    ]
    left_items = nba_pool[:8]
    left_rels = {a['rel'] for a in left_items}
    right_pool = [
        a
        for a in sorted(all_articles.values(), key=lambda x: x.get('date_iso') or '', reverse=True)
        if a['rel'] not in exclude and a['rel'] not in left_rels
    ]
    _, right_items = pick_mixed_side_lists(right_pool, left_n=0, right_n=9)
    if not right_items:
        right_items = right_pool[:9]

    left_rows = '\n'.join(editorial_plaintext_headline_html(a) for a in left_items)
    right_rows = '\n'.join(editorial_latest_headline_html(a, now) for a in right_items)
    spotlight = editorial_home_spotlight_html(lead)

    left_col = (
        f'''      <div class="editorial-board-col editorial-board-col--left" aria-labelledby="editorial-nba-heading">
        <h3 class="editorial-sidebar-label" id="editorial-nba-heading">NBA</h3>
        <ul class="editorial-headline-list">
{left_rows}
        </ul>
      </div>'''
        if left_items
        else ''
    )
    right_col = (
        f'''      <aside class="editorial-board-col editorial-board-col--right" aria-labelledby="editorial-latest-heading">
        <h3 class="editorial-sidebar-label" id="editorial-latest-heading">LATEST</h3>
        <ul class="editorial-sidebar-list">
{right_rows}
        </ul>
      </aside>'''
        if right_items
        else ''
    )

    board = f'''  <section class="featured articles-feed editorial-board" id="latest-articles" aria-label="Latest analysis and articles">
    <div class="editorial-board-grid">
{left_col}
      <div class="editorial-board-col editorial-board-col--center">
{spotlight}
      </div>
{right_col}
{{{{SOG_PROMO}}}}
    </div>
  </section>'''
    rails = sport_rails_html(by_sport or {})
    return board + (('\n\n' + rails) if rails else '')


def sog_articles_html(all_articles: dict[str, dict]) -> str:
    ordered = []
    for rel in INDEX_FEATURED_ORDER:
        if rel in all_articles:
            ordered.append(all_articles[rel])
    if not ordered:
        return '''      <div class="articles-empty">
        <div class="articles-empty-card">
          <h3>Written Coverage Coming Soon</h3>
          <p>In-depth editorial breakdowns, film studies, and features are currently in production. In the meantime, check out our original video series and podcast coverage.</p>
          <a href="#philosophy-series" class="btn btn-primary btn-lg">Watch &lsquo;The Standard of Greatness&rsquo;</a>
        </div>
      </div>'''

    cards = [card_html(ordered[0], featured=True)]
    cards.extend(card_html(a) for a in ordered[1:6])
    grid = '\n\n'.join(cards)
    return f'''      <div class="content-grid articles-feed-grid">
{grid}
      </div>'''


def patch_hub(path: Path, sport: str, articles: list[dict]) -> None:
    text = path.read_text(encoding='utf-8')
    replacement = hub_center_html(articles, sport)
    text = re.sub(
        r'    <section class="hub-center[^"]*">.*?</section>',
        replacement,
        text,
        count=1,
        flags=re.DOTALL,
    )
    path.write_text(text, encoding='utf-8')


def extract_homepage_sog_promo(text: str) -> str:
    """Preserve the homepage SOG promo when regenerating the editorial board."""
    match = re.search(
        r'      <!-- Standard of Greatness series promo -->\n'
        r'      <section class="hero[^"]*">.*?</section>\n',
        text,
        flags=re.DOTALL,
    )
    if not match:
        match = re.search(
            r'  <!-- Standard of Greatness series promo -->\n'
            r'  <section class="hero[^"]*">.*?</section>\n',
            text,
            flags=re.DOTALL,
        )
    if not match:
        return ''
    block = match.group(0)
    if 'hero--in-board' not in block:
        block = block.replace(
            '<section class="hero hero--below-latest">',
            '<section class="hero hero--below-latest hero--in-board">',
            1,
        )
        block = block.replace(
            '<section class="hero">',
            '<section class="hero hero--below-latest hero--in-board">',
            1,
        )
        # Promote top-level indent to a board-grid child (2 spaces -> 6).
        if block.startswith('  <!--'):
            block = re.sub(r'^  ', '      ', block, flags=re.M)
    if not block.endswith('\n'):
        block += '\n'
    return block


def patch_index(all_articles: dict[str, dict], by_sport: dict[str, list[dict]] | None = None) -> None:
    path = ROOT / 'index.html'
    text = path.read_text(encoding='utf-8')
    sog_promo = extract_homepage_sog_promo(text)
    replacement = index_featured_html(all_articles, by_sport=by_sport)
    if '{{SOG_PROMO}}' in replacement:
        replacement = replacement.replace(
            '{{SOG_PROMO}}',
            sog_promo.rstrip('\n') + '\n' if sog_promo else '',
        )
    # Replace the editorial board and the full sport-rails block through Footer.
    # Nested </section> tags inside sport-rails break a non-greedy regex, which
    # previously left orphaned league rails and duplicated them on each restore.
    start_marker = '  <!-- Featured Content -->'
    footer_marker = '  <!-- Footer -->'
    start = text.find(start_marker)
    footer = text.find(footer_marker)
    if start == -1 or footer == -1 or footer < start:
        raise RuntimeError('index.html: could not locate Featured Content / Footer markers')
    text = text[:start] + start_marker + '\n' + replacement + '\n\n\n' + text[footer:]
    path.write_text(text, encoding='utf-8')


def patch_sog(all_articles: dict[str, dict]) -> None:
    path = ROOT / 'standard-of-greatness.html'
    text = path.read_text(encoding='utf-8')
    replacement = sog_articles_html(all_articles)
    text = re.sub(
        r'      <div class="articles-empty">.*?</div>\s*\n\s*<section class="sog-series"',
        replacement + '\n\n      <section class="sog-series"',
        text,
        count=1,
        flags=re.DOTALL,
    )
    path.write_text(text, encoding='utf-8')


def main() -> None:
    from check_trivia import main as check_trivia_main

    trivia_status = check_trivia_main()
    if trivia_status != 0:
        raise SystemExit(trivia_status)

    all_articles: dict[str, dict] = {}
    by_sport: dict[str, list[dict]] = {}

    for path in sorted(ARTICLES_DIR.glob('*/*.html')):
        if not is_source_article(path):
            continue
        article = parse_article(path)
        all_articles[article['rel']] = article
        by_sport.setdefault(article['sport'], []).append(article)

    for sport, items in by_sport.items():
        items.sort(key=lambda x: x['date_iso'], reverse=True)

    for hub_file, sport in HUBS.items():
        hub_path = ROOT / hub_file
        if hub_path.exists():
            patch_hub(hub_path, sport, by_sport.get(sport, []))
            print(f'Restored {hub_file} ({len(by_sport.get(sport, []))} articles)')

    patch_index(all_articles, by_sport=by_sport)
    print(f'Restored index.html ({len(all_articles)} articles available)')

    patch_sog(all_articles)
    print('Restored standard-of-greatness.html article grid')

    synced = sync_all_articles()
    print(f'Synced {len(synced)} article index file(s) for GitHub Pages')

    redirects_path = write_redirect_map()
    print(f'Updated {redirects_path.relative_to(ROOT).as_posix()}')

    sitemap_path, news_path = write_sitemaps()
    print(f'Wrote {sitemap_path.relative_to(ROOT).as_posix()}')
    print(f'Wrote {news_path.relative_to(ROOT).as_posix()}')

    print('Done.')


if __name__ == '__main__':
    main()
