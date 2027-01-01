from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import replace
from http import HTTPStatus
from io import BytesIO
from typing import Any
from urllib.parse import parse_qs
import json
import os

from figurecheck.core.data import blank_data_table
from figurecheck.core.formulas import SpreadsheetFormulaError
from figurecheck.core.plotting import create_figure
from figurecheck.web.app import (
    BUILD_TIMESTAMP,
    SESSIONS,
    WEB_VERSION,
    _apply_table_query,
    _create_web_session,
    _create_tutorial_session,
    _first,
    _friendly_error,
    _inspect_figure,
    _max_upload_bytes,
    _max_project_bytes,
    _outlier_action_location,
    _update_fit_exclusions,
    _parse_multipart,
    _plot_rows,
    _preview_spec,
    _draw_preview,
    _write_graph,
    _refresh_figure,
    _read_table_bytes,
    _change_outliers,
    _render_app_page,
    _render_upload_page,
    _restore_response,
    _project_snapshot,
    _save_sheet,
    _settings_from_query,
    _spec_from_query,
    _stats_csv,
    _table_error_location,
    _windows_download_url,
)
from figurecheck.web import ai_access, home, releases, transparency, feedback, workflow, figures, sheet, private_workspaces
from figurecheck.web.persistence_ui import supabase_browser_config
from figurecheck.web import live_code, resource_limits
from figurecheck.web.lessons import MEDIA_PATH, media_response
from figurecheck.web.labs import LABS, PRACTICE, calculate_lab, lab_csv
from figurecheck.web.science_guides import (
    render_about_page,
    render_science_guide,
    render_science_index,
)
from figurecheck.web.seo import robots_txt, sitemap_xml
from figurecheck.web.tutorials import (
    load_example_image,
    render_tutorial_index,
    render_tutorial_page,
)
from figurecheck.web.tools import render_tool_page, render_tools_index
from figurecheck.web.ui import load_favicon_png
from figurecheck.web.appearance import load_glass_asset

StartResponse = Callable[[str, list[tuple[str, str]]], Any]


class UploadTooLargeError(ValueError):
    pass


def _security_headers(content_type: str, cache_control: str) -> list[tuple[str, str]]:
    headers = [
        ("Cache-Control", cache_control),
        ("Referrer-Policy", "strict-origin"),
        ("Cross-Origin-Resource-Policy", "same-origin"),
        ("X-Content-Type-Options", "nosniff"),
        ("X-Frame-Options", "DENY"),
        ("Permissions-Policy", "camera=(), microphone=(self), geolocation=()"),
    ]
    if content_type.startswith("text/html"):
        offline = os.getenv("FIGURECHECK_OFFLINE") == "1"
        public = not offline and not private_workspaces.private_page()
        analytics = " https://*.google-analytics.com https://www.googletagmanager.com" if public else ""
        cloud = supabase_browser_config()["url"] if not offline else ""
        scripts = " https://www.googletagmanager.com" if public else ""
        connect = (analytics + " https://analytics.google.com" if public else "") + (" " + cloud if cloud else "")
        headers.append(("Content-Security-Policy",
                        f"default-src 'self'; img-src 'self' data:{analytics}; style-src 'self' 'unsafe-inline'; "
                        f"script-src 'self' 'nonce-{private_workspaces.nonce()}'{scripts}; script-src-attr 'none'; "
                        f"connect-src 'self'{connect}; form-action 'self'; frame-ancestors 'none'; "
                        "object-src 'none'; base-uri 'none'"))
    return headers


def _response(
    start_response: StartResponse,
    payload: bytes,
    content_type: str,
    *,
    status: HTTPStatus = HTTPStatus.OK,
    filename: str | None = None,
    extra_headers: list[tuple[str, str]] | None = None,
    cache_control: str = "no-store",
) -> Iterable[bytes]:
    headers = [
        ("Content-Type", content_type),
        ("Content-Length", str(len(payload))),
        *_security_headers(content_type, cache_control),
    ]
    if filename:
        headers.append(("Content-Disposition", f'attachment; filename="{filename}"'))
    if extra_headers:
        headers.extend(extra_headers)
    start_response(f"{status.value} {status.phrase}", headers)
    return [payload]


