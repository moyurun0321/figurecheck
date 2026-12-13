# FigureCheck Liquid Glass Integration

The MIT-licensed source in `vendor/liquid-glass/` is copied unchanged from the
official https://liquidglass.onemorethink.dev/r/liquid-glass.json registry.
The upstream license is included. FigureCheck's adapter lives in `src/`.

Build with `pnpm install --frozen-lockfile` followed by `pnpm build`.
The checked-in production assets in `src/figurecheck/web/static/glass/` are
self-hosted by both Python web servers. Node is a build dependency only;
the deployed server remains Python/Gunicorn, not Next.js.

The adapter preserves native form fields, names, data values, existing event
handlers, and spreadsheet elements. React owns only the added optical layers
and enhanced controls. Missing WebGL2 keeps the readable CSS fallback.

The layout follows the upstream screen guide: large layout panels remain plain,
flat control backgrounds use tinted material, dropdowns retain their documented
48 px height, and text fields use the 40 px GlassInput without the detached
clear button. Scrolling dialogs use theme-aware CSS frost to prevent extra
scrollbars from the optical canvas. Long checklists keep native controls.
Custom button hosts and dual-bound range controls still use the upstream
GlassLayer, while existing tab markup uses its documented GlassLens adapter.
These are progressive enhancements, not a full React rewrite of the application.

Run `pnpm test` for the adapter's DOM regressions and `pnpm check` for TypeScript.
The DOM tests exercise the real React adapter with GPU-only components stubbed;
they cover slider lifecycle/idle behavior, structural discovery, and text commits.
Browser checks are still required for actual rendering and pointer interactions.

With Playwright and Chrome installed, run
`node tests/workspace.browser.cjs http://127.0.0.1:8765` against a running local
web server after building. This uses a fresh profile, an intercepted AI response
and a synthetic CSV, exercising preview, revision, graph creation, autocomplete,
recalculation, sorting, undo and reload on desktop and phone layouts. It never
uses a provider key or sends data to a third party.
