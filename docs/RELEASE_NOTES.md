# FigureCheck release notes

See the [current changelog](https://figurecheck.app/changelog) or its
[source](../src/figurecheck/web/changes.py) for the release timeline.
Append one dated entry per version with the problem, approach and observable result.
The [package metadata](../src/figurecheck/__init__.py) identifies this checkout.

## Archived release: v1.3.1

Build timestamp: `20260901-093608`

FigureCheck v1.3.1 fixes oversized range-update requests while retaining the v1.3 science learning centre.

- Keeps suggested outlier row IDs in the active server session instead of repeating them in every graph URL.
- Prevents range sliders from exceeding the production server's request-line limit on outlier-heavy views.
- Preserves remove-selected and remove-all-suggested outlier behavior.

- Added ten focused guides covering measurement, uncertainty, experimental design, data analysis, and scientific writing.
- Added direct answers, worked examples, common mistakes, authoritative sources, and editable FigureCheck activities.
- Added a searchable, categorized science hub and a transparent editorial-standards page.
- Added Article and breadcrumb structured data, canonical metadata, descriptive images, and automatic sitemap entries.
- Linked the science hub from the homepage, tutorials, and free tools without duplicating existing plotting tutorials.

## Release highlights

- Keeps science concepts separate from product tutorials so visitors can find either an explanation or a workflow quickly.
- Covers accuracy and precision, percentage uncertainty, uncertainty propagation, significant figures, repeated measurements, error-bar choices, linearization, variables, results writing, and figure captions.
- Connects every science guide to an existing editable FigureCheck lesson instead of creating duplicate thin pages.
- Reuses relevant scientific example figures with descriptive alternative text and image-search metadata.
- Documents the editorial method, source policy, scope, and limitations on a dedicated About page.
- Keeps all public learning pages lightweight, responsive, cacheable, and system-theme aware.

## Data safety

Every project continues to use separate browser and cloud autosaves, preserved pre-update recovery copies, SHA-256 integrity checks, backward-compatible schema restoration, and non-destructive database migration guards. See `docs/DATA_SAFETY.md` for the full policy and limitations.

## Distribution note

At this release, the web application and local source used v1.3.1. The Windows desktop package was a separate build.
