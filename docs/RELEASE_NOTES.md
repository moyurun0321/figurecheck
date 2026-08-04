# FigureCheck v0.19.0 Release Notes

Build timestamp: `20260804-122711`

FigureCheck v0.19.0 expands the public learning centre, adds indexable scientific example
images, and makes the web interface follow the browser's system light or dark preference.

## Release highlights

- `/tutorial` is now a dedicated learning-centre hub rather than a redirect.
- Six new practical guides cover error bars, logarithmic axes, curve-fit selection,
  responsible outlier review, independent group comparisons, and publication-ready figures.
- Five reproducible Matplotlib examples use descriptive filenames, meaningful alternative text,
  nearby captions, fixed dimensions, and stable public PNG URLs.
- Tutorial pages include canonical URLs, descriptions, Open Graph metadata, and Article or
  CollectionPage structured data.
- `sitemap.xml` lists every stable tutorial route and uses Google's image-sitemap namespace for
  the public example images.
- System theme now follows the browser's light or dark preference while respecting a saved
  explicit Light or Dark setting.
- Dynamic analysis sessions remain `noindex` so uploaded filenames, controls, and session URLs
  are not presented as public search pages.
- Automated coverage verifies every tutorial, image response, metadata block, sitemap entry,
  theme behavior, and path-safety rule.

## Distribution note

The public web application and local source use v0.19.0. The Windows package remains the most
recent separately built desktop artifact until v0.19.0 is rebuilt and signed.
