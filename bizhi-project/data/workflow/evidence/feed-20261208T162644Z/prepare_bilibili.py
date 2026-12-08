"""Prepare this Feed's saved Bilibili evidence without canonical writes."""

from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit


DEFAULT_ROOT = Path('/workspace/sites/bizhiproof-tool')
sys.path.insert(0, str(DEFAULT_ROOT))
from bizhiproof.model import clean_body, ingest_document, stable_hash, time_value, validate_state, walk_comments
from bizhiproof.safety import ValidationError, safe_url
from bizhiproof.storage import atomic_json, load_json
from tools.prepare_intake import convert as prepare_intake
from tools.prepare_originals import convert as prepare_originals
from tools.prepare_originals import normalize_observation, prepare_patch as prepare_original_patch
from tools.prepare_comments import convert as prepare_comments
from tools.prepare_comments import prepare_patch as prepare_comment_patch


TZ = timezone(timedelta(hours=8))
SOURCE_ID = 'bilibili:following'
VOID = {'img', 'br', 'hr', 'input', 'source', 'meta', 'link', 'area', 'wbr'}
DROP = {'script', 'style', 'svg', 'video', 'audio', 'iframe', 'button', 'source'}
TAGS = {'p', 'div', 'span', 'br', 'hr', 'h1', 'h2', 'h3', 'h4', 'strong', 'b', 'em', 'i',
        'u', 's', 'code', 'pre', 'blockquote', 'ul', 'ol', 'li', 'a', 'img', 'table',
        'thead', 'tbody', 'tfoot', 'tr', 'th', 'td', 'caption', 'sup', 'sub', 'figure', 'figcaption'}
CONTROL_CLASSES = {'dyn-orig-author__face', 'dyn-orig-author__right', 'dyn-orig-author__action',
                   'dyn-orig-author__following', 'bili-dyn-card-video__stat', 'dyn-video-preview',
                   'bili-dyn-card-video__cover-shadow', 'bili-album__watch',
                   'dyn-card-opus__summary__action', 'bili-dyn-card-reserve__action'}


def read(path, default=None):
    return load_json(path) if path.exists() else deepcopy(default)


def rows(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return value.get('observations', value.get('items', []))
    return []


def canonical(value):
    parsed = urlsplit(value or '')
    if parsed.scheme != 'https' or parsed.username or parsed.password or parsed.port:
        raise ValueError('Expected an observed HTTPS Bilibili item URL')
    if parsed.hostname == 'www.bilibili.com':
        match = re.fullmatch(r'/video/(BV[0-9A-Za-z]{10})/?', parsed.path)
        if match:
            return 'bilibili:video:' + match[1], 'https://www.bilibili.com/video/' + match[1] + '/'
        match = re.fullmatch(r'/opus/(\d+)/?', parsed.path)
    elif parsed.hostname == 't.bilibili.com':
        match = re.fullmatch(r'/(\d+)/?', parsed.path)
    else:
        match = None
    if not match:
        raise ValueError('Observed URL has no supported stable Bilibili identity')
    return 'bilibili:dynamic:' + match[1], 'https://t.bilibili.com/' + match[1]


def profile(value):
    parsed = urlsplit(value or '')
    match = re.match(r'^/(\d+)(?:/|$)', parsed.path)
    if parsed.scheme != 'https' or parsed.hostname != 'space.bilibili.com' or not match:
        raise ValueError('Observed profile does not identify a numeric Bilibili UID')
    return {'id':match[1], 'url':'https://space.bilibili.com/' + match[1]}


def displayed_time(value):
    match = re.search(r'(\d{4})[\u5e74-](\d{1,2})[\u6708-](\d{1,2})(?:\u65e5)?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?', value or '')
    if not match:
        return None
    parts = [int(x) if x is not None else 0 for x in match.groups()]
    stamp = datetime(*parts, tzinfo=TZ)
    return stamp.isoformat(timespec='seconds' if match[6] is not None else 'minutes')


def display_interval(value, observed_at):
    observed = datetime.fromisoformat(observed_at.replace('Z', '+00:00')).astimezone(TZ)
    value = (value or '').split('\u00b7')[0].strip()
    exact = displayed_time(value)
    if exact:
        dt = datetime.fromisoformat(exact)
        return dt, dt + timedelta(minutes=1)
    month_day = re.search(r'(\d{1,2})\u6708(\d{1,2})\u65e5', value)
    if month_day:
        day = datetime(observed.year, int(month_day[1]), int(month_day[2]), tzinfo=TZ)
        if day > observed + timedelta(days=1):
            day = day.replace(year=day.year - 1)
        return day, day + timedelta(days=1)
    relative = re.search(r'(\d+)\s*(\u5206\u949f|\u5c0f\u65f6|\u5929)\u524d', value)
    if relative:
        unit = {'\u5206\u949f':timedelta(minutes=1), '\u5c0f\u65f6':timedelta(hours=1), '\u5929':timedelta(days=1)}[relative[2]]
        n = int(relative[1])
        return observed - (n + 1) * unit, observed - max(n - 1, 0) * unit
    if value.startswith(('\u6628\u5929', '\u4eca\u5929')):
        day = observed.replace(hour=0, minute=0, second=0, microsecond=0)
        if value.startswith('\u6628\u5929'):
            day -= timedelta(days=1)
        return day, day + timedelta(days=1)
    return None


class Tree(HTMLParser):
    def __init__(self, markup):
        super().__init__(convert_charrefs=True)
        self.root = {'tag':'root', 'attrs':{}, 'children':[]}
        self.stack = [self.root]
        self.feed(markup)
        self.close()

    def handle_starttag(self, tag, attrs):
        node = {'tag':tag, 'attrs':dict(attrs), 'children':[]}
        self.stack[-1]['children'].append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index]['tag'] == tag:
                del self.stack[index:]
                return

    def handle_data(self, value):
        self.stack[-1]['children'].append(value)


