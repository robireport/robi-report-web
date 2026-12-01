#!/usr/bin/env python3
"""Generate sitemap.xml and news-sitemap.xml for Robi Report."""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

from article_lib import iter_source_articles, parse_article_title
from seo_lib import (
    ROOT,
    SITE_ORIGIN,
    canonical_url_for_path,
    extract_article_metadata,
    format_upload_date,
    is_article_index,
    normalize_rel_path,
)

NEWS_WINDOW = timedelta(hours=48)
NEWS_URL_LIMIT = 1000
SITEMAP_NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'
NEWS_NS = 'http://www.google.com/schemas/sitemap-news/0.9'
NEWS_PUBLICATION_NAME = 'Robi Report'
NEWS_LANGUAGE = 'en'
# Time plus a timezone, for example 2026-12-01T12:00:00-08:00.
NEWS_TIMESTAMP_RE = re.compile(
    r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})$'
)

PUBLIC_PAGES: list[tuple[str, str, str]] = [
    ('index.html', 'weekly', '1.0'),
    ('about.html', 'monthly', '0.7'),
    ('shop.html', 'weekly', '0.8'),
    ('product-seattle-hat.html', 'weekly', '0.7'),
    ('nba.html', 'weekly', '0.8'),
    ('wnba.html', 'weekly', '0.8'),
    ('nfl.html', 'weekly', '0.8'),
    ('ufc.html', 'weekly', '0.8'),
    ('boxing.html', 'weekly', '0.8'),
    ('soccer.html', 'weekly', '0.8'),
    ('mlb.html', 'weekly', '0.8'),
    ('standard-of-greatness.html', 'monthly', '0.7'),
]


def _iso_date_from_mtime(path: Path) -> str:
    stamp = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return stamp.date().isoformat()


def _article_lastmod(source: Path, index_path: Path) -> str:
    meta = extract_article_metadata(index_path.read_text(encoding='utf-8'))
    if meta and meta.get('date_modified'):
        return meta['date_modified'][:10]
    stamps = [source.stat().st_mtime, index_path.stat().st_mtime]
    stamp = datetime.fromtimestamp(max(stamps), tz=timezone.utc)
    return stamp.date().isoformat()


def _append_url(
    urlset: ET.Element,
    loc: str,
    lastmod: str,
    changefreq: str,
    priority: str,
) -> None:
    url = ET.SubElement(urlset, 'url')
    ET.SubElement(url, 'loc').text = loc
    ET.SubElement(url, 'lastmod').text = lastmod
    ET.SubElement(url, 'changefreq').text = changefreq
    ET.SubElement(url, 'priority').text = priority


def collect_article_urls() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for source in iter_source_articles():
        index_path = source.parent / source.stem / 'index.html'
        if not index_path.exists():
            continue
        rel = normalize_rel_path(index_path)
        canonical = canonical_url_for_path(rel)
        if not canonical:
            continue
        meta = extract_article_metadata(index_path.read_text(encoding='utf-8'))
        rows.append(
            {
                'loc': canonical,
                'lastmod': _article_lastmod(source, index_path),
                'title': meta['headline'] if meta else parse_article_title(source),
                'date_published': meta.get('date_published', '') if meta else '',
            }
        )
    rows.sort(key=lambda row: row['loc'])
    return rows


def build_sitemap_xml(now: datetime | None = None) -> str:
    _ = now
    urlset = ET.Element(
        'urlset',
        xmlns='http://www.sitemaps.org/schemas/sitemap/0.9',
    )

    for rel_path, changefreq, priority in PUBLIC_PAGES:
        path = ROOT / rel_path
        if not path.exists():
            continue
        canonical = canonical_url_for_path(rel_path)
        if not canonical:
            continue
        _append_url(urlset, canonical, _iso_date_from_mtime(path), changefreq, priority)

    for article in collect_article_urls():
        _append_url(
            urlset,
            article['loc'],
            article['lastmod'],
            'monthly',
            '0.7',
        )

    ET.indent(urlset, space='  ')
    xml_body = ET.tostring(urlset, encoding='unicode')
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + xml_body + '\n'


def published_datetime(value: str) -> datetime | None:
    """Return the article page publish timestamp, or None when it is missing."""
    cleaned = (value or '').strip()
    if not cleaned:
        return None
    try:
        parsed = datetime.fromisoformat(format_upload_date(cleaned))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def build_news_sitemap_xml(now: datetime | None = None) -> str:
    # Prefix registration is process-wide. It only affects elements that use these namespaces.
    ET.register_namespace('', SITEMAP_NS)
    ET.register_namespace('news', NEWS_NS)

    urlset = ET.Element(f'{{{SITEMAP_NS}}}urlset')

    for article in recent_articles(now=now):
        url = ET.SubElement(urlset, f'{{{SITEMAP_NS}}}url')
        ET.SubElement(url, f'{{{SITEMAP_NS}}}loc').text = article['loc']
        news = ET.SubElement(url, f'{{{NEWS_NS}}}news')
        publication = ET.SubElement(news, f'{{{NEWS_NS}}}publication')
        ET.SubElement(publication, f'{{{NEWS_NS}}}name').text = 'Robi Report'
        ET.SubElement(publication, f'{{{NEWS_NS}}}language').text = 'en'
        ET.SubElement(news, f'{{{NEWS_NS}}}publication_date').text = format_upload_date(
            article.get('date_published') or ''
        )
        ET.SubElement(news, f'{{{NEWS_NS}}}title').text = article['title']

    ET.indent(urlset, space='  ')
    xml_body = ET.tostring(urlset, encoding='unicode')
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + xml_body + '\n'


