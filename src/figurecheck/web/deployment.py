"""Server-side environment boundaries for the Render staging service."""
import os
from urllib.parse import unquote


PRODUCTION_PROJECT = "hlmtvesvjaxnjeqartos"


def staging() -> bool:
    # Never infer permissions from a request's Host header or query parameters.
    return (os.getenv("RENDER_SERVICE_NAME") == "figurecheck-dev"
            or os.getenv("RENDER_GIT_BRANCH") == "dev")


def staging_database_ready() -> bool:
    url = os.getenv("FIGURECHECK_AI_LIMIT_DATABASE_URL", "").strip()
    return bool(url) and PRODUCTION_PROJECT not in unquote(url).lower()
