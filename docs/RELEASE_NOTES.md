# FigureCheck v1.2.1 Release Notes

Build timestamp: `20260814-104351`

FigureCheck v1.2.1 improves discovery and first-use performance for the public website.

- Added focused scientific graph maker, curve-fitting, and uncertainty calculator pages.
- Made tutorials lightweight and cacheable without loading workspace or account code.
- Added the new tool pages to the sitemap and homepage navigation.
- Added conversion analytics hooks and optional Google Search Console verification.
- Improved homepage search metadata and free-software structured data.

## Release highlights

- Adds dedicated guides for cubic B-spline fitting, polynomial degree selection, Fourier fitting, and exponential-versus-power-law fitting.
- Answers common fit-selection questions with limitations, residual checks, reporting guidance, and internal links.
- Gives every new guide a tailored editable dataset and step-by-step FigureCheck tour.
- Adds descriptive spline and Fourier example images for tutorial and image-search discovery.
- Extends Article metadata and tutorial search terms with page-specific scientific topics.
- Adds every new public guide and its images to the generated sitemap automatically.

## Data safety

Every project continues to use separate browser and cloud autosaves, preserved pre-update recovery copies, SHA-256 integrity checks, backward-compatible schema restoration, and non-destructive database migration guards. See `docs/DATA_SAFETY.md` for the full policy and limitations.

## Distribution note

The public web application and local source use v1.2.1. The Windows desktop package remains a separate artifact and must be rebuilt and signed before distributing v1.2.1 as an executable.
