"""Atomic, rolling AI allowances. No prompts, workspace IDs, IPs or tokens are stored."""
from __future__ import annotations

from contextlib import closing
from hashlib import sha256
import logging
import os
import secrets
from pathlib import Path
import sqlite3
from time import time

_DAY = 86_400
_logger = logging.getLogger(__name__)
# (logical bucket, account or service, per minute, per rolling 24 hours)
Rule = tuple[str, str, int, int]


def _bucket(action, subject):
    return sha256((action + ":" + subject).encode()).hexdigest()


def _windows(connection, rules, now):
    connection.execute("DELETE FROM attempts WHERE charged_at <= ?", (now - _DAY,))
    pending = []
    for action, subject, minute, day in rules:
        bucket = _bucket(action, subject)
        daily, recent = connection.execute(
            "SELECT count(*), count(*) FILTER (WHERE charged_at > ?) FROM attempts WHERE bucket = ?",
            (now - 60, bucket),
        ).fetchone()
        if daily >= day or recent >= minute:
            return False
        pending.append((bucket, now))
    connection.executemany("INSERT INTO attempts (bucket, charged_at) VALUES (?, ?)", pending)
    return True


def _local(rules):
    path = Path(os.environ.get("FIGURECHECK_AI_LIMIT_DB") or Path.home() / ".figurecheck" / "allowances.sqlite3")
    if not path.is_absolute() or path.is_symlink():
        return False
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with closing(sqlite3.connect(path, timeout=2)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS attempts (bucket TEXT NOT NULL, charged_at REAL NOT NULL)")
        db.execute("CREATE INDEX IF NOT EXISTS by_bucket ON attempts(bucket, charged_at)")
        db.execute("CREATE INDEX IF NOT EXISTS by_time ON attempts(charged_at)")
        return _windows(db, rules, time())


def _shared(url, rules):
    import psycopg

    options = {}
    if not url:
        # Use separate fields: credentials must never appear in URLs or exception messages.
        if os.getenv("FIGURECHECK_SUPABASE_URL", "").rstrip("/") != "https://hlmtvesvjaxnjeqartos.supabase.co":
            return False
        options = dict(host="aws-0-ap-northeast-1.pooler.supabase.com", port=6543, dbname="postgres",
                       user="figurecheck_usage.hlmtvesvjaxnjeqartos",
                       password=os.environ["FIGURECHECK_AI_LIMIT_PASSWORD"])
    buckets = [_bucket(action, subject) for action, subject, _, _ in rules]
    try:
        with psycopg.connect(url, connect_timeout=4, sslmode="verify-full", sslrootcert=os.getenv(
            "FIGURECHECK_AI_LIMIT_CA", "system"
        ), prepare_threshold=None, autocommit=True, **options) as db:
            return db.execute(
                "SELECT figurecheck_private.claim_ai_allowance(%s::text[], %s::integer[], %s::integer[])",
                (buckets, [r[2] for r in rules], [r[3] for r in rules]),
            ).fetchone()[0] is True
    except psycopg.Error:
        # Never log connection strings or server-supplied details.
        raise OSError("AI storage unavailable") from None


def reserve(*rules: Rule) -> bool:
    try:
        url = os.environ.get("FIGURECHECK_AI_LIMIT_DATABASE_URL", "").strip()
        if url or os.environ.get("FIGURECHECK_AI_LIMIT_PASSWORD"):
            return _shared(url, rules)
        if os.getenv("FIGURECHECK_REQUIRE_SHARED_AI_LIMITS") == "1" or os.getenv("RENDER"):
            return False
        return _local(rules)
    except (OSError, ImportError, ValueError, sqlite3.Error):
        _logger.error("AI allowance check failed. No provider request was authorized.")
        return False


def check_shared_store():
    """Boot probe uses an isolated bucket and no real user's allowance or model calls."""
    if not (os.getenv("FIGURECHECK_AI_LIMIT_DATABASE_URL") or os.getenv("FIGURECHECK_AI_LIMIT_PASSWORD")):
        return False
    test = ("probe", secrets.token_hex(16), 1, 1)
    return reserve(test) and not reserve(test)
