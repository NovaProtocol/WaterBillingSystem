from __future__ import annotations

import logging
import os
import sqlite3
import sys
import tempfile
import threading
from datetime import datetime, timezone

_LOG_DIR = os.environ.get("LOG_DIR", "/var/log/app")
_PRUNE_LIMIT = 5000
_local = threading.local()


def log_dir() -> str:
    """The directory the sqlite sinks live in, after checking it can be written.

    `/var/log/app` is a named volume in the deployment. Docker gives a new volume the
    ownership of the image's directory but keeps whatever an existing volume already
    has, so a volume first created by an older image stays root-owned and this
    unprivileged process cannot write a byte of it. The sink then raised once per
    service and request logging was silently absent in production. Falling back keeps
    the feature working; the volume is used again the moment its ownership is fixed.
    """
    global _LOG_DIR
    candidates = [_LOG_DIR, os.path.join(tempfile.gettempdir(), "wbs-logs")]
    for candidate in candidates:
        try:
            os.makedirs(candidate, exist_ok=True)
            probe = os.path.join(candidate, ".write-probe")
            with open(probe, "w", encoding="utf-8"):
                pass
            os.unlink(probe)
        except OSError:
            continue
        if candidate != _LOG_DIR:
            sys.stderr.write(
                f"WARNING: {_LOG_DIR} is not writable by this process, log sinks use "
                f"{candidate} instead\n"
            )
            _LOG_DIR = candidate
        return candidate
    return _LOG_DIR


def _get_db(name: str) -> sqlite3.Connection:
    if not hasattr(_local, "conn") or _local.conn is None:
        path = os.path.join(log_dir(), f"logs_{name}.db")
        conn = sqlite3.connect(path, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute(
            """CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                level TEXT NOT NULL,
                logger TEXT NOT NULL,
                message TEXT NOT NULL,
                traceback TEXT,
                method TEXT,
                path TEXT,
                status_code INTEGER,
                remote_addr TEXT,
                container TEXT
            )"""
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_logs_level ON logs(level)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs(timestamp)")
        _local.conn = conn
    return _local.conn


class SQLiteLogHandler(logging.Handler):
    def __init__(self, name: str):
        super().__init__()
        self.name = name
        self._sink_name = name
        self._disabled_reason: str | None = None

    def emit(self, record: logging.LogRecord) -> None:
        if self._disabled_reason is not None:
            return
        try:
            conn = _get_db(self._sink_name)
            ts = (
                datetime.fromtimestamp(record.created, tz=timezone.utc).strftime(
                    "%Y-%m-%dT%H:%M:%S.%f"
                )[:-3]
                + "Z"
            )
            tb = None
            if record.exc_info and record.exc_info[0]:
                tb = self.format(record)

            extra = getattr(record, "http", {})
            conn.execute(
                """INSERT INTO logs (timestamp, level, logger, message, traceback,
                                    method, path, status_code, remote_addr, container)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    ts,
                    record.levelname,
                    record.name,
                    record.getMessage(),
                    tb,
                    extra.get("method"),
                    extra.get("path"),
                    extra.get("status_code"),
                    extra.get("remote_addr"),
                    extra.get("container"),
                ),
            )
            conn.execute(
                f"DELETE FROM logs WHERE id NOT IN (SELECT id FROM logs ORDER BY id DESC LIMIT {_PRUNE_LIMIT})"
            )
            conn.commit()
        except Exception as e:
            # A log sink that raises must not cost a traceback per record: an
            # unwritable /var/log/app turned every line into ~50 lines of noise
            # and buried the real failures. Report it once, then stay quiet.
            self._disabled_reason = f"{type(e).__name__}: {e}"
            sys.stderr.write(
                f"WARNING: {self.name} log sink disabled, {_LOG_DIR} is not writable "
                f"by this process ({self._disabled_reason}). Container stdout logging "
                f"is unaffected.\n"
            )


def attach_sqlite_logging(name: str) -> None:
    log_dir()
    handler = SQLiteLogHandler(name)
    handler.setFormatter(logging.Formatter("%(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)


def query_logs(
    service: str | None = None,
    level: str | None = None,
    q: str | None = None,
    limit: int = 200,
    offset: int = 0,
) -> list[dict]:
    import glob

    pattern = os.path.join(log_dir(), f"logs_{service or '*'}.db")
    files = sorted(glob.glob(pattern))
    results: list[dict] = []

    for path in files:
        svc = os.path.splitext(os.path.basename(path))[0].replace("logs_", "", 1)
        try:
            conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            parts = [
                "SELECT id, timestamp, level, logger, message, traceback, "
                "method, path, status_code, remote_addr, container FROM logs"
            ]
            wheres: list[str] = []
            params: list = []
            if level:
                wheres.append("level = ?")
                params.append(level.upper())
            if q:
                wheres.append("message LIKE ?")
                params.append(f"%{q}%")
            if wheres:
                parts.append("WHERE " + " AND ".join(wheres))
            parts.append("ORDER BY id DESC LIMIT ? OFFSET ?")
            params.extend([limit, offset])
            for row in conn.execute(" ".join(parts), params).fetchall():
                results.append(
                    {
                        "service": svc,
                        "id": row[0],
                        "timestamp": row[1],
                        "level": row[2],
                        "logger": row[3],
                        "message": row[4],
                        "traceback": row[5],
                        "method": row[6],
                        "path": row[7],
                        "status_code": row[8],
                        "remote_addr": row[9],
                        "container": row[10],
                    }
                )
            conn.close()
        except Exception as e:
            logging.getLogger("api").exception(f"Failed to query logs from {path}: {e}")

    return results
