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
