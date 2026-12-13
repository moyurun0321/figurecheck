"""Self-hosted video lessons shared by the local and WSGI web servers."""
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from html import escape
from http import HTTPStatus
from pathlib import Path


_ROOT = Path(__file__).with_name("static") / "lessons"
LESSONS = json.loads((_ROOT / "index.json").read_text(encoding="utf-8"))
MEDIA_PATH = "/static/lessons/"
PROMO = "FigureCheck-Promo-2.mp4"
PORTRAIT = "FigureCheck-Vertical-2.mp4"
COVER = "FigureCheck-Cover.jpg"
STEP_SECONDS = 7
PUBLISHED = "2026-12-12T19:50:10+09:00"


@dataclass(frozen=True)
class MediaResponse:
    status: HTTPStatus
    headers: dict[str, str]
    path: Path | None = None
    offset: int = 0

    def chunks(self) -> Iterator[bytes]:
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
    types = {"jpg": "image/jpeg", "mp4": "video/mp4"}
    if filename not in (PROMO, PORTRAIT, COVER) and (slug not in LESSONS or extension not in types):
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
        "name": "FigureCheck in 28 seconds",
        "description": "Plot a dataset, fit a curve, inspect a residual and export the result in FigureCheck.",
        "contentUrl": base + PROMO,
        "thumbnailUrl": base + COVER,
        "duration": "PT28S",
        "uploadDate": "2026-12-13T11:18:27+09:00",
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
        "uploadDate": PUBLISHED,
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
        <video id="lesson-video" width="1280" height="720" aria-label="{title}"
               poster="{base}.jpg" src="{base}.mp4" controls preload="none" playsinline>
          <a href="{base}.mp4">Watch {title}</a>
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
          <a href="{base}.mp4" download>Download MP4</a>
        </div>
      </div>
      <script>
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
          const stepNumber = Number(new URLSearchParams(location.search).get("step"));
          if (Number.isInteger(stepNumber) && stepNumber > 1 && stepNumber <= steps.length) {{
            video.currentTime = Number(steps[stepNumber - 1].dataset.seek);
          }}
          markStep();
          chapters.hidden = false;
        }})();
      </script>
    """
