"""Bounded views of existing reports; full plans remain available unchanged."""

from __future__ import annotations

import base64
import hashlib
import json

from .safety import ValidationError


SECTIONS = ("sources", "targets", "pending", "discussion_refresh")
MAX_PAGE = 25


def digest(value):
    raw = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def decode_cursor(value):
    if not value:
        return None
    if not isinstance(value, str) or len(value) > 1024:
        raise ValidationError("Invalid compact cursor")
    try:
        result = json.loads(base64.urlsafe_b64decode(value + "=" * (-len(value) % 4)))
    except (ValueError, UnicodeError) as exc:
        raise ValidationError("Invalid compact cursor") from exc
    if (not isinstance(result, dict) or set(result) != {"digest", "section", "offset", "generated_at"}
            or not isinstance(result["digest"], str) or len(result["digest"]) != 64
            or result["section"] not in SECTIONS or type(result["offset"]) is not int
            or result["offset"] < 0 or not isinstance(result["generated_at"], str)):
        raise ValidationError("Invalid compact cursor")
    return result


def cursor_time(value):
    cursor = decode_cursor(value)
    return cursor["generated_at"] if cursor else None


def _limit(value):
    if type(value) is not int or not 1 <= value <= MAX_PAGE:
        raise ValidationError(f"Compact page size must be between 1 and {MAX_PAGE}")
    return value


def _text(value, limit=384):
    if value is None:
        return None
    value = str(value)
    return value if len(value) <= limit else value[:limit] + "..."


def _row(entry):
    result = {key: _text(entry[key]) for key in
              ("id", "platform", "window_start", "window_end", "current_status",
               "last_comments_checked_at", "ai_review_status", "source_body_hash") if key in entry}
    url = entry.get("url")
    if isinstance(url, str) and len(url) <= 512:
        result["url"] = url
    elif url:
        result["url_omitted"] = True
    if "components" in entry:
        result["components"] = [_text(value, 40) for value in entry["components"][:8]]
    if entry.get("comment_policy"):
        result["comment_scope"] = _text(entry["comment_policy"].get("scope"), 40)
    return result


def compact_plan(plan, *, limit=5, section=None, cursor=None):
    """Page one queue, binding the cursor to the complete exact plan."""
    _limit(limit)
    saved = decode_cursor(cursor)
    section = section or (saved["section"] if saved else ("sources" if plan["workflow"] == "feed" else "targets"))
    if section not in SECTIONS:
        raise ValidationError("Unknown compact plan section")
    fingerprint = digest(plan)
    offset = 0
    if saved:
        if saved["digest"] != fingerprint or saved["section"] != section:
            raise ValidationError("Stale plan cursor; inspect the changed plan before resuming")
        offset = saved["offset"]
    entries = plan.get(section, [])
    if offset > len(entries):
        raise ValidationError("Plan cursor exceeds its queue")
    end = min(offset + limit, len(entries))
    next_cursor = None
    if end < len(entries):
        token = {"digest": fingerprint, "section": section, "offset": end,
                 "generated_at": plan["generated_at"]}
        next_cursor = base64.urlsafe_b64encode(json.dumps(token, separators=(",", ":")).encode()).decode().rstrip("=")
    return {"format": "bizhi-compact-plan-v1", "workflow": plan["workflow"],
            "generated_at": plan["generated_at"], "plan_sha256": fingerprint,
            "counts": {key: len(plan.get(key, [])) for key in SECTIONS},
            "known_item_count": len(plan.get("known_item_ids", [])),
            "section": section, "offset": offset, "entries": [_row(row) for row in entries[offset:end]],
            "next_cursor": next_cursor,
            "comment_backlog_required": False,
            "source_check_is_delivery": False}


def compact_status(report, *, limit=5):
    _limit(limit)
    sources = report.get("sources", [])
    return {"format": "bizhi-compact-status-v1",
            **{key: report.get(key) for key in ("updated_at", "items", "runs", "publications",
                                              "component_statuses", "ai_review_statuses")},
            "source_count": len(sources),
            "sources": [{key: _text(value) for key, value in source.items()}
                        for source in sources[:limit]],
            "sources_omitted": max(0, len(sources) - limit)}