def _parse_news_sitemap(news_xml: str) -> ET.Element:
    cleaned = news_xml.lstrip()
    if cleaned.startswith('<?xml'):
        cleaned = cleaned.split('?>', 1)[1]
    return ET.fromstring(cleaned)


def recent_articles(now: datetime | None = None) -> list[dict[str, str]]:
    """Articles whose page publish timestamp is inside the last 48 hours."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    cutoff = now - NEWS_WINDOW
    recent: list[tuple[datetime, dict[str, str]]] = []
    for article in collect_article_urls():
        published_dt = published_datetime(article.get('date_published') or '')
        if published_dt is None or published_dt < cutoff:
            continue
        recent.append((published_dt, article))
    recent.sort(key=lambda item: item[1]['loc'])
    recent.sort(key=lambda item: item[0], reverse=True)
    return [article for _published_dt, article in recent[:NEWS_URL_LIMIT]]


def news_sitemap_errors(news_xml: str, now: datetime | None = None) -> list[str]:
    """Return problems in news-sitemap.xml. No tag, category, or section rules."""
    errors: list[str] = []
    try:
        root = _parse_news_sitemap(news_xml)
    except ET.ParseError as exc:
        return [f'news-sitemap.xml is not valid XML: {exc}']

    ns = {'sm': SITEMAP_NS, 'news': NEWS_NS}
    expected = recent_articles(now=now)
    expected_by_loc = {article['loc']: article for article in expected}
    found_locs: list[str] = []

    url_nodes = root.findall('sm:url', ns)
    if expected and not url_nodes:
        errors.append(
            'news-sitemap.xml is empty while '
            f'{len(expected)} articles were published in the last 48 hours'
        )

    for url in url_nodes:
        loc = (url.findtext('sm:loc', default='', namespaces=ns) or '').strip()
        name = (url.findtext('news:news/news:publication/news:name', default='', namespaces=ns) or '').strip()
        language = (url.findtext('news:news/news:publication/news:language', default='', namespaces=ns) or '').strip()
        published = (url.findtext('news:news/news:publication_date', default='', namespaces=ns) or '').strip()
        title = (url.findtext('news:news/news:title', default='', namespaces=ns) or '').strip()
        label = loc or '(missing loc)'
        found_locs.append(loc)

        if name != NEWS_PUBLICATION_NAME:
            errors.append(f'{label} missing news:name {NEWS_PUBLICATION_NAME}')
        if language != NEWS_LANGUAGE:
            errors.append(f'{label} missing news:language {NEWS_LANGUAGE}')
        if not NEWS_TIMESTAMP_RE.fullmatch(published):
            errors.append(
                f'{label} publication_date is missing a time and timezone: {published or "(empty)"}'
            )
        if not title:
            errors.append(f'{label} missing news:title')

        article = expected_by_loc.get(loc)
        if article is None:
            errors.append(f'{label} is outside the last 48 hours or is not an article')
            continue
        page_published = format_upload_date(article.get('date_published') or '')
        if published != page_published:
            errors.append(
                f'{label} publication_date {published} does not match the article page timestamp {page_published}'
            )
        if title and title != article.get('title'):
            errors.append(f'{label} news:title does not match the article page headline')

    for article in expected:
        if article['loc'] not in found_locs:
            errors.append(f'news-sitemap.xml missing recent article: {article["loc"]}')

    return errors


def report_news_sitemap(news_xml: str, now: datetime | None = None) -> int:
    """Print the news sitemap result. Returns 0 when it passes and 1 when it fails."""
    errors = news_sitemap_errors(news_xml, now=now)
    if errors:
        print('news-sitemap.xml check failed:', file=sys.stderr)
        for msg in errors:
            print(f'  - {msg}', file=sys.stderr)
        return 1
    count = len(recent_articles(now=now))
    print(f'news-sitemap.xml check passed: {count} articles from the last 48 hours.')
    return 0


def write_sitemaps(now: datetime | None = None) -> tuple[Path, Path]:
    sitemap_path = ROOT / 'sitemap.xml'
    news_path = ROOT / 'news-sitemap.xml'
    sitemap_path.write_text(build_sitemap_xml(now=now), encoding='utf-8')
    news_xml = build_news_sitemap_xml(now=now)
    news_path.write_text(news_xml, encoding='utf-8')
    if report_news_sitemap(news_xml, now=now) != 0:
        raise SystemExit(1)
    return sitemap_path, news_path


def expected_indexable_article_urls() -> set[str]:
    urls: set[str] = set()
    for source in iter_source_articles():
        index_path = source.parent / source.stem / 'index.html'
        rel = normalize_rel_path(index_path)
        if is_article_index(rel):
            canonical = canonical_url_for_path(rel)
            if canonical:
                urls.add(canonical)
    return urls
