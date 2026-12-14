from __future__ import annotations

import os


bind = f"0.0.0.0:{os.getenv('PORT', '10000')}"
worker_class = "gthread"
workers = 1
threads = int(os.getenv("FIGURECHECK_WEB_THREADS", "4"))
timeout = int(os.getenv("FIGURECHECK_REQUEST_TIMEOUT", "180"))
graceful_timeout = 30
keepalive = 5
accesslog = "-"
# Omit query strings and referrers: they can include private figure settings and session IDs.
access_log_format = "%(m)s %(U)s %(s)s %(L)s"
errorlog = "-"
capture_output = True


def post_worker_init(worker):
    if os.getenv("OPENAI_API_KEY"):
        from figurecheck.web.ai_limits import check_shared_store
        if check_shared_store():
            worker.log.info("FigureCheck: shared AI allowance check passed.")
        else:
            worker.log.error("FigureCheck: shared AI allowance check unavailable. Check storage configuration.")