def media_key(value):
    parsed = urlsplit('https:' + value if value.startswith('//') else value)
    return parsed.hostname, parsed.path.split('@')[0]


def render_body(markup, images):
    chosen = {media_key(image['url']):image for image in images}
    used = set()
    def node(entry):
        if isinstance(entry, str):
            return escape(entry)
        tag, attrs = entry['tag'], entry['attrs']
        classes = set((attrs.get('class') or '').split())
        if tag in DROP or classes.intersection(CONTROL_CLASSES):
            return ''
        if tag == 'img':
            src, alt = attrs.get('src') or '', attrs.get('alt') or ''
            if '/bfs/face/' in src:
                return ''
            if '/bfs/emote/' in src or re.fullmatch(r'\[.+\]', alt):
                return escape(alt)
            image = chosen.get(media_key(src))
            if image is None:
                return ''
            used.add(image['url'])
            return '<img src="' + escape(image['url'], quote=True) + '" alt="' + escape(image.get('alt', alt), quote=True) + '">'
        children = ''.join(node(child) for child in entry['children'])
        if tag not in TAGS:
            return children
        if tag == 'div' and 'bili-dyn-content__orig' in classes and 'reference' in classes:
            tag = 'blockquote'
        output_attrs = ''
        if tag == 'a':
            href = attrs.get('href')
            if not href:
                return children
            href = safe_url('https:' + href if href.startswith('//') else href)
            output_attrs = ' href="' + escape(href, quote=True) + '"'
        for key in ('colspan', 'rowspan', 'data-tex'):
            if key in attrs:
                output_attrs += ' ' + key + '="' + escape(attrs[key] or '', quote=True) + '"'
        if tag in {'br', 'hr'}:
            return '<' + tag + '>'
        return '<' + tag + output_attrs + '>' + children + '</' + tag + '>'
    result = node(Tree(markup).root)
    for image in images:
        if image['url'] not in used:
            result += '<figure><img src="' + escape(image['url'], quote=True) + '" alt="' + escape(image.get('alt', ''), quote=True) + '"></figure>'
    return clean_body({'format':'html', 'html':result})


def filename(identity):
    return identity.replace(':', '-')


def references(raw, body):
    found = {}
    for link in raw.get('links', []):
        value = safe_url(link['url'])
        found[value] = {'label':link.get('text') or value, 'url':value}
    for match in re.finditer(r'https?://[^\s<>"\u3002\uff0c\uff1b\uff09]+', body['text']):
        value = safe_url(match.group())
        found.setdefault(value, {'label':match.group(), 'url':value})
    return list(found.values())


