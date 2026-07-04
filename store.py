"""Persistence for Provenance Guard.

Two JSON files (see planning.md persistence decision):
  - audit_log.json    : append-only list of every event (classify + appeal).
  - content_store.json : content_id -> latest decision/status (for lookups).
"""

import json
import os
import threading

_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIT_LOG_PATH = os.path.join(_DIR, "audit_log.json")
CONTENT_STORE_PATH = os.path.join(_DIR, "content_store.json")

_lock = threading.Lock()


def _read(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError):
        return default


def _write(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)


def append_log(entry):
    """Append one event to the audit log."""
    with _lock:
        log = _read(AUDIT_LOG_PATH, [])
        log.append(entry)
        _write(AUDIT_LOG_PATH, log)


def get_log(limit=None):
    """Return audit-log entries, most recent last. Optional tail limit."""
    log = _read(AUDIT_LOG_PATH, [])
    if limit is not None:
        return log[-limit:]
    return log


def save_content(content_id, record):
    with _lock:
        store = _read(CONTENT_STORE_PATH, {})
        store[content_id] = record
        _write(CONTENT_STORE_PATH, store)


def get_content(content_id):
    return _read(CONTENT_STORE_PATH, {}).get(content_id)


def update_content_status(content_id, status, extra=None):
    """Flip a content item's status; merge in optional fields. Returns record."""
    with _lock:
        store = _read(CONTENT_STORE_PATH, {})
        record = store.get(content_id)
        if record is None:
            return None
        record["status"] = status
        if extra:
            record.update(extra)
        store[content_id] = record
        _write(CONTENT_STORE_PATH, store)
        return record
