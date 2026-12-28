"""Atomic, rolling AI allowances. No prompts, workspace IDs, IPs or tokens are stored."""
from __future__ import annotations

from contextlib import closing
from contextvars import ContextVar
from math import ceil
from hashlib import sha256
import logging
import os
import secrets
from pathlib import Path
import sqlite3
from time import time

from figurecheck.web.deployment import PRODUCTION_PROJECT, staging, staging_database_ready

_WINDOW = 5 * 3600
_wait = ContextVar("ai_wait", default=0)
_logger = logging.getLogger(__name__)
# (logical bucket, account or service, per minute, per rolling five hours)
Rule = tuple[str, str, int, int]


def _bucket(action, subject):
    return sha256((action + ":" + subject).encode()).hexdigest()


def limit_message():
    seconds = _wait.get()
    if not seconds:
        return "FigureCheck couldn't check AI availability. Please try again shortly."
    minutes = ceil(seconds / 60)
    hours, minutes = divmod(minutes, 60)
    parts = [f"{n} {unit}{'s' if n != 1 else ''}" for n, unit in
             ((hours, "hour"), (minutes, "minute")) if n]
    return "You've reached a FigureCheck usage limit. Try again in " + " ".join(parts) + "."


def _windows(connection, rules, now, *, shared=False, units=1):
    table, mark = ("figurecheck_private.ai_attempts", "%s") if shared else ("attempts", "?")
    # Shared RLS permits pruning only after 24h, independently of the usage window.
    connection.execute(f"DELETE FROM {table} WHERE charged_at <= {mark}", (now - 86400,))
    limits = {_bucket(a, s): (minute, total) for a, s, minute, total in rules}
    slots = ", ".join([mark] * len(limits))
    timestamps = {key: [] for key in limits}
    for key, stamp in connection.execute(
        f"SELECT bucket, charged_at FROM {table} WHERE bucket IN ({slots}) "
        f"AND charged_at > {mark} ORDER BY charged_at DESC", (*limits, now - _WINDOW)
    ):
        timestamps[key].append(stamp)
    wait = 0
    for key, (minute, total) in limits.items():
        stamps = timestamps[key]
        for size, span in ((minute, 60), (total, _WINDOW)):
            # Reserve every unit together, waiting for enough of the newest entries to expire.
            if units > size:
                return False
            if len(stamps) + units > size:
                wait = max(wait, stamps[size - units] + span - now)
    if wait > 0:
        _wait.set(ceil(wait))
        return False
    with closing(connection.cursor()) as cursor:
        cursor.executemany(f"INSERT INTO {table} (bucket, charged_at) VALUES ({mark}, {mark})",
                           [(key, now) for key in limits for _ in range(units)])
    return True


def _local(rules, units):
    path = Path(os.environ.get("FIGURECHECK_AI_LIMIT_DB") or Path.home() / ".figurecheck" / "allowances.sqlite3")
    if not path.is_absolute() or path.is_symlink():
        return False
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with closing(sqlite3.connect(path, timeout=2)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS attempts (bucket TEXT NOT NULL, charged_at REAL NOT NULL)")
        db.execute("CREATE INDEX IF NOT EXISTS by_bucket ON attempts(bucket, charged_at)")
        db.execute("CREATE INDEX IF NOT EXISTS by_time ON attempts(charged_at)")
        return _windows(db, rules, time(), units=units)


class _StoreFailure(ConnectionError):
    """Only ever carry a fixed error category, never a server message."""


def _failure_category(error):
    """Match known client failures, never echo connection strings or server messages."""
    state = getattr(error, "sqlstate", None)
    if state in ("28000", "28P01", "42501", "42883", "42P01", "3F000", "42702", "25000", "57014"):
        return state
    detail = str(error).lower()
    for word, category in (
        ("certificate", "certificate"), ("ssl", "tls"), ("password", "authentication"),
        ("tenant", "pooler-user"), ("authentication", "authentication"), ("role", "role"),
        ("timeout", "timeout"), ("timed out", "timeout"), ("refused", "refused"),
        ("resolve", "dns"), ("name resolution", "dns"), ("unreachable", "network"),
        ("permission denied", "permission"), ("does not exist", "missing-object"),
        ("connection closed", "closed"),
    ):
        if word in detail:
            return category
    return "database"


def _shared(url, rules, units=1):
    import psycopg

    options = {}
    trust = "system"
    if not url:
        # Use separate fields: credentials must never appear in URLs or exception messages.
        if os.getenv("FIGURECHECK_SUPABASE_URL", "").rstrip("/") != f"https://{PRODUCTION_PROJECT}.supabase.co":
            raise OSError("wrong-project")
        trust = str(Path(__file__).resolve().parents[3] / "deploy/supabase-root-2021.crt")
        options = dict(host="aws-0-ap-northeast-1.pooler.supabase.com", port=6543, dbname="postgres",
                       user=f"figurecheck_usage.{PRODUCTION_PROJECT}",
                       password=os.environ["FIGURECHECK_AI_LIMIT_PASSWORD"])
    try:
        with psycopg.connect(url, connect_timeout=4, sslmode="verify-full", sslrootcert=os.getenv(
            "FIGURECHECK_AI_LIMIT_CA", trust
        ), prepare_threshold=None, autocommit=False, **options) as db:
            # Serialize with older workers using the existing claim function's lock.
            db.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
            db.execute("SELECT pg_catalog.pg_advisory_xact_lock(81913, 231)")
            now = db.execute("SELECT extract(epoch FROM clock_timestamp())::float8").fetchone()[0]
            return _windows(db, rules, now, shared=True, units=units)
    except psycopg.Error as exc:
        raise _StoreFailure(_failure_category(exc)) from None


def reserve(*rules: Rule, units: int = 1) -> bool:
    _wait.set(0)
    if staging() and not staging_database_ready():
        return False
    if type(units) is not int or units not in (1, 2):
        return False
    try:
        url = os.environ.get("FIGURECHECK_AI_LIMIT_DATABASE_URL", "").strip()
        if url or os.environ.get("FIGURECHECK_AI_LIMIT_PASSWORD"):
            return _shared(url, rules, units)
        if os.getenv("FIGURECHECK_REQUIRE_SHARED_AI_LIMITS") == "1" or os.getenv("RENDER"):
            return False
        return _local(rules, units)
    except (OSError, ImportError, ValueError, sqlite3.Error):
        _logger.error("AI allowance check failed. No provider request was authorized.")
        return False


def check_shared_store():
    """Boot probe uses an isolated bucket and no real user's allowance or model calls."""
    if staging() and not staging_database_ready():
        _logger.error("AI store probe: separate staging database required.")
        return False
    url = os.environ.get("FIGURECHECK_AI_LIMIT_DATABASE_URL", "").strip()
    if not (url or os.getenv("FIGURECHECK_AI_LIMIT_PASSWORD")):
        _logger.error("AI store probe: not configured.")
        return False
    rules = [("probe", secrets.token_hex(16), 1, 1)]
    try:
        # A connection failure on the second query is not proof that the quota worked.
        return _shared(url, rules) and not _shared(url, rules)
    except _StoreFailure as exc:
        _logger.error("AI store probe: %s.", exc)
    except ImportError:
        _logger.error("AI store probe: driver unavailable.")
    except (OSError, ValueError):
        _logger.error("AI store probe: configuration.")
    return False
