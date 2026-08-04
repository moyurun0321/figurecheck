from __future__ import annotations

from xml.sax.saxutils import escape

from figurecheck import __build_timestamp__
from figurecheck.web.tutorials import tutorial_slugs


PUBLIC_ORIGIN = "https://figurecheck.app"


def _last_modified_date() -> str:
    return (
        f"{__build_timestamp__[0:4]}-{__build_timestamp__[4:6]}-"
        f"{__build_timestamp__[6:8]}"
    )


def sitemap_xml() -> bytes:
    pages = [("/", "1.0", "weekly")]
    pages.extend((f"/tutorial/{slug}", "0.8", "monthly") for slug in tutorial_slugs())
    last_modified = _last_modified_date()
    entries = "".join(
        "  <url>\n"
        f"    <loc>{escape(PUBLIC_ORIGIN + path)}</loc>\n"
        f"    <lastmod>{last_modified}</lastmod>\n"
        f"    <changefreq>{change_frequency}</changefreq>\n"
        f"    <priority>{priority}</priority>\n"
        "  </url>\n"
        for path, priority, change_frequency in pages
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}"
        "</urlset>\n"
    ).encode("utf-8")


def robots_txt() -> bytes:
    return (
        "User-agent: *\n"
        "Allow: /\n"
        f"Sitemap: {PUBLIC_ORIGIN}/sitemap.xml\n"
    ).encode("utf-8")
