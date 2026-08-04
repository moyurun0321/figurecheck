# FigureCheck v0.16.3 Release Notes

Build timestamp: `20260804-101441`

FigureCheck v0.16.3 adds search-engine discovery files for the public application and tutorial
library.

## Release highlights

- `https://figurecheck.app/sitemap.xml` lists the stable app entry point and all four named
  tutorial pages using canonical HTTPS URLs.
- Sitemap entries are generated from the tutorial registry, so newly registered tutorials can
  be included without maintaining a separate hardcoded page list.
- Every sitemap entry includes the release date, a change frequency, and a priority.
- Temporary sessions, query strings, generated plots, downloads, and statistics exports are not
  included in the sitemap.
- `https://figurecheck.app/robots.txt` allows public crawling and advertises the sitemap URL.

## Distribution note

The public web application and local source use v0.16.3. The Windows package remains the most
recent separately built desktop artifact until v0.16.3 is rebuilt and signed.
