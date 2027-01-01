"""Local end-to-end test with a synthetic researcher. Requires Chrome and Node Playwright."""
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread
from unittest.mock import patch
from wsgiref.simple_server import make_server, WSGIRequestHandler


class Quiet(WSGIRequestHandler):
    def log_message(self, *args):
        pass


def research(question, history, lesson, mode, summary, image, **options):
    if question.startswith("Use graph code"):
        if options.get("stage") == "explain":
            return {"answer": "The band shows the middle half of the observations."}
        assert options.get("stage") == "plan" and "Trips" in summary and not options.get("research")
        return dict(answer="Review the shaded band.", next="propose", tools=[], cells=[], series=[], export="",
                    edits=[dict(field="plot_code", value='ax.axhspan(np.percentile(y,25),np.percentile(y,75),alpha=0.2)')])
    if question.startswith("Find population") and not options.get("research"):
        return {"answer": "[WEB_REQUIRED]"}
    assert options.get("research") and not summary and not image
    if question.startswith(("Compare days", "Find population")):
        import time
        activity = options["activity"]
        activity.item({"type": "web_search_call", "status": "completed",
                       "action": {"sources": [{"url": "https://www.example.org/private-path?q=omitted"}]}})
        time.sleep(1.7)
        return {"answer": "Data [1]\n\n| Region | Count |\n|---|---:|\n| North | 9 |\n| South | 13 |",
                "sources": [{"title": "Test", "url": "https://example.org/test"}]}
    if question.startswith("On the same"):
        return {"answer": "Local or all flights?", "clarify": True}
    if question.startswith("all flights"):
        text = ("Flight counts [1]\n\n| Year | Flights [1] |\n|---|---:|\n"
                "| 2022 | 12.0 (preliminary) |\n| 2021 | 15 |\n| 2020 | 9 |")
    else:
        text = "Trip counts [1]\n\n| Year | Trips |\n|---|---:|\n| 2020 | 35 |\n| 2021 | 43 |\n| 2022 | 58 |"
    return {"answer": text, "sources": [{"title": "Synthetic test series", "url": "https://example.org/test"}]}


def main():
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "src"))
    os.environ.update(RENDER_GIT_BRANCH="dev", OPENAI_API_KEY="mock-only",
                      FIGURECHECK_SUPABASE_URL="https://example.supabase.co",
                      FIGURECHECK_SUPABASE_PUBLISHABLE_KEY="sb_publishable_test",
                      FIGURECHECK_AI_LIMIT_DATABASE_URL="postgresql://localhost:1/disabled")
    from figurecheck.web import ai_access, help_chat, wsgi

    with (patch.object(ai_access, "_web_user", return_value="synthetic"),
          patch.object(ai_access, "_limit", return_value=True),
          patch.object(help_chat, "_reserve", return_value=True),
          patch.object(help_chat, "_ask", side_effect=research),
          make_server("127.0.0.1", 0, wsgi.application, handler_class=Quiet) as server):
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            env = {**os.environ, "FIGURECHECK_PREVIEW": f"http://127.0.0.1:{server.server_port}"}
            subprocess.run(["node", "frontend/tests/web-series.browser.cjs"], cwd=root, env=env, check=True, timeout=100)
            subprocess.run(["node", "frontend/tests/graph-guide.browser.cjs"], cwd=root, env=env, check=True, timeout=100)
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