def _redirect(start_response: StartResponse, location: str) -> Iterable[bytes]:
    return _response(
        start_response,
        b"",
        "text/plain; charset=utf-8",
        status=HTTPStatus.SEE_OTHER,
        extra_headers=[("Location", private_workspaces.private_url(location))],
    )


def _request_body(environ: dict[str, Any], limit: int | None = None) -> bytes:
    raw_length = str(environ.get("CONTENT_LENGTH") or "0")
    try:
        content_length = int(raw_length)
    except ValueError as exc:
        raise ValueError("The upload size could not be read.") from exc
    if content_length < 0:
        raise ValueError("Invalid upload size.")
    limit = _max_upload_bytes() if limit is None else limit
    if content_length > limit:
        raise UploadTooLargeError(
            f"That upload is too large. The current limit is {limit // (1024 * 1024)} MB."
        )
    body = environ["wsgi.input"].read(content_length)
    if len(body) != content_length:
        raise ValueError("The upload was interrupted. Please send the full file again.")
    return body


def _session_spec(query: dict[str, list[str]]):
    sid = _first(query, "sid")
    session = SESSIONS.get(sid)
    if not session:
        raise ValueError("The data session has expired. Open the data file again.")
    session = workflow.view(session, query)
    spec = _spec_from_query(session["df"], query, session.get("filename"))
    return {**session, "df": _plot_rows(session["df"], query)}, spec, _settings_from_query(query, session)


