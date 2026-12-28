"""Self-hosted video lessons shared by the local and WSGI web servers."""
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from html import escape
from http import HTTPStatus
from pathlib import Path

from figurecheck.web.private_workspaces import script_tag


_ROOT = Path(__file__).with_name("static") / "lessons"
LESSONS = json.loads((_ROOT / "index.json").read_text(encoding="utf-8"))
MEDIA_PATH = "/static/lessons/"
PROMO = "FigureCheck-Promo-3.mp4"
PORTRAIT = "FigureCheck-Vertical-3.mp4"
COVER = "FigureCheck-Cover-3.jpg"
DEMO = json.loads((_ROOT / "demo.json").read_text(encoding="utf-8"))
DEMO_CAPTIONS = PROMO.replace(".mp4", ".vtt")
DEMO_DATA = "Cart-motion.csv"
_PREVIOUS_DEMO = ("FigureCheck-Promo-2.mp4", "FigureCheck-Vertical-2.mp4", "FigureCheck-Cover.jpg")
STEP_SECONDS = 7
RECORDING_DATE = "2026-12-14T18:00:00+09:00"
MEDIA_REVISION = RECORDING_DATE[:10].replace("-", "")


def video_catalog() -> bytes:
    return json.dumps(LESSONS, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _captions(slug: str) -> bytes:
    def time(seconds):
        return f"00:{seconds // 60:02}:{seconds % 60:02}.000"

    cues = ["WEBVTT"]
    if slug == PROMO.removesuffix(".mp4"):
        lines = [(at, text) for at, _, text in DEMO["chapters"]]
        end = DEMO["seconds"]
    else:
        lines = [(i * STEP_SECONDS, step["text"]) for i, step in enumerate(LESSONS[slug]["steps"])]
        end = len(lines) * STEP_SECONDS
    for (start, line), (stop, _) in zip(lines, lines[1:] + [(end, "")]):
        cues.append(f"{time(start)} --> {time(stop)}\n{escape(line, quote=False)}")
    return ("\n\n".join(cues) + "\n").encode("utf-8")


def video_shelf(slugs: tuple[str, ...], *, practice=False) -> str:
    """Small poster links work without JS and only fetch a movie when played."""
    videos = []
    for slug in slugs:
        title = escape(LESSONS[slug]["title"])
        url = f"/tutorial/{slug}"
        action = (
            f'<form method="post" action="/tutorial/start"><button name="slug" value="{slug}" type="submit">'
            f'Try example <span data-phone-icon="open"></span></button></form>'
            if practice else f'<a href="{url}">Read guide <span data-phone-icon="next"></span></a>'
        )
        videos.append(f"""
          <article class="video-pick">
            <a class="watch-pick" href="{url}#watch" data-lesson="{slug}" aria-label="Watch {title}">
              <div class="video-cover"><img src="{MEDIA_PATH}{slug}.jpg?v={MEDIA_REVISION}" width="960" height="540" loading="lazy" alt="">
                <span class="play-time"><span data-phone-icon="start"></span>0:{duration(slug):02d}</span></div>
              <strong>{title}</strong>
            </a>
            {action}
          </article>""")
    return '<div class="watch-shelf">' + "".join(videos) + "</div>"


@dataclass(frozen=True)
class MediaResponse:
    status: HTTPStatus
    headers: dict[str, str]
    path: Path | None = None
    offset: int = 0
    captions: bytes = b""

    def chunks(self) -> Iterator[bytes]:
        if self.captions:
            yield self.captions
        if self.path is None:
            return
        remaining = int(self.headers["Content-Length"])
        with self.path.open("rb") as stream:
            stream.seek(self.offset)
            while remaining:
                block = stream.read(min(65536, remaining))
                if not block:
                    break
                remaining -= len(block)
                yield block


def media_response(path: str, byte_range: str = "") -> MediaResponse:
    filename = path.removeprefix(MEDIA_PATH)
    slug, _, extension = filename.rpartition(".")
    if extension == "vtt" and (slug in LESSONS or filename == DEMO_CAPTIONS):
        text = _captions(slug)
        return MediaResponse(HTTPStatus.OK, {
            "Content-Type": "text/vtt; charset=utf-8", "Content-Length": str(len(text)),
            "Cache-Control": "public, max-age=3600", "X-Content-Type-Options": "nosniff",
        }, captions=text)
    types = {"jpg": "image/jpeg", "mp4": "video/mp4"}
    if filename == DEMO_DATA:
        types["csv"] = "text/csv; charset=utf-8"
    elif filename not in (PROMO, PORTRAIT, COVER, *_PREVIOUS_DEMO) and (slug not in LESSONS or extension not in types):
        return MediaResponse(HTTPStatus.NOT_FOUND, {"Content-Length": "0"})
    asset = _ROOT / f"{slug}.{extension}"
    if not asset.is_file():
        return MediaResponse(HTTPStatus.NOT_FOUND, {"Content-Length": "0"})
    size = asset.stat().st_size
    headers = {
        "Content-Type": types[extension],
        "X-Content-Type-Options": "nosniff",
        "Accept-Ranges": "bytes",
        "Cache-Control": "public, max-age=86400",
    }
    status = HTTPStatus.OK
    first, last = 0, size - 1
    # Browsers probe MP4 support with short ranges and seek with open-ended ones.
    match = re.fullmatch(r"bytes=([0-9]{0,20})-([0-9]{0,20})", byte_range.strip())
    if match and any(match.groups()):
        start, end = match.groups()
        if start:
            first = int(start)
            if end:
                last = min(int(end), last)
        else:
            first = max(0, size - int(end))
        if first > last:
            return MediaResponse(
                HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE,
                {"Content-Range": f"bytes */{size}", "Content-Length": "0"},
            )
        headers["Content-Range"] = f"bytes {first}-{last}/{size}"
        status = HTTPStatus.PARTIAL_CONTENT
    headers["Content-Length"] = str(last - first + 1)
    return MediaResponse(status, headers, asset, first)


def duration(slug: str) -> int:
    return STEP_SECONDS * len(LESSONS[slug]["steps"])


def promo_metadata() -> dict[str, str]:
    base = "https://figurecheck.app" + MEDIA_PATH
    return {
        "@type": "VideoObject",
        "name": "How fast is the cart? A FigureCheck walkthrough",
        "description": "Graph cart measurements, add error bars, interpret a linear fit and residuals, and export a PDF and project.",
        "contentUrl": base + PROMO,
        "thumbnailUrl": base + COVER,
        "duration": f"PT{DEMO['seconds']}S",
        "uploadDate": "2026-12-28T19:15:00+09:00",
        "inLanguage": "en",
    }


def video_metadata(slug: str) -> dict[str, object]:
    lesson = LESSONS[slug]
    base = f"https://figurecheck.app{MEDIA_PATH}{slug}"
    return {
        "@type": "VideoObject",
        "name": lesson["title"],
        "description": " ".join(step["text"] for step in lesson["steps"]),
        "contentUrl": base + ".mp4",
        "thumbnailUrl": base + ".jpg",
        "duration": f"PT{duration(slug)}S",
        "uploadDate": RECORDING_DATE,
        "hasPart": [
            {"@type": "Clip", "name": step["name"], "startOffset": i * STEP_SECONDS,
             "endOffset": (i + 1) * STEP_SECONDS, "url": f"https://figurecheck.app/tutorial/{slug}?step={i + 1}#watch"}
            for i, step in enumerate(lesson["steps"])
        ],
        "inLanguage": "en",
    }


def video_player(slug: str) -> str:
    if slug not in LESSONS:
        return ""
    lesson = LESSONS[slug]
    title = escape(lesson["title"])
    base = MEDIA_PATH + slug
    buttons = []
    transcript = []
    for index, step in enumerate(lesson["steps"]):
        seconds = index * STEP_SECONDS
        name = escape(step["name"])
        buttons.append(
            f'<button type="button" data-seek="{seconds}" aria-controls="lesson-video">'
            f'<span>0:{seconds:02d}</span>{name}</button>'
        )
        transcript.append(f'<li><strong>{name}.</strong> {escape(step["text"])}</li>')
    return f"""
      <div class="lesson" id="watch">
        <video id="lesson-video" data-recording="{slug}" width="1280" height="720" aria-label="{title}"
               poster="{base}.jpg?v={MEDIA_REVISION}" src="{base}.mp4?v={MEDIA_REVISION}" controls preload="none" playsinline>
          <track kind="captions" label="English" srclang="en" src="{base}.vtt?v={MEDIA_REVISION}">
          <a href="{base}.mp4?v={MEDIA_REVISION}">Watch {title}</a>
        </video>
        <p class="lesson-instruction" hidden></p>
        <div class="lesson-chapters" role="group" aria-label="Jump to a step" hidden>
          {''.join(buttons)}
        </div>
        <div class="lesson-links">
          <details>
            <summary>Video transcript</summary>
            <ol>{''.join(transcript)}</ol>
          </details>
          <a href="{base}.mp4?v={MEDIA_REVISION}" download>Download MP4</a>
        </div>
      </div>
      {script_tag()}
        (() => {{
          const video = document.getElementById("lesson-video");
          const chapters = document.querySelector(".lesson-chapters");
          const instruction = document.querySelector(".lesson-instruction");
          const transcript = document.querySelectorAll(".lesson-links li");
          const steps = Array.from(chapters.querySelectorAll("button"));
          let lastStep;
          function markStep() {{
            const active = steps.filter(step => Number(step.dataset.seek) <= video.currentTime).pop();
            if (!active || lastStep === active) return;
            lastStep = active;
            instruction.textContent = transcript[steps.indexOf(active)].textContent;
            instruction.hidden = false;
            for (const step of steps) {{
              if (step === active) step.setAttribute("aria-current", "step");
              else step.removeAttribute("aria-current");
            }}
          }}
          for (const step of steps) {{
            step.addEventListener("click", () => {{
              video.currentTime = Number(step.dataset.seek);
              video.play().catch(() => video.focus());
            }});
          }}
          video.addEventListener("timeupdate", markStep);
          video.addEventListener("play", markStep);
          video.addEventListener("ended", () => document.dispatchEvent(
            new CustomEvent("figurecheck-video-ended", {{detail:"{slug}"}})));
          const stepNumber = Number(new URLSearchParams(location.search).get("step"));
          if (Number.isInteger(stepNumber) && stepNumber > 1 && stepNumber <= steps.length) {{
            video.currentTime = Number(steps[stepNumber - 1].dataset.seek);
          }}
          markStep();
          chapters.hidden = false;
        }})();
      </script>
    """
