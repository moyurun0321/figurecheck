from __future__ import annotations

from xml.sax.saxutils import escape

from figurecheck import __build_timestamp__
from figurecheck.web.lessons import LESSONS, promo_metadata, video_metadata
from figurecheck.web.science_guides import science_guide_slugs, science_image_paths
from figurecheck.web.tutorials import tutorial_image_paths, tutorial_slugs
from figurecheck.web.tools import tool_slugs


PUBLIC_ORIGIN = "https://figurecheck.app"


def _last_modified_date() -> str:
    return (
        f"{__build_timestamp__[0:4]}-{__build_timestamp__[4:6]}-"
        f"{__build_timestamp__[6:8]}"
    )


def _video_entry(path: str) -> str:
    slug = path.removeprefix("/tutorial/")
    if path != "/" and slug not in LESSONS:
        return ""
    video = promo_metadata() if path == "/" else video_metadata(slug)
    return (
        "    <video:video>\n"
        f"      <video:thumbnail_loc>{escape(video['thumbnailUrl'])}</video:thumbnail_loc>\n"
        f"      <video:title>{escape(video['name'])}</video:title>\n"
        f"      <video:description>{escape(video['description'])}</video:description>\n"
        f"      <video:content_loc>{escape(video['contentUrl'])}</video:content_loc>\n"
        "    </video:video>\n"
    )


def sitemap_xml() -> bytes:
    image_paths = tutorial_image_paths()
    science_images = science_image_paths()
    pages = [
        (
            "/",
            "1.0",
            "weekly",
            ["/static/examples/scientific-scatter-plot-with-error-bars.png"],
        ),
        ("/app", "0.9", "weekly", []),
        ("/tutorial", "0.9", "monthly", []),
        ("/tools", "0.9", "monthly", []),
        ("/science", "0.9", "monthly", []),
        ("/about", "0.6", "monthly", []),
        ("/validation", "0.8", "weekly", []),
        ("/stats", "0.5", "daily", []),
        ("/changelog", "0.6", "weekly", []),
    ]
    pages.extend(
        (f"/tutorial/{slug}", "0.8", "monthly", [image_paths[slug]] if slug in image_paths else [])
        for slug in tutorial_slugs()
    )
    pages.extend((f"/tools/{slug}", "0.9", "monthly", []) for slug in tool_slugs())
    pages.extend(
        (f"/science/{slug}", "0.8", "monthly", [science_images[slug]])
        for slug in science_guide_slugs()
    )
    last_modified = _last_modified_date()
    entries = "".join(
        "  <url>\n"
        f"    <loc>{escape(PUBLIC_ORIGIN + path)}</loc>\n"
        f"    <lastmod>{last_modified}</lastmod>\n"
        f"    <changefreq>{change_frequency}</changefreq>\n"
        f"    <priority>{priority}</priority>\n"
        + "".join(
            "    <image:image>\n"
            f"      <image:loc>{escape(PUBLIC_ORIGIN + image_path)}</image:loc>\n"
            "    </image:image>\n"
            for image_path in images
        )
        + _video_entry(path)
        + "  </url>\n"
        for path, priority, change_frequency, images in pages
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" '
        'xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n'
        f"{entries}"
        "</urlset>\n"
    ).encode("utf-8")


def robots_txt() -> bytes:
    return (
        "User-agent: *\n"
        "Allow: /\n"
        f"Sitemap: {PUBLIC_ORIGIN}/sitemap.xml\n"
    ).encode("utf-8")