def _get(environ: dict[str, Any], start_response: StartResponse) -> Iterable[bytes]:
    path = environ.get("PATH_INFO", "/")
    raw = parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True, max_num_fields=5000)
    try:
        query = figures.expand(SESSIONS, raw)
    except ValueError:
        if path not in {"/", "/app", "/app/"}:
            raise
        query = {"sid": ["expired"]}

    if path.startswith("/static/glass/"):
        asset = load_glass_asset(path.removeprefix("/static/glass/"))
        if asset is None:
            return _response(start_response, b"Not found.", "text/plain; charset=utf-8", status=HTTPStatus.NOT_FOUND)
        return _response(start_response, asset[0], asset[1], cache_control="public, max-age=3600")

    if path == "/sitemap.xml":
        return _response(
            start_response,
            sitemap_xml(),
            "application/xml; charset=utf-8",
            cache_control="public, max-age=300",
        )

    if path == "/robots.txt":
        return _response(
            start_response,
            robots_txt(),
            "text/plain; charset=utf-8",
            cache_control="public, max-age=3600",
        )

    if path == "/healthz":
        payload = json.dumps(
            {"status": "ok", "version": WEB_VERSION, "build": BUILD_TIMESTAMP}
        ).encode("utf-8")
        return _response(start_response, payload, "application/json; charset=utf-8")

    if path in {"/favicon.png", "/favicon.ico"}:
        return _response(
            start_response,
            load_favicon_png(),
            "image/png",
            cache_control="public, max-age=604800",
        )

    if path == "/project.json":
        return _response(start_response, _project_snapshot(query), "application/json; charset=utf-8")

    if path == "/release.json":
        return _response(start_response, releases.release_info(), "application/json; charset=utf-8")

    if path == "/mac":
        return _redirect(start_response, "/app")

    if path == "/mac.sha256":
        # Keep the checksum available for previously downloaded preview copies.
        payload, mime, filename = releases.download(checksum=True, mac=True)
        return _response(start_response, payload, mime, filename=filename)

    if path in {"/windows", "/windows.sha256"}:
        checksum = path == "/windows.sha256"
        download_url = _windows_download_url()
        if not download_url:
            payload, mime, filename = releases.download(checksum)
            return _response(start_response, payload, mime, filename=filename)
        if checksum:
            download_url += ".sha256.txt"
        return _response(
            start_response,
            b"",
            "text/plain; charset=utf-8",
            status=HTTPStatus.FOUND,
            extra_headers=[("Location", download_url)],
        )

    if path.startswith("/examples/") and path.endswith(".csv"):
        slug = path[10:-4]
        if slug not in LABS and slug not in PRACTICE:
            return _response(start_response, b"Not found.", "text/plain", status=HTTPStatus.NOT_FOUND)
        return _response(start_response, lab_csv(slug), "text/csv; charset=utf-8", filename=slug + ".csv")

    if path.startswith("/static/examples/"):
        filename = path.removeprefix("/static/examples/")
        payload = load_example_image(filename)
        if payload is None:
            return _response(
                start_response,
                b"Image not found.",
                "text/plain; charset=utf-8",
                status=HTTPStatus.NOT_FOUND,
            )
        return _response(
            start_response,
            payload,
            "image/png",
            cache_control="public, max-age=31536000, immutable",
        )

    if path == "/tutorial":
        return _response(start_response, render_tutorial_index(), "text/html; charset=utf-8", cache_control="public, max-age=300, stale-while-revalidate=86400")

    if path.startswith("/tutorial/"):
        payload = render_tutorial_page(path.removeprefix("/tutorial/"))
        if payload is None:
            return _response(
                start_response,
                b"Tutorial not found.",
                "text/plain; charset=utf-8",
                status=HTTPStatus.NOT_FOUND,
            )
        return _response(start_response, payload, "text/html; charset=utf-8", cache_control="public, max-age=300, stale-while-revalidate=86400")

    if path == "/tools":
        return _response(start_response, render_tools_index(), "text/html; charset=utf-8", cache_control="public, max-age=300, stale-while-revalidate=86400")

    if path.startswith("/tools/"):
        payload = render_tool_page(path.removeprefix("/tools/"))
        if payload is None:
            return _response(start_response, b"Tool not found.", "text/plain; charset=utf-8", status=HTTPStatus.NOT_FOUND)
        return _response(start_response, payload, "text/html; charset=utf-8", cache_control="public, max-age=300, stale-while-revalidate=86400")

    if path == "/science":
        return _response(start_response, render_science_index(), "text/html; charset=utf-8", cache_control="public, max-age=300, stale-while-revalidate=86400")

    if path.startswith("/science/"):
        payload = render_science_guide(path.removeprefix("/science/"))
        if payload is None:
            return _response(start_response, b"Science guide not found.", "text/plain; charset=utf-8", status=HTTPStatus.NOT_FOUND)
        return _response(start_response, payload, "text/html; charset=utf-8", cache_control="public, max-age=300, stale-while-revalidate=86400")

    if path in {"/validation", "/validation.json", "/changelog", "/changelog/", "/stats", "/stats/"}:
        return _response(start_response, *transparency.document(path))

    if path == "/about":
        return _response(start_response, render_about_page(), "text/html; charset=utf-8", cache_control="public, max-age=300, stale-while-revalidate=86400")

    if path == "/" and home.is_home(query):
        return _response(start_response, home.render(), "text/html; charset=utf-8")

    if path in {"/", "/app", "/app/", "/auth/callback"}:
        sid = _first(query, "sid")
        session = SESSIONS.get(sid)
        if not session:
            settings = _settings_from_query(query)
            payload = _render_upload_page(
                mode=settings.workspace_mode,
                language=settings.language,
                theme=settings.theme,
            )
        else:
            settings = _settings_from_query(query, session)
            session["settings"] = {
                "workspace_mode": settings.workspace_mode,
                "language": settings.language,
                "theme": settings.theme,
                "ui_scale": settings.ui_scale,
                "export_format": settings.export_format,
                "export_dpi": settings.export_dpi,
                "jpeg_quality": settings.jpeg_quality,
            }
            payload = _render_app_page(
                sid, session["df"], query, session.get("filename"), session
            )
        return _response(start_response, payload, "text/html; charset=utf-8")

    if path in {"/plot", "/download"}:
        session, spec, settings = _session_spec(query)
        if path == "/download":
            render_spec = replace(spec, dpi=settings.export_dpi)
            output_format = settings.export_format.casefold()
            matplotlib_format = "jpeg" if output_format == "jpeg" else output_format
        else:
            render_spec = _preview_spec(spec, query)
            matplotlib_format = "png"
        if render_spec.width_px * render_spec.height_px > resource_limits.MAX_PIXELS:
            raise ValueError("Choose a smaller image size, up to 16 megapixels (for example, 4000 by 3000).")
        with resource_limits.RENDER_LOCK:
            fig, _ = create_figure(session["df"], render_spec)
            buffer = BytesIO()
            save_options: dict[str, Any] = {
                "format": matplotlib_format,
                "dpi": render_spec.dpi,
            }
            if matplotlib_format == "jpeg":
                save_options["pil_kwargs"] = {"quality": settings.jpeg_quality}
            try:
                if path == "/download":
                    _write_graph(fig, buffer, save_options)
                else:
                    _draw_preview(fig, buffer)
            finally:
                fig.clear()
        mime = {
            "png": "image/png",
            "jpeg": "image/jpeg",
            "svg": "image/svg+xml",
            "pdf": "application/pdf",
        }[matplotlib_format]
        filename = f"figurecheck-v{WEB_VERSION}-figure.{matplotlib_format}"
        if path == "/download":
            from figurecheck.web.private_workspaces import workspaces
            workspaces.exported()
        return _response(
            start_response,
            buffer.getvalue(),
            mime,
            filename=filename if path == "/download" else None,
        )

    if path == "/analysis.csv":
        session, _, _ = _session_spec(query)
        if not workflow.key(query):
            raise ValueError("Open a linked table first.")
        return _response(start_response, session["df"].to_csv(index=False, float_format="%.15g").encode("utf-8-sig"),
                         "text/csv; charset=utf-8", filename="processed.csv")

    if path == "/code":
        session, spec, _ = _session_spec(query)
        source = workflow.code(session, spec)
        return _response(
            start_response,
            source,
            "text/x-python; charset=utf-8",
            filename=f"figurecheck-v{WEB_VERSION}-plot.py",
        )

    if path == "/stats.csv":
        session, spec, settings = _session_spec(query)
        payload = _stats_csv(session["df"], session.get("filename"), spec, settings)
        return _response(
            start_response,
            payload,
            "text/csv; charset=utf-8",
            filename=f"figurecheck-v{WEB_VERSION}-statistics.csv",
        )

    if path == "/reference-image":
        session = SESSIONS.get(_first(query, "sid"))
        if not session or not session.get("reference"):
            return _response(
                start_response,
                b"Reference graph not found.",
                "text/plain; charset=utf-8",
                status=HTTPStatus.NOT_FOUND,
            )
        return _response(start_response, session["reference"], "image/png")

    return _response(
        start_response,
        b"Page not found.",
        "text/plain; charset=utf-8",
        status=HTTPStatus.NOT_FOUND,
    )


