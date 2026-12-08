"""Prepare plan-bound Zhihu metadata from observed DOM snapshots; never ingest."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit


DEFAULT_ROOT = Path('/workspace/sites/bizhiproof-tool')
DEFAULT_PLAN = 'data/workflow/runs/feed-20261208T162644Z.plan.json'
SOURCE_KEYS = {
    'zhihu:GalAster:answers': 'galaster',
    'zhihu:he-luo-wu:answers': 'heluowu_answers',
    'zhihu:he-luo-wu:posts': 'heluowu_posts',
}


def instant(value):
    if not isinstance(value, str):
        raise ValueError('An observed timestamp string is required')
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.tzinfo is None:
        raise ValueError('Observed timestamps require an explicit timezone')
    return result


def same_time(left, right):
    return left == right if left is None or right is None else instant(left) == instant(right)


def endpoint(value):
    parsed = urlsplit(value)
    if (parsed.scheme != 'https' or parsed.username or parsed.password
            or parsed.port not in (None, 443)):
        raise ValueError('Require a canonical HTTPS source URL')
    return parsed.hostname, parsed.path.rstrip('/')


def item_identity(row, kind):
    host, path = endpoint(row['url'])
    pattern = r'/question/([0-9]+)/answer/([0-9]+)' if kind == 'answer' else r'/p/([0-9]+)'
    match = re.fullmatch(pattern, path)
    expected_host = 'www.zhihu.com' if kind == 'answer' else 'zhuanlan.zhihu.com'
    if not match or host != expected_host:
        raise ValueError('A card URL does not identify the expected Zhihu item kind')
    return 'zhihu:' + kind + ':' + match.groups()[-1]


def prepare_source(root, plan, source_id, raw, evidence):
    """Return a validated batch/report while keeping all project files read-only."""
    root = Path(root).resolve()
    sys.path.insert(0, str(root))
    from bizhiproof.cli import read_sources, read_state
    from bizhiproof.model import ingest_document, validate_state
    from tools.prepare_intake import convert

    if source_id not in SOURCE_KEYS or plan.get('workflow') != 'feed':
        raise ValueError('Use one of the three saved Zhihu discovery sources')
    source = next(x for x in plan['plan']['sources'] if x['id'] == source_id)
    action = next(x for x in plan['actions'] if x.get('target_id') == source_id)
    if action['purpose'] != 'discovery' or action['collection_id'] != plan['run_id']:
        raise ValueError('The saved action is not this Feed discovery action')
    kind = source['kinds'][0]
    cutoff = instant(source['window_start'])
    started, top, finished = [instant(evidence[k]) for k in ('started_at', 'top_observed_at', 'finished_at')]
    if not started <= top <= finished or top < instant(source['window_end']):
        raise ValueError('Actual source chronology must cover the frozen requested end')
    status, reached = evidence['status'], evidence['reached_boundary']
    if status not in {'complete', 'partial', 'blocked', 'failed'} or type(reached) is not bool:
        raise ValueError('Invalid source status or boundary flag')
    if (status == 'complete' and not reached) or (status in {'blocked', 'failed'} and reached):
        raise ValueError('Source status contradicts the observed boundary')
    notes = evidence.get('notes', '').strip()
    if not notes:
        raise ValueError('Actual source and boundary observations need notes')
    snapshots = raw if isinstance(raw, list) else raw.get('snapshots', [raw])
    if not isinstance(snapshots, list):
        raise ValueError('Raw input must contain an array of adapter snapshots')
    observed, occurrences = {}, 0
    snapshot_times = []
    for snapshot in snapshots:
        if endpoint(snapshot['url']) != endpoint(source['url']):
            raise ValueError('Snapshot is not from the exact planned profile tab')
        checked = instant(snapshot['observed_at'])
        snapshot_times.append(checked)
        if not top <= checked <= finished or not isinstance(snapshot.get('items'), list):
            raise ValueError('Snapshot times or item list do not match actual source evidence')
        for row in snapshot['items']:
            identity = item_identity(row, kind)
            if not isinstance(row.get('title'), str) or not row['title'].strip():
                raise ValueError('An observed card title is required')
            times = [instant(row[k]) for k in ('published_at', 'edited_at') if row.get(k)]
            if row.get('published_at') and row.get('edited_at') and instant(row['edited_at']) < instant(row['published_at']):
                raise ValueError('Source edit time precedes publication')
            occurrences += 1
            if identity not in observed or checked >= observed[identity][1]:
                observed[identity] = (row, checked, snapshot['observed_at'], max(times) if times else None)
    if snapshot_times and min(snapshot_times) != top:
        raise ValueError('Top observation time must match the first actual source snapshot')
    if reached:
        boundary = evidence.get('boundary', {})
        boundary_at = instant(boundary.get('observed_at'))
        if not top <= boundary_at <= finished:
            raise ValueError('Boundary observation is outside the source check')
        if boundary.get('kind') == 'older_item':
            identity = item_identity(boundary, kind)
            match = observed.get(identity)
            if not match or match[3] is None or match[3] >= cutoff:
                raise ValueError('Boundary card must be observed with publication and edit before the frozen cutoff')
            for field in ('published_at', 'edited_at'):
                if field in boundary and not same_time(boundary[field], match[0].get(field)):
                    raise ValueError('Boundary metadata differs from its observed card')
        elif boundary.get('kind') == 'explicit_end':
            if endpoint(boundary.get('url', '')) != endpoint(source['url']):
                raise ValueError('An explicit end must identify the exact source tab')
        else:
            raise ValueError('Complete coverage needs an observed older card or explicit source end')
    if status in {'failed', 'blocked'} and observed:
        raise ValueError('Retain successful earlier rows as a partial result, not a failed empty attempt')
    state, sources = read_state(root), read_sources(root)
    counters, wanted, selected = Counter(), [], []
    author_id = source_id.split(':')[1]
    for identity, (row, checked, observed_at, latest) in observed.items():
        if latest is not None and latest < cutoff:
            counters['outside_window'] += 1
            continue
        existing = state['items'].get(identity)
        if existing and existing['author']['id'] != author_id:
            raise ValueError('Observed profile contradicts an existing creator identity: ' + identity)
        edit = row.get('edited_at')
        if edit and same_time(edit, row.get('published_at')):
            edit = None
        reason = 'new'
        if existing:
            previous = existing.get('edited_at') or existing.get('published_at')
            newer_edit = bool(edit and (not previous or instant(edit) > instant(previous)))
            metadata_changed = (row['title'] != existing['title']
                                or bool(row.get('published_at') and not same_time(row['published_at'], existing.get('published_at'))))
            if not newer_edit and not metadata_changed:
                counters['unchanged_known'] += 1
                continue
            reason = 'newer_edit' if newer_edit else 'metadata_change'
        counters[reason] += 1
        wanted.append(row)
        selected.append({'id': identity, 'url': row['url'], 'reason': reason,
                         'observed_at': observed_at, 'published_at': row.get('published_at'),
                         'edited_at': edit})
    key = SOURCE_KEYS[source_id]
    days = max(1, math.ceil((top - cutoff).total_seconds() / 86400))
    converted, unresolved = convert({'observed_at': evidence['top_observed_at'],
                                    'collection_id': plan['run_id'], key: wanted,
                                    'source_coverage': {key: {'status': status, 'reached_boundary': reached, 'notes': notes}}}, days=days)
    if unresolved or len(converted) != 1:
        raise ValueError('Metadata conversion left unresolved observations')
    batch = converted[0][1]
    batch['run'].update({'id': action['ingest_run_id'], 'source_id': source_id,
                         'collection_id': action['collection_id'], 'purpose': action['purpose'],
                         'started_at': evidence['started_at'], 'finished_at': evidence['finished_at'],
                         'coverage': {'window_start': source['window_start'],
                                      'window_end': evidence['top_observed_at'],
                                      'reached_boundary': reached, 'notes': notes}})
    selected_by_id = {row['id']: row for row in selected}
    for item in batch['items']:
        identity = item_identity(item, kind)
        item['observed_at'] = selected_by_id[identity]['observed_at']
        existing = state['items'].get(identity)
        if existing:
            item['url'], item['author'] = existing['url'], existing['author']
    dry_state, changes = ingest_document(state, batch, sources=sources)
    validate_state(dry_state)
    report = {'source_id': source_id, 'run_id': action['ingest_run_id'],
              'collection_id': action['collection_id'], 'source_status': status,
              'raw_snapshots': len(snapshots), 'raw_occurrences': occurrences,
              'unique_observed': len(observed), 'selected_items': len(batch['items']),
              'selection_counts': dict(counters), 'dry_run_changes': changes,
              'coverage': batch['run']['coverage'], 'selected': selected,
              'canonical_mutated': False}
    return batch, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=DEFAULT_ROOT)
    parser.add_argument('--plan', type=Path)
    parser.add_argument('--source-id', choices=SOURCE_KEYS, required=True)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    for destination in (args.output, args.report):
        if destination.resolve().is_relative_to(root):
            parser.error('Output must stay outside the canonical project')
        if destination.exists():
            parser.error('Preserve existing prepared output; select a new path')
    load = lambda path: json.loads(path.read_text(encoding='utf-8'))
    plan_path = args.plan or root / DEFAULT_PLAN
    batch, report = prepare_source(root, load(plan_path), args.source_id, load(args.raw), load(args.evidence))
    report['input_sha256'] = {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                              for path in (args.raw, args.evidence, plan_path)}
    for destination, document in ((args.output, batch), (args.report, report)):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(document, ensure_ascii=True, indent=2) + '\n', encoding='ascii')
    print(json.dumps({k: v for k, v in report.items() if k not in {'selected', 'input_sha256'}}, ensure_ascii=True))


if __name__ == '__main__':
    main()
