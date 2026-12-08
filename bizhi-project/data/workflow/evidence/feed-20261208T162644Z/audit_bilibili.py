"""Read-only closure audit after all prepared Bilibili supplements are ingested."""

from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


ROOT = Path('/workspace/sites/bizhiproof-tool')
sys.path.insert(0, str(ROOT))
from bizhiproof.model import public_feed, stable_hash, timestamp, validate_state, walk_comments
from bizhiproof.policies import selected_threads
from bizhiproof.storage import atomic_json, load_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--capture-dir', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--ingest-results', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    cap = args.capture_dir
    receipt_path = args.ingest_results or cap / 'bilibili-ingest-results.json'
    output = args.output or cap / 'bilibili-closure-audit.json'
    if not receipt_path.exists():
        print(json.dumps({'status':'pending_ingest_receipt', 'path':str(receipt_path)}))
        return 3
    receipt = load_json(receipt_path)
    report = load_json(cap / 'prepared/prepare-report.json')
    before = load_json(cap / 'browser-input.json')
    targets = load_json(cap / 'prepared/new-targets.json')
    intake = load_json(cap / 'prepared/intake/bilibili.json')
    originals = {entry['id']:load_json(Path(entry['path'])) for entry in report['original_batches']}
    comments = {entry['id']:load_json(Path(entry['path'])) for entry in report['comment_batches']}
    expected_paths = {entry['path'] for key in ('original_batches', 'comment_batches') for entry in report[key]}
    errors = []
    def check(condition, message, identity=None):
        if not condition:
            errors.append({'check':message, **({'id':identity} if identity else {})})
    check(isinstance(receipt, list), 'Ingest receipt must be a completed result array')
    receipt = receipt if isinstance(receipt, list) else []
    check(len(receipt) == len(expected_paths) == 61, 'Exactly 61 supplement results are required')
    check({entry.get('path') for entry in receipt} == expected_paths, 'Receipt paths must match the prepared manifest')
    check(all(isinstance(entry.get('result'), dict) and isinstance(entry['result'].get('changes'), dict)
              and not entry.get('error') for entry in receipt), 'Every supplement receipt must contain a successful ingest result')
    if errors:
        atomic_json(output, {'status':'failed_receipt', 'errors':errors, 'state_written':False})
        print(json.dumps({'status':'failed_receipt', 'errors':errors, 'report':str(output)}, ensure_ascii=True))
        return 1

    state = load_json(args.root / 'data/state.json')
    sources = load_json(args.root / 'config/sources.json')['sources']
    validate_state(state)
    projected = public_feed(state, sources)
    public_items = {item['id']:item for item in projected['items']}
    baseline = {item['id'] for item in before['existing_items']}
    expected_ids = {item['id'] for item in targets}
    expected_kinds = Counter('video' if identity.startswith('bilibili:video:') else 'dynamic' for identity in expected_ids)
    check(len(expected_ids) == 34 and expected_kinds == {'video':17, 'dynamic':17}, 'Expected 17 new videos and 17 new dynamics')
    check(not expected_ids.intersection(baseline), 'Bilibili target IDs must be new relative to the verified baseline')
    check(baseline.issubset(state['items']), 'All pre-feed item identities must remain present')
    check(expected_ids.issubset(state['items']) and expected_ids.issubset(public_items), 'All 34 new IDs must exist canonically and in the public projection')
    runs = {run['id']:run for run in state['runs']}
    expected_runs = [intake] + list(originals.values()) + list(comments.values())
    for batch in expected_runs:
        run = runs.get(batch['run']['id'])
        check(run is not None and run['status'] == batch['run']['status'], 'Canonical run outcome must match its prepared receipt', batch['run']['id'])
    discovery = runs.get(intake['run']['id'], {})
    expected_coverage = deepcopy(intake['run']['coverage'])
    for key in ('window_start', 'window_end'):
        expected_coverage[key] = timestamp(expected_coverage.get(key))
    check(discovery.get('coverage') == expected_coverage, 'Discovery coverage must retain the exact frozen cutoff and actual observed endpoint')
    check(expected_ids.issubset(set(discovery.get('new_ids', discovery.get('discovered_item_ids', []))))
          if 'new_ids' in discovery or 'discovered_item_ids' in discovery else True,
          'Discovery membership must retain all 34 new IDs')

    policy = next(source['comment_policy'] for source in sources if source['id'] == 'bilibili:following')
    allowed = set(policy['authors'])
    check(len(allowed) == 5, 'The configured discussion allowlist must contain exactly five creator UIDs')
    body_counts, comment_counts = Counter(), Counter()
    per_item, root_total, node_total, preview_total = [], 0, 0, 0
    image_total, material_hashes = 0, {}
    for identity in sorted(expected_ids):
        if identity not in state['items'] or identity not in public_items:
            continue
        item, public = state['items'][identity], public_items[identity]
        expected_original = originals[identity]['items'][0]
        body_counts[item['status']['body']] += 1
        check(item['status']['body'] == expected_original['status']['body'], 'Canonical body status must match the observed outcome', identity)
        check(item['status']['images'] == expected_original['status']['images'], 'Canonical image status must match the observed outcome', identity)
        for key in ('body', 'images', 'references'):
            if key in expected_original:
                check(item[key] == expected_original[key], 'Canonical original material must match prepared ' + key, identity)
            check(public[key] == item[key], 'Public projection must preserve canonical ' + key, identity)
        for component, attempt in expected_original.get('attempts', {}).items():
            normalized_attempt = dict(attempt, at=timestamp(attempt['at']))
            check(normalized_attempt in item.get('attempts', {}).get(component, []), 'Original attempt evidence must be recorded', identity)
        image_total += len(item['images'])
        original_material = {'body':public['body'], 'images':public['images'], 'references':public['references']}
        material_hashes[identity] = stable_hash(original_material)
        body_urls = [image['url'] for image in item['images']]
        check(not any('/bfs/activity-plat/' in url or '/bfs/face/' in url for url in body_urls), 'Membership UI icons and avatar images must not be copied as source media', identity)
        check('dyn-blocked-mask' not in item['body']['html'], 'Membership-mask markup must not be copied into original text', identity)
        expected_threads = []
        if identity in comments:
            batch = comments[identity]
            patch = batch['items'][0]
            comment_counts[batch['run']['status']] += 1
            check(item['author']['id'] in allowed, 'Every requested new discussion must have an allowed creator UID', identity)
            check(patch['attempts']['comments'] in item.get('attempts', {}).get('comments', []), 'Comment attempt evidence must be recorded', identity)
            if 'comments' in patch:
                expected_threads = selected_threads(patch['comments']['threads'], patch['comments']['scope'])
                check(item['comments']['threads'] == patch['comments']['threads'], 'Stored acquired discussions must match the prepared snapshot', identity)
                expected_grant = 'config/creator-permissions.json#' + policy['authors'][item['author']['id']]['permission_grant']
                check(item['comments']['reuse']['source'] == expected_grant, 'Copied comments must cite the exact configured grant', identity)
            else:
                check(not item['comments']['threads'], 'A failed initial load must not create synthetic comment content', identity)
        else:
            check(not item['comments']['threads'] and not item.get('attempts', {}).get('comments'), 'No extra discussion acquisition may be introduced', identity)
        check(public['comments']['threads'] == expected_threads, 'Public meaningful floors and default previews must match semantic selection', identity)
        actual_nodes = list(walk_comments(public['comments']['threads']))
        roots, nodes = len(public['comments']['threads']), len(actual_nodes)
        previews = sum(node.get('is_default_preview') is True for node in actual_nodes)
        root_total += roots
        node_total += nodes
        preview_total += previews
        for thread in public['comments']['threads']:
            check(any(node['author']['is_up'] for node in walk_comments([thread]))
                  if public['comments'].get('scope') == 'uploader_selected' else True,
                  'Every selected public floor must contain verified uploader participation', identity)
        per_item.append({'id':identity, 'body_status':item['status']['body'], 'images':len(item['images']),
                         'public_roots':roots, 'public_comments':nodes, 'default_previews':previews})

    check(body_counts == {'ready':22, 'not_applicable':10, 'partial':1, 'blocked':1}, 'The four observed body outcomes must retain their exact counts')
    check(comment_counts == {'partial':25, 'failed':2}, 'The 25 successful partial snapshots and two failures must remain distinct')
    check(root_total == 32, 'Exactly 32 semantically selected uploader-participating floors must be public')
    for item in projected['items']:
        if item['platform'] == 'bilibili' and item['comments']['threads']:
            check(item['author']['id'] in allowed, 'No public Bilibili discussion may fall outside the five UID grants', item['id'])
    blocked = state['items']['bilibili:dynamic:1278598630036471811']
    check(not blocked['body']['html'] and not blocked['images'], 'The membership-gated item must contain no substituted UI body or image')
    dynamics = load_json(cap / 'bilibili-dynamics-raw.json')
    full_raw = next(entry['full_raw'] for entry in dynamics if entry['index'] == 17)
    article = state['items']['bilibili:dynamic:1279106325241921540']
    check(re.sub(r'\s+', '', article['body']['text']) == re.sub(r'\s+', '', full_raw['content_text']), 'The expanded reference article must preserve all captured text')
    check(len(article['references']) == 53, 'The expanded reference article must retain its 53 observed URLs')
    raw_evidence = ['bilibili-listing.json', 'bilibili-listing-snapshots.json', 'bilibili-dynamics-raw.json',
                    'bilibili-videos-raw.json', 'bilibili-comments-raw.json', 'bilibili-video-comments-raw.json',
                    'bilibili-image-reviews.json', 'bilibili-observed-profiles.json']
    decision_evidence = ['bilibili-original-review.json', 'comments-review.json']
    evidence = [{'file':name, 'sha256':hashlib.sha256((cap / name).read_bytes()).hexdigest()}
                for name in raw_evidence + decision_evidence]
    result = {'schema_version':1, 'run_id':report['run_id'], 'audited_at':datetime.now(timezone.utc).isoformat(timespec='seconds'),
              'status':'passed' if not errors else 'failed', 'public_projection_only':True,
              'ingest_results':str(receipt_path), 'ingest_receipt_count':len(receipt),
              'canonical_items':len(state['items']), 'new_bilibili_items':len(expected_ids), 'kinds':dict(expected_kinds),
              'other_new_item_count':len(set(state['items']) - baseline - expected_ids),
              'body_statuses':dict(body_counts), 'source_image_records':image_total, 'comment_runs':dict(comment_counts),
              'public_retained_roots':root_total, 'public_retained_comments':node_total, 'public_default_previews':preview_total,
              'items':per_item, 'material_hashes':material_hashes, 'errors':errors,
              'minimal_raw_evidence_files':raw_evidence, 'decision_evidence_files':decision_evidence,
              'evidence_hashes':evidence, 'state_written':False}
    atomic_json(output, result)
    print(json.dumps({key:result[key] for key in ('status', 'canonical_items', 'new_bilibili_items', 'kinds', 'other_new_item_count',
                     'body_statuses', 'source_image_records', 'comment_runs', 'public_retained_roots', 'public_retained_comments',
                     'public_default_previews', 'errors', 'state_written')} | {'report':str(output)}, ensure_ascii=True))
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())