def _ai_response(environ, start_response, path):
    # Write milestones while this request still owns its private workspace scope.
    stream = path == "/help/ask" and "application/x-ndjson" in environ.get("HTTP_ACCEPT", "").split(",")
    write = None

    def progress(message, detail="", *, research=None, site=None):
        nonlocal write
        if write is None:
            mime = "application/x-ndjson; charset=utf-8"
            write = start_response("200 OK", [
                ("Content-Type", mime), ("X-Accel-Buffering", "no"), *_security_headers(mime, "no-store")
            ])
        event = {"progress": message, "detail": detail}
        if site:
            event["site"] = site
        if research is not None:
            event["research"] = research
        write(json.dumps(event).encode() + b"\n")

    try:
        status, payload = ai_access.endpoint(
            path, environ["wsgi.input"], environ.get("CONTENT_LENGTH", "0"),
            environ.get("CONTENT_TYPE", ""), environ.get("HTTP_SEC_FETCH_SITE", ""),
            environ.get("HTTP_AUTHORIZATION", ""),
            progress=progress if stream else None,
            sessions=SESSIONS, read_table=_read_table_bytes, create_session=_create_web_session,
        )
        if status == 200 and path == "/help/ask":
            reply = json.loads(payload)
            if graph := reply.get("graph"):
                url = graph["url"]
                if "?sid=" in url:
                    graph["workspace"] = _first(parse_qs(url.split("?", 1)[1]), "sid")
                    graph["url"] = private_workspaces.private_url(url)
                else:
                    graph["workspace"] = _first(figures.expand(SESSIONS, parse_qs(url.split("?", 1)[1])), "sid")
                payload = json.dumps(reply).encode()
    except Exception:
        if write is None:
            raise
        # Headers are committed. Never append an HTML error page to a chat response.
        status, payload = HTTPStatus.INTERNAL_SERVER_ERROR, b'{"error":"Could not finish this request."}'
    if write is not None:
        return [json.dumps({"status": int(status), "result": json.loads(payload)}).encode() + b"\n"]
    return _response(start_response, payload, "application/json; charset=utf-8", status=status)


