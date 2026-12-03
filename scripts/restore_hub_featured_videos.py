"""Restore sport-specific featured sidebar videos (remove global NBA override)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FEATURED_WIDGET = """      <div class="widget widget-videos">
        <div class="widget-header">{label} FEATURED CONTENT</div>
        <div class="widget-body widget-videos-body">
          <div class="video-feature">
            <div class="video-embed-wrap">
              <iframe
                src="{embed_src}"
                title="{title}"
                data-description="{description}"
                data-upload-date="{upload_date}"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                referrerpolicy="strict-origin-when-cross-origin"
                allowfullscreen
              ></iframe>
            </div>
            <a
              href="{watch_href}"
              target="_blank"
              rel="noopener noreferrer"
              class="btn btn-primary btn-block btn-youtube-more"
            >Watch on YouTube</a>
          </div>
        </div>
      </div>

"""

HUBS = {
    "nba.html": {
        "label": "NBA",
        "video_id": "h53wQkd35Uc",
        "title": "Deni Avdija Is REALLY Good., Robi Report",
        "description": "Featured NBA analysis: Deni Avdija Is REALLY Good. From Robi Report on YouTube.",
        "upload_date": "2026-11-01T00:00:00+00:00",
        "schema": True,
    },
    "wnba.html": {
        "label": "WNBA",
        "video_id": "ZvxRpJmdR3A",
        "title": "The Seattle Storm Have A Serious Rebounding Problem, Robi Report",
        "description": "Featured WNBA analysis and commentary from Robi Report.",
        "upload_date": "2024-09-05T00:00:00+00:00",
        "schema": True,
    },
    "nfl.html": {
        "label": "NFL",
        "video_id": "Ztguwlw6bNk",
        "title": "Making The OBVIOUS Case That Baker Mayfield IS The MVP!, Robi Report",
        "description": "Making the obvious case that Baker Mayfield is the MVP, NFL analysis from Robi Report.",
        "upload_date": "2025-01-12T00:00:00+00:00",
        "schema": True,
        "schema_graph": True,
        "second_video": {
            "video_id": "Hv8c9dhZPTg",
            "title": "The Ravens Are TERRIBLE And We ALL Know Why, Robi Report",
            "description": "Why the Baltimore Ravens struggled and what it means for the season, NFL analysis from Robi Report.",
            "upload_date": "2024-12-03T00:00:00+00:00",
        },
    },
    # Official channels: prefer uploads playlists (UU…) for auto-updating latest embeds.
    # UFC/Soccer use the newest single video that is actually embeddable when the
    # channel's absolute latest upload (or uploads playlist head) is blocked.
    "ufc.html": {
        "label": "UFC",
        "video_id": "mE6p7KFirPU",
        "title": "Garry vs Prates was a BANGER #ufcshorts, UFC",
        "description": "Featured UFC video from the official UFC YouTube channel.",
        "upload_date": "2026-12-02T17:00:09+00:00",
        "schema": True,
    },
    "boxing.html": {
        "label": "Boxing",
        "video_id": "G94nhOxMSwg",
        "uploads_playlist": "UUurvRE5fGcdUgCYWgh-BDsg",
        "title": "\"They've picked the wrong guy!\" Ben Shalom explains why he's backing Jeamie TKV to beat Justis Huni, DAZN Boxing",
        "description": "Latest upload from the official DAZN Boxing YouTube channel.",
        "upload_date": "2026-12-02T21:00:16+00:00",
        "schema": True,
    },
    "soccer.html": {
        "label": "Soccer",
        "video_id": "gXKuwoX_DNM",
        "title": "Imposible de atrapar. 💙❤️, LaLiga",
        "description": "Featured LaLiga video from the official LaLiga YouTube channel.",
        "upload_date": "2026-12-02T22:21:21+00:00",
        "schema": True,
    },
    "mlb.html": {
        "label": "MLB",
        "video_id": "KI8TazY9YVw",
        "uploads_playlist": "UUoLrcjPV5PbUrUyXq5mjc_A",
        "title": "MLB Players vs Cricket Stars (MLBx Mumbai), MLB",
        "description": "Latest upload from the official MLB YouTube channel.",
        "upload_date": "2026-12-01T01:00:10+00:00",
        "schema": True,
    },
}

ROCKETS_BLOCK_START = '<div class="widget widget-videos">'
ROCKETS_EMBED = "e8KPKNIxEmE"


def widget_fields(cfg: dict) -> dict:
    fields = dict(cfg)
    playlist = cfg.get("uploads_playlist")
    video_id = cfg["video_id"]
    if playlist:
        fields["embed_src"] = f"https://www.youtube.com/embed/videoseries?list={playlist}"
        fields["schema_embed_url"] = fields["embed_src"]
    else:
        fields["embed_src"] = f"https://www.youtube.com/embed/{video_id}"
        fields["schema_embed_url"] = fields["embed_src"]
    fields["watch_href"] = f"https://www.youtube.com/watch?v={video_id}"
    return fields


def replace_featured_block(text: str, cfg: dict) -> str:
    start = text.find(ROCKETS_BLOCK_START)
    if start == -1:
        # Insert before League Shortcuts when no featured widget exists yet.
        marker = '<div class="widget">\n        <div class="widget-header">League Shortcuts</div>'
        idx = text.find(marker)
        if idx == -1:
            return text
        block = FEATURED_WIDGET.format(**widget_fields(cfg))
        return text[:idx] + block + text[idx:]
    # End after first widget-videos closes (League Shortcuts follows).
    end = text.find('<div class="widget-header">League Shortcuts</div>', start)
    if end == -1:
        return text
    end = text.rfind('<div class="widget">', start, end)
    if end == -1:
        return text
    block = FEATURED_WIDGET.format(**widget_fields(cfg))
    return text[:start] + block + text[end:]


def schema_single(cfg: dict) -> str:
    fields = widget_fields(cfg)
    vid = cfg["video_id"]
    return f"""{{
  "@context": "https://schema.org",
  "@type": "VideoObject",
  "name": "{cfg['title']}",
  "description": "{cfg['description']}",
  "uploadDate": "{cfg['upload_date']}",
  "thumbnailUrl": "https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
  "embedUrl": "{fields['schema_embed_url']}",
  "contentUrl": "https://www.youtube.com/watch?v={vid}",
  "publisher": {{
    "@type": "Organization",
    "name": "Robi Report",
    "logo": {{
      "@type": "ImageObject",
      "@id": "https://robireport.com/#brand-logo",
      "url": "https://robireport.com/assets/images/emerald-r-logo.png",
      "contentUrl": "https://robireport.com/assets/images/emerald-r-logo.png",
      "width": 1024,
      "height": 1024,
      "caption": "Robi Report — emerald R mark on white"
    }}
  }}
}}"""


def schema_nfl(cfg: dict) -> str:
    v1 = cfg["video_id"]
    v2 = cfg["second_video"]["video_id"]
    s2 = cfg["second_video"]
    return f"""{{
  "@context": "https://schema.org",
  "@graph": [
    {{
      "@type": "VideoObject",
      "name": "{cfg['title']}",
      "description": "{cfg['description']}",
      "uploadDate": "{cfg['upload_date']}",
      "thumbnailUrl": "https://i.ytimg.com/vi/{v1}/hqdefault.jpg",
      "embedUrl": "https://www.youtube.com/embed/{v1}",
      "contentUrl": "https://www.youtube.com/watch?v={v1}",
      "publisher": {{
        "@type": "Organization",
        "name": "Robi Report",
        "logo": {{
          "@type": "ImageObject",
          "@id": "https://robireport.com/#brand-logo",
          "url": "https://robireport.com/assets/images/emerald-r-logo.png",
          "contentUrl": "https://robireport.com/assets/images/emerald-r-logo.png",
          "width": 1024,
          "height": 1024,
          "caption": "Robi Report — emerald R mark on white"
        }}
      }}
    }},
    {{
      "@type": "VideoObject",
      "name": "{s2['title']}",
      "description": "{s2['description']}",
      "uploadDate": "{s2['upload_date']}",
      "thumbnailUrl": "https://i.ytimg.com/vi/{v2}/hqdefault.jpg",
      "embedUrl": "https://www.youtube.com/embed/{v2}",
      "contentUrl": "https://www.youtube.com/watch?v={v2}",
      "publisher": {{
        "@type": "Organization",
        "name": "Robi Report",
        "logo": {{
          "@type": "ImageObject",
          "@id": "https://robireport.com/#brand-logo",
          "url": "https://robireport.com/assets/images/emerald-r-logo.png",
          "contentUrl": "https://robireport.com/assets/images/emerald-r-logo.png",
          "width": 1024,
          "height": 1024,
          "caption": "Robi Report — emerald R mark on white"
        }}
      }}
    }}
  ]
}}"""


def update_schema(text: str, filename: str, cfg: dict) -> str:
    marker = '<script type="application/ld+json" id="robi-video-schema">'
    start = text.find(marker)
    body = schema_nfl(cfg) if cfg.get("schema_graph") else schema_single(cfg)
    if start == -1:
        canon = text.find('<link rel="canonical"')
        if canon == -1:
            return text
        endline = text.find("\n", canon)
        insert = f'\n  <script type="application/ld+json" id="robi-video-schema">\n{body}\n</script>'
        return text[:endline] + insert + text[endline:]
    start += len(marker)
    end = text.find("</script>", start)
    if end == -1:
        return text
    return text[:start] + "\n" + body + "\n" + text[end:]


def main() -> None:
    for filename, cfg in HUBS.items():
        path = ROOT / filename
        text = path.read_text(encoding="utf-8")
        if ROCKETS_EMBED not in text and filename == "nba.html":
            # Still refresh schema/widget from cfg when rockets override is absent.
            pass
        text = replace_featured_block(text, cfg)
        if cfg.get("schema"):
            text = update_schema(text, filename, cfg)
        path.write_text(text, encoding="utf-8")
        print("updated", filename)


if __name__ == "__main__":
    main()
