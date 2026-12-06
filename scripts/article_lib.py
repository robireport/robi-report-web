#!/usr/bin/env python3
"""Article publishing utilities for Robi Report (static HTML on GitHub Pages)."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

from copy_sanitize import sanitize_article_content_html
from seo_lib import (
    DEFAULT_OG_IMAGE,
    apply_seo,
    ensure_article_byline,
    ensure_article_deck,
    ensure_article_pacific_date,
    extract_article_metadata,
    normalize_rel_path,
)

RELATED_SECTION_RE = re.compile(
    r'\n?\s*<section class="article-related"[^>]*>.*?</section>\n?',
    re.S | re.I,
)
READ_TIME_RE = re.compile(r'(\d+\s*min\s*read)', re.I)
EM_DASH = '\u2014'
ROOT = Path(__file__).resolve().parent.parent
ARTICLES_DIR = ROOT / 'articles'
REDIRECTS_FILE = ROOT / 'assets' / 'article-redirects.json'

VALID_CATEGORIES = frozenset({'nba', 'wnba', 'nfl', 'ufc', 'boxing', 'soccer', 'mlb'})

HUBS = {
    'nba': ('nba.html', 'NBA'),
    'wnba': ('wnba.html', 'WNBA'),
    'nfl': ('nfl.html', 'NFL'),
    'ufc': ('ufc.html', 'UFC'),
    'boxing': ('boxing.html', 'Boxing'),
    'soccer': ('soccer.html', 'Soccer'),
    'mlb': ('mlb.html', 'MLB'),
}

# Short/legacy slugs that are not derived from the current file or title slug.
# Values are canonical directory URLs under /articles/{category}/{slug}/.
EXTRA_ARTICLE_ALIASES: dict[str, str] = {
    '/articles/nba/bucks-spurs-giannis-132-125': '/articles/nba/bucks-spurs-rollins-132-125/',
    '/articles/nba/bucks-spurs-giannis-132-125.html': '/articles/nba/bucks-spurs-rollins-132-125/',
    '/articles/nba/pelicans-kings-zion-113-105': '/articles/nba/pelicans-kings-zion-williamson-113-105/',
    '/articles/nba/pelicans-kings-zion-113-105.html': '/articles/nba/pelicans-kings-zion-williamson-113-105/',
    '/articles/nba/lakers-blazers-luka-11-06': '/articles/nba/lakers-blazers-luka-doncic-124-118/',
    '/articles/nba/lakers-blazers-luka-11-06.html': '/articles/nba/lakers-blazers-luka-doncic-124-118/',
    '/articles/nba/blazers-nuggets-11-02': '/articles/nba/blazers-nuggets-denver-118-110/',
    '/articles/nba/blazers-nuggets-11-02.html': '/articles/nba/blazers-nuggets-denver-118-110/',
    '/post/bucks-spurs-giannis-132-125': '/articles/nba/bucks-spurs-rollins-132-125/',
    '/post/bucks-spurs-giannis-132-125.html': '/articles/nba/bucks-spurs-rollins-132-125/',
    '/post/pelicans-kings-zion-113-105': '/articles/nba/pelicans-kings-zion-williamson-113-105/',
    '/post/pelicans-kings-zion-113-105.html': '/articles/nba/pelicans-kings-zion-williamson-113-105/',
    '/post/lakers-blazers-luka-11-06': '/articles/nba/lakers-blazers-luka-doncic-124-118/',
    '/post/lakers-blazers-luka-11-06.html': '/articles/nba/lakers-blazers-luka-doncic-124-118/',
    '/post/blazers-nuggets-11-02': '/articles/nba/blazers-nuggets-denver-118-110/',
    '/post/blazers-nuggets-11-02.html': '/articles/nba/blazers-nuggets-denver-118-110/',
}


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r'[^a-z0-9]+', '-', value)
    return value.strip('-')


def is_source_article(path: Path) -> bool:
    """True for articles/{category}/{slug}.html source files only."""
    if path.name in {'template.html', 'index.html'}:
        return False
    try:
        rel = path.relative_to(ARTICLES_DIR)
    except ValueError:
        return False
    return len(rel.parts) == 2 and rel.suffix == '.html'


def iter_source_articles() -> list[Path]:
    return sorted(
        path
        for path in ARTICLES_DIR.glob('*/*.html')
        if is_source_article(path)
    )


def parse_article_title(source: Path) -> str:
    text = source.read_text(encoding='utf-8')
    match = re.search(r'<h1 class="article-title">(.*?)</h1>', text, re.S)
    if not match:
        return source.stem.replace('-', ' ').title()
    return re.sub(r'\s+', ' ', html.unescape(match.group(1))).strip()


def canonical_article_url(source: Path) -> str:
    rel = source.relative_to(ARTICLES_DIR)
    return f'/articles/{rel.parent.as_posix()}/{rel.stem}/'


def public_article_href(source: Path) -> str:
    rel = source.relative_to(ARTICLES_DIR)
    return f'articles/{rel.parent.as_posix()}/{rel.stem}/'


def build_redirect_map() -> dict[str, str]:
    """Map legacy/title-based slugs to canonical article directory URLs."""
    redirects: dict[str, str] = {}

    for source in iter_source_articles():
        rel = source.relative_to(ARTICLES_DIR)
        category = rel.parts[0]
        file_slug = source.stem
        title_slug = slugify(parse_article_title(source))
        canonical = canonical_article_url(source)

        aliases = {file_slug, title_slug}
        for alias in aliases:
            if not alias:
                continue
            redirects[f'/articles/{category}/{alias}'] = canonical
            redirects[f'/articles/{category}/{alias}.html'] = canonical

        # Common Wix-style /post/{slug} paths
        for alias in aliases:
            if alias:
                redirects[f'/post/{alias}'] = canonical
                redirects[f'/post/{alias}.html'] = canonical

    redirects.update(EXTRA_ARTICLE_ALIASES)
    return dict(sorted(redirects.items()))


def write_redirect_stub(alias_path: str, canonical: str) -> Path | None:
    """Write a static meta-refresh directory page for a short/legacy article path.

    Only directory URLs under /articles/.../ get stub pages. Bare .html aliases and
    /post/ aliases stay in article-redirects.json so they are not mistaken for
    source articles by restore/build.
    """
    if '/post/' in alias_path or alias_path.endswith('.html'):
        return None

    raw = alias_path.strip('/')
    stub = ROOT / raw / 'index.html'
    stub.parent.mkdir(parents=True, exist_ok=True)

    absolute = f'https://robireport.com{canonical}'
    stub.write_text(
        (
            '<!DOCTYPE html>\n'
            '<html lang="en">\n'
            '<head>\n'
            '  <meta charset="UTF-8" />\n'
            f'  <meta http-equiv="refresh" content="0;url={html.escape(absolute, quote=True)}" />\n'
            f'  <link rel="canonical" href="{html.escape(absolute, quote=True)}" />\n'
            '  <meta name="robots" content="noindex" />\n'
            '  <script>\n'
            '    (function () {\n'
            f"      var target = '{absolute}';\n"
            '      location.replace(target + location.search + location.hash);\n'
            '    })();\n'
            '  </script>\n'
            '  <title>Redirecting…</title>\n'
            '</head>\n'
            '<body>\n'
            f'  <p><a href="{html.escape(absolute, quote=True)}">Continue to article</a></p>\n'
            '</body>\n'
            '</html>\n'
        ),
        encoding='utf-8',
    )
    return stub


def write_extra_alias_stubs() -> list[Path]:
    written: list[Path] = []
    seen_dirs: set[str] = set()
    for alias, canonical in EXTRA_ARTICLE_ALIASES.items():
        if alias.endswith('.html') or '/post/' in alias:
            continue
        if alias in seen_dirs:
            continue
        seen_dirs.add(alias)
        path = write_redirect_stub(alias, canonical)
        if path is not None:
            written.append(path)
    return written


def write_redirect_map() -> Path:
    redirects = build_redirect_map()
    REDIRECTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    REDIRECTS_FILE.write_text(
        json.dumps(redirects, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
    )
    write_extra_alias_stubs()
    return REDIRECTS_FILE


def source_to_index_content(content: str) -> str:
    """Deepen relative paths by one level for slug/index.html copies."""
    return content.replace('../../', '../../../')


def parse_read_time(source_html: str) -> str:
    match = READ_TIME_RE.search(source_html)
    return match.group(1) if match else '5 min read'


def ensure_daily_trivia(content: str, asset_prefix: str) -> str:
    if 'assets/daily-trivia.js' in content:
        return content
    marker = 'assets/nav-mobile.js"></script>'
    if marker not in content:
        return content
    tag = f'  <script src="{asset_prefix}assets/daily-trivia.js" defer></script>'
    return content.replace(marker, marker + '\n' + tag, 1)


def ensure_article_related_assets(content: str, asset_prefix: str) -> str:
    if 'assets/article-related.css' in content:
        return content
    insert = (
        f'  <link rel="stylesheet" href="{asset_prefix}assets/article-related.css" />\n'
        f'  <script src="{asset_prefix}assets/article-related.js" defer></script>\n'
    )
    marker = 'assets/nav-mobile.css" />'
    if marker not in content:
        return content
    return content.replace(marker, marker + '\n' + insert, 1)


def _is_brand_placeholder_image(image_url: str) -> bool:
    """True for the sitewide OG/brand mark — not an article hero photo."""
    if not image_url:
        return True
    normalized = image_url.strip()
    if normalized == DEFAULT_OG_IMAGE:
        return True
    return 'assets/images/og-cover' in normalized or normalized.endswith('/emerald-r-logo.png')


def build_related_card_html(peer: Path) -> str:
    peer_html = peer.read_text(encoding='utf-8')
    metadata = extract_article_metadata(peer_html) or {}
    href = f'/{public_article_href(peer)}'
    title = metadata.get('headline') or parse_article_title(peer)
    tag = metadata.get('story_tag') or 'News'
    read_time = parse_read_time(peer_html)
    image_url = metadata.get('image_url') or ''
    image_alt = metadata.get('image_alt') or title

    # Related cards must use the article hero. Never ship the brand OG cover as a
    # stand-in photo — that is what made "More from" look like a wall of R logos.
    if image_url and not _is_brand_placeholder_image(image_url):
        thumb_inner = (
            f'<img src="{html.escape(image_url, quote=True)}" '
            f'alt="{html.escape(image_alt, quote=True)}" '
            f'width="1200" height="630" loading="lazy" decoding="async" />'
        )
    else:
        thumb_inner = (
            '<div class="article-related-thumb-fallback" role="img" '
            f'aria-label="{html.escape(title, quote=True)}"></div>'
        )

    return (
        '          <li class="article-related-card">\n'
        f'            <a class="article-related-card-link" href="{html.escape(href, quote=True)}">\n'
        f'              <div class="article-related-thumb">{thumb_inner}</div>\n'
        '              <div class="article-related-body">\n'
        f'                <span class="article-related-tag">{html.escape(tag)}</span>\n'
        f'                <h3 class="article-related-title">{html.escape(title)}</h3>\n'
        f'                <span class="article-related-meta">{html.escape(read_time)}</span>\n'
        '              </div>\n'
        '            </a>\n'
        '          </li>'
    )


def build_related_articles_html(source: Path, limit: int | None = None) -> str:
    category = source.parent.name
    # Soccer and MLB pages should show the full December 1 sets.
    if limit is None:
        if category == 'mlb':
            limit = 11
        elif category == 'soccer':
            limit = 10
        else:
            limit = 7
    peers = [
        candidate
        for candidate in iter_source_articles()
        if candidate.parent.name == category and candidate != source
    ]
    def published_stamp(path: Path) -> str:
        text = path.read_text(encoding='utf-8')
        match = re.search(r'<time datetime="([^"]+)"', text)
        return match.group(1) if match else ''

    peers.sort(key=published_stamp, reverse=True)
    # Boxing and NFL carousels list the full recent batch. Other sections stay at the default.
    if category == 'boxing':
        limit = max(limit, 12)
    elif category == 'nfl':
        limit = max(limit, 17)
    elif category == 'nba':
        # December 2, 2026 slate is 11 games. Keep that full set in More from NBA.
        limit = max(limit, 18)
    peers = peers[:limit]
    if not peers:
        return ''

    hub_label = HUBS.get(category, ('', category.upper()))[1]
    items = [build_related_card_html(peer) for peer in peers]

    return (
        '\n      <section class="article-related" aria-label="Related articles">\n'
        '        <div class="article-related-header">\n'
        f'          <h2>More from {html.escape(hub_label)}</h2>\n'
        '          <div class="article-related-controls">\n'
        '            <button type="button" class="article-related-scroll-btn" data-direction="prev" aria-label="Scroll related articles left">&#8249;</button>\n'
        '            <button type="button" class="article-related-scroll-btn" data-direction="next" aria-label="Scroll related articles right">&#8250;</button>\n'
        '          </div>\n'
        '        </div>\n'
        '        <div class="article-related-track-wrap">\n'
        '          <ul class="article-related-track">\n'
        f'{chr(10).join(items)}\n'
        '          </ul>\n'
        '        </div>\n'
        '      </section>\n'
    )


def inject_related_articles(content: str, source: Path) -> str:
    content = RELATED_SECTION_RE.sub('\n', content)
    block = build_related_articles_html(source)
    if not block:
        return content
    marker = '  </main>'
    if marker not in content:
        marker = '<footer class="footer">'
        if marker not in content:
            return content
        return content.replace(marker, block + '\n  ' + marker, 1)
    return content.replace(marker, block + marker, 1)


def sync_article(source: Path) -> Path:
    if not is_source_article(source):
        raise ValueError(f'Not a source article: {source}')

    index_path = source.parent / source.stem / 'index.html'
    index_path.parent.mkdir(parents=True, exist_ok=True)
    content = source.read_text(encoding='utf-8')
    content = sanitize_article_content_html(content)
    content = ensure_article_byline(content)
    content = ensure_article_deck(content)
    content = ensure_article_pacific_date(content)
    content = ensure_article_related_assets(content, '../../')
    content = ensure_daily_trivia(content, '../../')
    source_rel_path = normalize_rel_path(source)
    source.write_text(
        apply_seo(content, source_rel_path, source_path=source),
        encoding='utf-8',
    )
    index_content = apply_seo(
        source_to_index_content(content),
        normalize_rel_path(index_path),
        source_path=source,
    )
    index_content = ensure_article_related_assets(index_content, '../../../')
    index_content = ensure_daily_trivia(index_content, '../../../')
    index_content = inject_related_articles(index_content, source)
    index_path.write_text(index_content, encoding='utf-8')
    return index_path


def sync_all_articles() -> list[Path]:
    synced: list[Path] = []
    for source in iter_source_articles():
        synced.append(sync_article(source))
    return synced


def source_rel(source: Path) -> str:
    return source.relative_to(ROOT).as_posix()


def directory_url(source: Path) -> str:
    return canonical_article_url(source)