def _post(environ: dict[str, Any], start_response: StartResponse) -> Iterable[bytes]:
    path = environ.get("PATH_INFO", "/")
    if path in ai_access.PATHS:
        return _ai_response(environ, start_response, path)
    body = _request_body(
        environ,
        _max_project_bytes() if path in {"/project/restore", "/project/import"} else None,
    )

    if path == "/app":
        query = parse_qs(body.decode("utf-8"), keep_blank_values=True, max_num_fields=5000)
        if not SESSIONS.get(_first(query, "sid")):
            raise ValueError("This workspace is unavailable. Reopen it from Saves.")
        return _redirect(start_response, figures.location(SESSIONS[_first(query, "sid")], query))
    if path == "/analysis":
        return _response(start_response, workflow.request(body, SESSIONS), "application/json")
    if path == "/feedback":
        return _response(start_response, feedback.record(body, environ.get("HTTP_SEC_FETCH_SITE")), "application/json")
    if path == "/inspect":
        return _response(start_response, _inspect_figure(body), "application/json; charset=utf-8")
    if path == "/lab/calculate":
        return _response(start_response, calculate_lab(body), "application/json")
    if path == "/example/preview":
        return _response(start_response, home.preview(body), "application/json; charset=utf-8")

    if path == "/code":
        query = parse_qs(body.decode("utf-8"), keep_blank_values=True, max_num_fields=5000)
        session, spec, _ = _session_spec(query)
        if _first(query, "editor_action") == "python":
            return _response(start_response, workflow.code(session, spec), "text/x-python; charset=utf-8")
        if "editor_source" in query:
            result = {"edits": live_code.edits(spec, _first(query, "editor_source"))}
        else:
            result = {"source": live_code.source(spec)}
        return _response(start_response, json.dumps(result).encode(), "application/json; charset=utf-8")
    if path == "/refresh":
        return _response(start_response, _refresh_figure(body), "application/json; charset=utf-8")

    if path == "/upload":
        files, fields = _parse_multipart(environ.get("CONTENT_TYPE", ""), body)
        if "datafile" not in files:
            raise ValueError("No uploaded data file was found.")
        filename, payload = files["datafile"]
        df = _read_table_bytes(filename, payload)
        _, location = _create_web_session(df, filename, fields)
        return _redirect(start_response, location)

    if path == "/new":
        _, fields = _parse_multipart(environ.get("CONTENT_TYPE", ""), body)
        _, location = _create_web_session(blank_data_table(), "Untitled table", fields)
        return _redirect(start_response, location)

    if path == "/tutorial/start":
        fields = parse_qs(body.decode("utf-8"), keep_blank_values=True, max_num_fields=50000)
        _, location = _create_tutorial_session(_first(fields, "slug"), example=_first(fields, "example") == "1",
                                               edits=_first(fields, "example_y"), inputs=_first(fields, "measurements"))
        return _redirect(start_response, location)

    if path in {"/project/restore", "/project/import"}:
        response = _restore_response(body, independent=path == "/project/import")
        return _response(start_response, response, "application/json; charset=utf-8")
    if path == "/project/snapshot":
        raw = parse_qs(body.decode("utf-8"), keep_blank_values=True, max_num_fields=5000)
        query = figures.expand(SESSIONS, raw)
        for field in ("copy_name", "project_name"):
            if field in raw:
                query[field] = raw[field]
        return _response(start_response, _project_snapshot(query), "application/json; charset=utf-8")

    if path == "/table":
        query = parse_qs(body.decode("utf-8"), keep_blank_values=True, max_num_fields=50000)
        try:
            _, _, location, _ = _apply_table_query(query)
        except (SpreadsheetFormulaError, ValueError) as exc:
            return _redirect(start_response, _table_error_location(query, exc))
        return _redirect(start_response, location)

    if path == "/table/window":
        return _response(start_response, sheet.window(body, SESSIONS), "application/json; charset=utf-8")
    if path == "/table/autosave":
        query = parse_qs(body.decode("utf-8"), keep_blank_values=True, max_num_fields=50000)
        payload = _save_sheet(query)
        return _response(start_response, payload, "application/json; charset=utf-8")

    if path == "/reference":
        files, fields = _parse_multipart(environ.get("CONTENT_TYPE", ""), body)
        session = SESSIONS.get(fields.get("sid", ""))
        if session is None:
            raise ValueError("The data session has expired. Open the data file again.")
        filename, payload = files.get("referencefile", ("", b""))
        if not filename.lower().endswith(".png") or not payload:
            raise ValueError("Choose a PNG reference graph.")
        resource_limits.reference_png(payload)
        SESSIONS.attach_reference(fields["sid"], payload)
        return _response(
            start_response,
            b"Reference graph opened.",
            "text/plain; charset=utf-8",
        )

    if path == "/remove":
        query = parse_qs(body.decode("utf-8"), keep_blank_values=True, max_num_fields=50000)
        sid = _first(query, "sid")
        session = SESSIONS.get(sid)
        if session is None:
            raise ValueError("The data session has expired. Open the data file again.")
        action = _first(query, "outlier_action", "remove_selected")
        if _update_fit_exclusions(query, session):
            return _redirect(start_response, _outlier_action_location(query))
        rows = set(
            session.get("suggested_outlier_rows", ())
            if action == "remove_all"
            else query.get("selected_outlier_rows", [])
        )
        return _redirect(start_response, _change_outliers(session, query, rows))

    if path == "/restore-outliers":
        query = parse_qs(body.decode("utf-8"), keep_blank_values=True, max_num_fields=50000)
        session = SESSIONS.get(_first(query, "sid"))
        if session is None:
            raise ValueError("The data session has expired. Open the data file again.")
        action = _first(query, "outlier_action", "restore_selected")
        rows = None if action == "restore_all" else set(query.get("restore_outlier_rows", []))
        return _redirect(start_response, _change_outliers(session, query, rows, restoring=True))

    return _response(
        start_response,
        b"Page not found.",
        "text/plain; charset=utf-8",
        status=HTTPStatus.NOT_FOUND,
    )


