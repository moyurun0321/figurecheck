# Recording FigureCheck lessons

Each lesson pairs an editable example with a 28-second recording, a poster, a transcript
and four seven-second chapters. The server supplies captions and the search catalog.
Viewers do not need Node or FFmpeg. The player uses a local progress value per lesson
and recording revision, not the user's project data.

## Refresh a lesson

Use a disposable local server with the normal Python dependencies and prebuilt browser
assets. No cloud credentials or AI key is needed. Rebuild the browser bundle first if
you changed the frontend source. Use Chrome, FFmpeg with libx264 and AAC, and Node with
Playwright and @napi-rs/canvas available to the scripts. The current captures use Windows,
Segoe UI, a 1376 by 860 viewport, light mode and 1.5 device scale.

From the repository root, run the server in one terminal:

```powershell
python -m figurecheck.web.app --no-browser --port 8820
```

In another terminal, point NODE_PATH at a development installation or install a local
toolchain under the ignored output directory:

```powershell
npm install --prefix output/lesson-tools --no-save playwright@1.62.1 @napi-rs/canvas@0.1.100
$env:NODE_PATH = (Resolve-Path output/lesson-tools/node_modules).Path
node scripts/record-lessons.cjs average-trials
node scripts/render-lessons.cjs average-trials
node frontend/tests/first-run.browser.cjs http://127.0.0.1:8820
```

- Pass several slugs separated by spaces or omit them to process all lessons.
- Set FIGURECHECK_PREVIEW to another local origin (no trailing slash) or FIGURECHECK_BROWSER
  to another installed Playwright channel if needed. The recorder rejects non-local servers
  and blocks third-party requests. It uses disposable projects and synthetic measurements.
- The first script drives the real editor, writing frames and a timing file to
  `output/walkthroughs/<slug>/`. Check failure.png if an action times out.
- For faster visual review, set STILLS=1 when rendering. This updates the public poster
  and generates preview images beside the timing file. Unset STILLS to encode the video.
  The renderer checks the text height and decodes the finished MP4 before publishing it
  to `src/figurecheck/web/static/lessons/`. Check that each focus area and cursor matches
  its action, and that the final chart and numbers match the example.
- When adding a lesson, update `static/lessons/index.json`, the example and guide in
  `walkthroughs.py` or `tutorials.py`, the tutorial topic, the recorder scenario and the
  renderer cover definition. Set FIGURECHECK_BOOTSTRAP=1 only for the first capture if its
  poster does not exist. Update RECORDING_DATE in `lessons.py` when recordings change.
- Verify the index, captions, chapter links, media range requests, metadata and sitemap
  with `python -m pytest tests/test_web_wsgi.py`. Check phone and desktop playback.
  Commit the lessons, not the intermediate captures.

## Refresh the homepage demo

Use the same local server and tools. Run `node scripts/record-demo.cjs` and then
`node scripts/render-demo.cjs` from the repository root. The demo uses Cart-motion.csv
in the lessons folder. Its demo.json drives the on-screen text, captions and chapter links.
The renderer copies the 84-second stereo instrumental in `scripts/cart-demo-score.m4a`
into both versions without re-encoding it. Match the music length if the timing changes.
Check both landscape and portrait MP4 files, the poster and chapter seeking. Leave the
working frames in the ignored output/demo directory.
