#!/usr/bin/env python3
"""Sync GitHub Pages directory URLs for every source article."""

from __future__ import annotations

import sys

from article_lib import (
    ROOT,
    iter_source_articles,
    sync_all_articles,
    sync_article,
    write_redirect_map,
)
from check_trivia import main as check_trivia_main
from seo_lib import write_site_redirects
from sitemap_lib import write_sitemaps


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in {'-h', '--help'}:
        print('Usage: python scripts/build-articles.py [path/to/article.html ...]')
        print('')
        print('Regenerates articles/{category}/{slug}/index.html from each source')
        print('articles/{category}/{slug}.html file (one ../ level deeper).')
        print('Run with no arguments to sync all articles.')
        return 0

    trivia_status = check_trivia_main()
    if trivia_status != 0:
        return trivia_status

    if len(sys.argv) > 1:
        synced = []
        for arg in sys.argv[1:]:
            source = (ROOT / arg).resolve()
            if not source.exists():
                print(f'Error: file not found: {arg}', file=sys.stderr)
                return 1
            synced.append(sync_article(source))
    else:
        synced = sync_all_articles()

    if not synced:
        print('No source articles found under articles/{category}/{slug}.html')
        return 0

    for path in synced:
        print(f'Synced {path.relative_to(ROOT).as_posix()}')

    redirects_path = write_redirect_map()
    print(f'Wrote {redirects_path.relative_to(ROOT).as_posix()}')

    site_redirects_path = write_site_redirects()
    print(f'Wrote {site_redirects_path.relative_to(ROOT).as_posix()}')

    sitemap_path, news_path = write_sitemaps()
    print(f'Wrote {sitemap_path.relative_to(ROOT).as_posix()}')
    print(f'Wrote {news_path.relative_to(ROOT).as_posix()}')

    print(f'Done. {len(synced)} index file(s) updated.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