def split_batches(batches, directory, prefix):
    results = []
    for _, source_batch in batches:
        for item in source_batch['items']:
            batch = {'schema_version':1, 'run':deepcopy(source_batch['run']), 'items':[item]}
            run = batch['run']
            hash_input = [run['collection_id'], run['source_id']]
            if prefix == 'comments':
                hash_input.append(run['status'])
            hash_input.append([item])
            run['id'] = prefix + '-' + stable_hash(hash_input)[:20]
            run['started_at'] = run['finished_at'] = item['observed_at']
            suffix = '-' + run['status'] if prefix == 'comments' else ''
            path = directory / (filename(item['id']) + suffix + '.json')
            atomic_json(path, batch)
            results.append((path, batch))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=DEFAULT_ROOT)
    parser.add_argument('--capture-dir', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--phase', choices=['all', 'intake', 'supplements'], default='all')
    args = parser.parse_args()
    cap, out = args.capture_dir, args.output or args.capture_dir / 'prepared'
    browser = read(cap / 'browser-input.json')
    plan = read(cap / 'plan-actions.json')
    listing = read(cap / 'bilibili-listing.json')
    dynamics = rows(read(cap / 'bilibili-dynamics-raw.json', []))
    video_paths = [cap / 'bilibili-videos-raw.json', cap / 'bilibili-video-originals-raw.json']
    videos = [entry for path in video_paths if path.exists() for entry in rows(read(path))]
    comments = rows(read(cap / 'bilibili-comments-raw.json', [])) + rows(read(cap / 'bilibili-video-comments-raw.json', []))
    review = read(cap / 'bilibili-original-review.json', {'items':{}}).get('items', {})
    decisions = read(cap / 'comments-review.json', {'items':{}}).get('items', {})
    baseline = {entry['id']:entry for entry in browser['existing_items']}
    sources = read(args.root / 'config/sources.json')['sources']
    registry = read(args.root / 'config/creator-permissions.json')
    state = read(args.root / 'data/state.json')
    validate_state(state)
    canonical_before = stable_hash(state)
    action = next(entry for entry in plan['actions'] if entry['target_id'] == SOURCE_ID)
    cutoff = datetime.fromisoformat(action['requested_window_start'].replace('Z', '+00:00'))
    authors = deepcopy(browser['authors'])
    by_index = {}
    for entry in dynamics:
        index, raw = entry['index'], entry.get('raw', entry)
        if index in by_index and canonical(by_index[index].get('raw', by_index[index])['url'])[0] != canonical(raw['url'])[0]:
            raise ValueError('Conflicting dynamic identities for one observed listing index')
        by_index[index] = entry
        if entry.get('profile_url'):
            identity = profile(entry['profile_url'])
            name = raw.get('author_name') or entry.get('metadata', {}).get('author')
            if name in authors and authors[name]['id'] != identity['id']:
                raise ValueError('Observed author name conflicts with a verified UID')
            authors[name] = identity
    video_by_id = {}
    for entry in videos:
        raw = entry.get('raw', entry)
        if raw.get('url'):
            identity, _ = canonical(raw['url'])
            video_by_id[identity] = raw

    intake_raw, permalinks, metadata_times, issues, excluded, known = [], {}, [], [], [], []
    row_binding = {}
    in_window = 0
    for listed in listing['items']:
        index = listed['index']
        raw = by_index.get(index, {}).get('raw', {})
        event_url = raw.get('url') or listed.get('url')
        interval = display_interval(listed.get('display_time'), listing['observed_at'])
        published = displayed_time(raw.get('published_display'))
        identity = None
        if event_url:
            identity, event_url = canonical(event_url)
            if listed.get('repost') and identity.startswith('bilibili:video:'):
                identity = None
        if identity in video_by_id:
            published = displayed_time(video_by_id[identity].get('published_display')) or published
        if not published and identity in baseline:
            published = baseline[identity].get('published_at')
        if published and datetime.fromisoformat(published.replace('Z', '+00:00')) < cutoff:
            excluded.append(index)
            continue
        if not published and interval and interval[1] <= cutoff:
            excluded.append(index)
            continue
        in_window += 1
        if not identity:
            issues.append({'index':index, 'reason':'dynamic_permalink_missing'})
            continue
        author = authors.get(listed.get('author'))
        if not author or not author.get('id'):
            issues.append({'index':index, 'id':identity, 'reason':'creator_uid_missing'})
            continue
        if not published and (not interval or interval[0] < cutoff):
            issues.append({'index':index, 'id':identity, 'reason':'publication_boundary_unresolved'})
            continue
        observed_at = raw.get('observed_at') or video_by_id.get(identity, {}).get('observed_at') or listing['observed_at']
        metadata_times.append(observed_at)
        row_binding[identity] = {'index':index, 'author':{'name':listed['author'], **author}, 'url':event_url,
                                 'published_at':published, 'observed_at':observed_at}
        if identity in baseline:
            known.append(identity)
            continue
        position = len(intake_raw)
        prepared = deepcopy(listed)
        if identity.startswith('bilibili:dynamic:'):
            prepared['repost'] = bool(listed.get('repost') or raw.get('quoted_author'))
            if not prepared.get('url'):
                prepared['url'] = event_url
        else:
            prepared['url'] = event_url
        intake_raw.append(prepared)
        permalinks[str(position)] = {'url':event_url}
        if published:
            permalinks[str(position)]['published_at'] = published
    reached = listing.get('reached_boundary') is True and not issues
    requested_status = listing.get('status', 'complete' if reached else 'partial')
    source_status = requested_status if requested_status in {'failed', 'blocked'} else 'complete' if reached else 'partial'
    if source_status in {'failed', 'blocked'}:
        reached = False
    document = {'observed_at':listing.get('top_observed_at', listing['observed_at']), 'collection_id':action['collection_id'],
                'purpose':action['purpose'], 'authors':authors, 'bilibili':intake_raw, 'permalinks':permalinks,
                'source_coverage':{'bilibili':{'status':source_status, 'reached_boundary':reached,
                    'notes':'Saved listing and permalink evidence only. New IDs relative to the verified starting snapshot; existing items are not refreshed.'}}}
    batches, unresolved = prepare_intake(document, plan['days'])
    assert not unresolved
    intake = batches[0][1]
    finished = max([listing['observed_at'], *metadata_times], key=time_value)
    intake['run'].update({'id':action['ingest_run_id'], 'started_at':listing.get('started_at', document['observed_at']), 'finished_at':finished})
    intake['run']['coverage'].update({'window_start':action['requested_window_start'], 'window_end':document['observed_at']})
    intake['run']['coverage']['notes'] += ' Frozen requested end: ' + action['requested_window_end'] + '. Observed boundary: ' + listing.get('boundary_display', '')
    new_ids = set()
    for item in intake['items']:
        identity, _ = canonical(item['url'])
        item['observed_at'] = row_binding[identity]['observed_at']
        new_ids.add(identity)
    dry_state, changes = ingest_document(deepcopy(state), intake, now=finished, sources=sources)
    if args.phase != 'supplements':
        atomic_json(out / 'intake' / 'bilibili.json', intake)
        atomic_json(out / 'intake' / 'input.json', document)
    else:
        frozen = read(out / 'intake' / 'bilibili.json')
        if stable_hash(frozen) != stable_hash(intake):
            raise ValueError('Intake changed after freezing; use the existing frozen intake and review changes explicitly')
    atomic_json(out / 'new-targets.json', [dict(row_binding[identity], id=identity, kind=dry_state['items'][identity]['kind']) for identity in sorted(new_ids)])
    report = {'run_id':plan['run_id'], 'listing_rows':len(listing['items']), 'in_window_rows':in_window,
              'known_ids':len(set(known)), 'new_items':len(new_ids), 'excluded_rows':excluded,
              'source_status':source_status, 'intake_changes':changes, 'missing_fields':issues,
              'intake_path':str(out / 'intake' / 'bilibili.json'), 'original_batches':[], 'comment_batches':[],
              'original_issues':[], 'comment_issues':[], 'state_written':False}
    original_drafts, comment_drafts, review_queue = [], [], []
    if args.phase != 'intake':
        originals, blocked_originals = [], []
        for index, wrapper in by_index.items():
            raw = wrapper.get('full_raw') or wrapper.get('raw', wrapper)
            identity, url = canonical(raw['url'])
            if identity not in new_ids:
                continue
            item = dry_state['items'][identity]
            if item['author']['id'] not in browser['permitted_body_author_ids'].get('bilibili', []):
                continue
            extra = review.get(identity, {})
            markup = raw.get('content_html') or raw.get('body', {}).get('html') or ''
            if 'dyn-blocked-mask' in markup:
                report['original_issues'].append({'id':identity, 'index':index, 'reason':'source_membership_block', 'observed_at':raw['observed_at']})
                patch = {key:deepcopy(item[key]) for key in ('id', 'platform', 'kind', 'source_id', 'url', 'author')}
                patch.update({'observed_at':raw['observed_at'], 'status':{'body':'blocked', 'images':'blocked'},
                              'attempts':{component:{'at':raw['observed_at'], 'status':'blocked',
                                  'error':'The observed source displays a charging-membership access mask; no original body or source images were acquired.'}
                                  for component in ('body', 'images')}})
                blocked_originals.append(patch)
                continue
            if extra.get('raw_hash') and extra['raw_hash'] != stable_hash(raw):
                raise ValueError('Original review hash no longer matches its captured body')
            candidates = raw.get('image_candidates') or []
            images = deepcopy(extra.get('images', raw.get('images', [])))
            images_reviewed = extra.get('images_reviewed') is True or not candidates
            if index in {3, 9} and all('/bfs/archive/' in image.get('url','') and image.get('loaded') is True for image in candidates):
                images = [{'url':image['url'], 'alt':image.get('alt') or 'Observed video card cover', 'source_url':url} for image in candidates]
                images_reviewed = True
            for image in images:
                image.setdefault('source_url', url)
            truncated = 'dyn-card-opus__summary__action' in markup
            body_complete = raw.get('folded') is False and not truncated
            if 'body_complete' in extra:
                body_complete = extra['body_complete'] is True
            body = extra.get('body') or render_body(markup, images)
            omitted = list(extra.get('omitted', []))
            if not body_complete:
                omitted.append('The saved source retains a truncated or collapsed original preview.')
            if not images_reviewed:
                omitted.append('Content-image candidates still need actual enlarged-viewer observations.')
            if re.search(r'<(?:video|audio|iframe)\b', markup, re.I):
                omitted.append('Rendered inline media require separate authorized handling; no video files were acquired.')
            observation = {'url':url, 'observed_at':extra.get('observed_at', raw['observed_at']),
                           'author':deepcopy(item['author']), 'title':item['title'], 'body_complete':body_complete,
                           'body_scope':'rendered_dynamic', 'body':body, 'images':images, 'omitted':omitted,
                           'references':references(raw, body),
                           'dynamic_content_evidence':{'posting_author_id':item['author']['id'], 'source_url':url,
                               'content_observed_within_dynamic':True, 'linked_destinations_acquired':False,
                               'quoted_author_names':[raw['quoted_author']] if raw.get('quoted_author') else []}}
            original_drafts.append(observation)
            originals.append((identity, observation))
        for identity, raw in video_by_id.items():
            if identity not in new_ids:
                continue
            observation = deepcopy(raw)
            observation['url'] = dry_state['items'][identity]['url']
            observation.update(review.get(identity, {}))
            original_drafts.append(observation)
            originals.append((identity, observation))
        valid_originals = []
        for identity, observation in originals:
            try:
                item = dry_state['items'][identity]
                prepared_observation = normalize_observation(item, observation, dry_state, registry)
                prepare_original_patch(item, prepared_observation, registry)
                valid_originals.append(observation)
            except (ValidationError, ValueError, TypeError, KeyError) as error:
                report['original_issues'].append({'id':identity, 'reason':str(error)})
        if valid_originals:
            prepared, detail = prepare_originals(valid_originals, dry_state, registry, sources, collection_id=plan['run_id'] + '-originals')
            for path, batch in split_batches(prepared, out / 'originals', 'originals'):
                item = batch['items'][0]
                report['original_batches'].append({'id':item['id'], 'path':str(path), 'status':batch['run']['status'],
                                                  'body_ready':int(item['status']['body'] == 'ready'), 'images':len(item['images'])})
            for _, batch in prepared:
                dry_state, _ = ingest_document(dry_state, batch, now=batch['run']['finished_at'], sources=sources)
        for item in blocked_originals:
            collection_id = plan['run_id'] + '-originals'
            batch = {'schema_version':1, 'run':{'id':'originals-blocked-' + stable_hash([collection_id, item])[:20],
                'source_id':SOURCE_ID, 'collection_id':collection_id, 'purpose':'supplement',
                'started_at':item['observed_at'], 'finished_at':item['observed_at'], 'status':'blocked',
                'coverage':{'window_start':None, 'window_end':None, 'reached_boundary':False,
                            'notes':'Observed source access block only; no original content or new discovery coverage.'}}, 'items':[item]}
            dry_state, _ = ingest_document(dry_state, batch, now=item['observed_at'], sources=sources)
            path = out / 'originals' / (filename(item['id']) + '-blocked.json')
            atomic_json(path, batch)
            report['original_batches'].append({'id':item['id'], 'path':str(path), 'status':'blocked', 'body_ready':0, 'images':0})
        valid_comments = []
        for captured in comments:
            identity, url = canonical(captured['url'])
            if identity not in new_ids:
                continue
            observation = deepcopy(captured)
            observation.update({'item_id':identity, 'url':dry_state['items'][identity]['url']})
            rule = browser['comment_policy']['authors'].get(dry_state['items'][identity]['author']['id'])
            if not rule:
                report['comment_issues'].append({'id':identity, 'reason':'comments_not_requested'})
                continue
            item_review = decisions.get(identity, {})
            selected = {entry['index']:entry for entry in item_review.get('roots', [])}
            for index, thread in enumerate(observation.get('threads', [])):
                involved = any(str(node.get('author', {}).get('id') or '') == dry_state['items'][identity]['author']['id'] for node in walk_comments([thread]))
                if rule['scope'] != 'uploader_selected' or not involved:
                    continue
                choice = selected.get(index)
                if choice and item_review.get('observed_at') == captured['observed_at'] and choice['root_hash'] == stable_hash(captured['threads'][index]):
                    thread['selection'] = deepcopy(choice['selection'])
                else:
                    review_queue.append({'id':identity, 'observed_at':captured['observed_at'], 'root_index':index,
                                         'root_hash':stable_hash(captured['threads'][index]), 'thread':captured['threads'][index]})
            comment_drafts.append(observation)
            try:
                prepare_comment_patch(dry_state['items'][identity], observation, rule, registry)
                valid_comments.append(observation)
            except (ValidationError, ValueError, TypeError, KeyError) as error:
                report['comment_issues'].append({'id':identity, 'reason':str(error)})
        if valid_comments:
            prepared, detail = prepare_comments(valid_comments, dry_state, registry, sources, collection_id=plan['run_id'] + '-comments')
            reports_by_id = {entry['id']:entry for entry in detail['items']}
            for path, batch in split_batches(prepared, out / 'comments', 'comments'):
                identity = batch['items'][0]['id']
                report['comment_batches'].append({'id':identity, 'path':str(path), 'status':batch['run']['status'], 'report':reports_by_id[identity]})
            for _, batch in prepared:
                dry_state, _ = ingest_document(dry_state, batch, now=batch['run']['finished_at'], sources=sources)
    assert stable_hash(state) == canonical_before
    validate_state(dry_state)
    atomic_json(out / 'original-observations.json', original_drafts)
    atomic_json(out / 'comment-observations.json', comment_drafts)
    atomic_json(out / 'comments-review-queue.json', review_queue)
    report['comment_roots_pending_review'] = len(review_queue)
    report['originals_missing_capture'] = sorted(identity for identity in new_ids if identity not in {entry['id'] for entry in report['original_batches']} and identity not in {entry['id'] for entry in report['original_issues']})
    atomic_json(out / 'prepare-report.json', report)
    print(json.dumps({'report':str(out / 'prepare-report.json'), 'intake':report['intake_path'],
        'in_window_rows':in_window, 'new_items':len(new_ids), 'source_status':source_status,
        'missing_fields':len(issues), 'original_batches':len(report['original_batches']),
        'comment_batches':len(report['comment_batches']), 'original_issues':len(report['original_issues']),
        'comment_issues':len(report['comment_issues']), 'comment_roots_pending_review':len(review_queue),
        'originals_missing_capture':len(report['originals_missing_capture']), 'state_written':False}, ensure_ascii=True))


if __name__ == '__main__':
    main()