@private_workspaces.secure
def application(environ: dict[str, Any], start_response: StartResponse) -> Iterable[bytes]:
    method = environ.get("REQUEST_METHOD", "GET").upper()
    try:
        path = environ.get("PATH_INFO", "/")
        if method in {"GET", "HEAD"} and path.startswith(MEDIA_PATH):
            result = media_response(path, environ.get("HTTP_RANGE", ""))
            start_response(f"{result.status.value} {result.status.phrase}", list(result.headers.items()))
            return [] if method == "HEAD" else result.chunks()
        if method == "HEAD" and path in {"/", "/app", "/windows", "/windows.sha256", "/mac", "/mac.sha256", "/release.json"}:
            _get(environ, start_response)
            return []
        if method == "GET":
            return _get(environ, start_response)
        if method == "POST":
            return _post(environ, start_response)
        return _response(
            start_response,
            b"Method not allowed.",
            "text/plain; charset=utf-8",
            status=HTTPStatus.METHOD_NOT_ALLOWED,
            extra_headers=[("Allow", "GET, POST")],
        )
    except UploadTooLargeError as exc:
        return _response(
            start_response,
            _render_upload_page(_friendly_error(exc)),
            "text/html; charset=utf-8",
            status=HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
        )
    except Exception as exc:
        path = environ.get("PATH_INFO", "/")
        if method == "GET" and path in {"/plot", "/analysis.csv", "/reference-image", "/download", "/code", "/stats.csv", "/project.json"}:
            return _response(
                start_response,
                _friendly_error(exc).encode("utf-8"),
                "text/plain; charset=utf-8",
                status=HTTPStatus.BAD_REQUEST,
            )
        if method == "POST" and path in {"/project/restore", "/project/import", "/project/snapshot", "/table/window", "/table/autosave", "/inspect", "/feedback", "/analysis", "/code"}:
            payload = json.dumps({"error": _friendly_error(exc)}).encode("utf-8")
            return _response(
                start_response,
                payload,
                "application/json; charset=utf-8",
                status=HTTPStatus.BAD_REQUEST,
            )
        status = HTTPStatus.BAD_REQUEST if method == "POST" else HTTPStatus.INTERNAL_SERVER_ERROR
        return _response(
            start_response,
            _render_upload_page(_friendly_error(exc)),
            "text/html; charset=utf-8",
            status=status,
        )


app = application
