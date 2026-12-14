"""Normalize the current frozen Feed evidence without canonical writes."""
import argparse
import ast
import hashlib
import json
import re
import sys
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

sys.dont_write_bytecode = True
work = Path(__file__).resolve().parent
root = work / "bizhi-project"
sys.path.insert(0, str(root))
from bizhiproof.cli import read_state
from bizhiproof.model import time_value, clean_body, ingest_document, stable_hash, validate_state
from bizhiproof.collections import tide_view
from bizhiproof.safety import safe_url
from tools.prepare_originals import convert as originals
from intake import load, check, save_once, normalized

prior = root / "data/workflow/evidence/feed-20261208T162644Z"
clock = load(root / "data/workflow/current.json")
check(clock["workflow"] == "feed" and clock["status"] == "active", "An active frozen Feed is required.")
plan = load(root / clock["plan_ref"]["path"])
source = next(s for s in plan["plan"]["sources"] if s["id"] == "bilibili:following")
action = next(a for a in plan["actions"] if a.get("target_id") == source["id"])
snapshot_dir = Path('/workspace/scratch/1b0aef262593/feed14')
repo = load(snapshot_dir/'private-base.json')
git_tree = load(snapshot_dir/'private-base-tree.json')
check(repo['repository_full_name'] == 'LuckytoeUSTC/BiZhi' and repo['repository_id'] == 1482265102
      and repo['private'] is True and repo['branch'] == 'main', 'Unexpected private repository')
check(all(clock['base'].get(k) == v for k,v in repo.items())
      and repo['tree_sha'] == git_tree['sha'] and git_tree.get('recursive') is True
      and git_tree.get('truncated') is False, 'Unexpected evidence base')
check(hashlib.sha256((root/clock['plan_ref']['path']).read_bytes()).hexdigest() == clock['plan_ref']['sha256'],
      'The frozen plan digest changed')
tree = {e["path"]:e["sha"] for e in git_tree["tree"]}

def verified(p):
    b = p.read_bytes()
    check(hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest() == tree[str(p.relative_to(work))], "Git SHA mismatch for " + p.name)
    return b

def helpers():
    # Import only verified pure parser definitions. Never execute old path setup or main.
    path = prior / "prepare_bilibili.py"
    module = ast.parse(verified(path))
    defs = {"canonical","profile","displayed_time","display_interval","Tree","render_body","media_key","references"}
    consts = {"VOID","DROP","TAGS","CONTROL_CLASSES","TZ"}
    module.body = [node for node in module.body if
                   (isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in defs)
                   or (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in consts)]
    exec(compile(module,str(path),"exec"), globals())
helpers()

from bizhiproof.model import canonical_identity
from intake import encode
from difflib import SequenceMatcher

inbox = Path('/workspace/shared/feed14')
previous = root/'data/workflow/evidence/feed-20261213T092318Z-94286674'
bsource = next(x for x in load(root/'config/sources.json')['sources'] if x['id']==source['id'])
commenters = bsource['comment_policy']['authors']
registry = load(root/'config/creator-permissions.json')
sources = load(root/'config/sources.json')['sources']
grantids = {g['author']['id']: g['author'] for g in registry['grants']
            if g.get('identity_status')=='resolved' and g.get('author',{}).get('platform')=='bilibili'}

def capture(name):
    return load(inbox/(name+'.json'))

def news():
    raw_listing = capture('bilibili-listing')
    check(raw_listing['url'] == bsource['url'], 'Wrong current listing URL')
    check(all(row['index'] == i for i,row in enumerate(raw_listing['items'])), 'Listing index mismatch')
    listing = dict(raw_listing, btime=raw_listing['observed_at'], bfinish=raw_listing['finished_at'])
    cards = [[row['index'],row['author'],row['display_time'],row.get('url'),row.get('title'),row.get('repost',False)]
             for row in raw_listing['items']]
    listing['items'] = cards
    top = listing['btime']
    prior_listing = json.loads(verified(previous/'bilibili-listing.json'))
    old = prior_listing['items']
    check(all(row[0] == i and len(row) == 6 for i,row in enumerate(cards)), 'Listing index mismatch')
    check(prior_listing['url'] == bsource['url'] and time_value(top) >= time_value(source['window_end']), 'Wrong source or time')
    check(time_value(top)<=time_value(listing['bfinish']), 'Negative listing interval')
    boundary = next((i for i,row in enumerate(cards) if (display_interval(row[2],top) or [None,time_value(top)])[1] <= time_value(source['window_start'])), None)
    check(boundary is not None, 'No displayed date strictly older than the cutoff yet')
    def key(name,url,title,repost):
        return name,canonical(url)[0] if url else None,title or None,bool(repost)
    live = '\u76f4\u64ad\u4e86'
    old_live = [x for x in old if x['display_time']==live]
    check(all(not any(x.get(k) for k in ('url','title','repost')) for x in old_live),
          'Review a prior live notice with standalone content')
    current_live = [r[0] for r in cards if r[2]==live]
    check(all(not any(cards[i][3:]) for i in current_live),'Review a live notice with standalone content')
    left=[key(x['author'],x.get('url'),x.get('title'),x.get('repost',False)) for x in old if x['display_time']!=live]
    stable=[r for r in cards[:boundary+1] if r[0] not in current_live]
    right=[key(r[1],r[3],r[4],r[5]) for r in stable]
    matches=[n for n in range(len(right)) if len(right)-n>=5 and right[n:]==left[:len(right)-n]]
    if len(matches)!=1:
        diff = SequenceMatcher(None,left,right,autojunk=False)
        print('Overlap needs review',diff.get_opcodes()[:20])
        raise ValueError('Not a unique ordered overlap with the previous verified listing')
    offset, = matches
    prefix = stable[offset][0]
    check(any(r[1] for r in right[offset:]),'Overlap lacks at least one stable video anchor')
    listing['prior_live_indices'] = [x['index'] for x in old_live]
    listing['current_live_indices'] = current_live
    selected = stable[:offset]
    vids = [r[0] for r in selected if not r[5] and r[3] and canonical(r[3])[0].startswith('bilibili:video:')]
    dyns = [r[0] for r in selected if r[0] not in vids]
    print('Bilibili listing',dict(total=len(cards),boundary=boundary,overlap=len(right)-offset,new_prefix=prefix,dynamics=dyns,videos=vids))
    return listing, selected, vids, dyns, boundary

def get_author(name,d,raw):
    candidates = set()
    for p in raw.get('profiles',[]):
        if p.get('name') == name or p.get('title','').startswith(name+'\u4e2a\u4eba\u52a8\u6001'):
            candidates.add(profile(p['url'])['id'])
    for k in ['author_url','author_profile_observed']:
        if d.get(k): candidates.add(profile(d[k])['id'])
    if d.get('author_id'): candidates.add(str(d['author_id']))
    check(len(candidates)==1,'Expected one numeric UID for '+name)
    uid, = candidates
    check(uid.isdigit(),'Invalid uploader ID')
    return dict(name=name,id=uid,url='https://space.bilibili.com/'+uid)

def dynamic(i,d,raw,name,repost,title,state,card_url):
    check(d['author']==name and bool(d.get('quoted'))==repost,'Dynamic author or quoted creator '+i)
    author = get_author(name,d,raw)
    published = displayed_time(d['time'])
    url = canonical(d['url'])[1]
    if card_url and not repost:
        check(canonical(card_url)[1]==url,'Dynamic permalink mismatch '+i)
    obs = dict(url=url,observed_at=d['observed_at'],author=author)
    if d.get('blocked') or 'dyn-blocked-mask' in d.get('markup',''):
        reason = d.get('access_error') or (d.get('blocked') if isinstance(d.get('blocked'),str) else None)
        obs['access_attempt'] = dict(status='blocked', observed_at=d['observed_at'],
            error=reason or 'The rendered dynamic shows an access restriction. No original body was acquired.',
            error_code='body_access_blocked', evidence_file='dyn.json', evidence_key=i)
        return obs,published
    if author['id'] not in grantids:
        return obs,published
    image_urls = raw.get('pics',{}).get(i,[])
    small = [x if isinstance(x,str) else x['url'] for x in d.get('images',[])]
    keys = [media_key(x) for x in small]
    images = [dict(url=x,alt='',source_url=url) if isinstance(x,str) else {**x,'source_url':url}
              for x in image_urls]
    check([media_key(x['url']) for x in images] == keys,'Image mismatch between source and enlarged viewer '+i)
    markup = d['markup'].replace('\n','<br>')
    extra_card = (d.get('additional') or '').strip()
    if extra_card and extra_card not in d.get('body',''):
        markup += '<p>'+escape(extra_card).replace('\n','<br>')+'</p>'
    check(d.get('body','').endswith(d.get('end','')),'Observed ending differs for dynamic '+i)
    omitted = list(d.get('omitted',[]))
    if 'dyn-card-opus__summary__action' in markup or d.get('folded'):
        omitted.append('The saved source still shows an expansion control.')
    evidence = dict(posting_author_id=author['id'],source_url=url,content_observed_within_dynamic=True,
                    linked_destinations_acquired=False,quoted_author_names=[])
    extras = []
    if repost:
        q = d['quoted']
        check(isinstance(q,str) and q.strip(),'Missing quoted creator '+i)
        evidence['quoted_author_names']=[q]
        caption = d.get('caption') or ''
        markup = ('<p>'+escape(caption).replace('\n','<br>')+'</p>' if caption else '')+'<blockquote><p>@'+escape(q)+'</p>'+markup+'</blockquote>'
        ref_url = d.get('quoted_url') or card_url
        if ref_url and canonical(ref_url)[1]!=url:
            ref_id, ref_url = canonical(ref_url)
            extras.append(dict(label='@'+q,url=ref_url))
            # Resolve original cards observed in this same batch before either is ingested.
            observed = [v for v in raw['dyn'].values() if canonical(v['url'])[0]==ref_id]
            if observed:
                check(len(observed)==1 and observed[0]['author']==q,'Quoted dynamic attribution '+i)
            if observed or ref_id in state['items']:
                obs['related_item_id']=ref_id
        elif q == name and d.get('body'):
            candidates=[r for r in state['items'].values() if r['platform']=='bilibili' and r['author']['id']==author['id']
                        and r['kind']=='text_post' and r['body']['text']==d['body']
                        and [media_key(x['url']) for x in r['images']]==keys and r['url']!=url]
            if len(candidates)==1:
                obs['related_item_id']=candidates[0]['id']
                extras.append(dict(label='@'+q,url=candidates[0]['url']))
    body = render_body(markup,images)
    refs = references(d,body)
    for ref in extras:
        if ref['url'] not in {x['url'] for x in refs}: refs.append(ref)
    check(isinstance(d.get('body_complete'),bool), 'Explicit body completeness evidence is required '+i)
    obs.update(body=body,images=images,body_scope='rendered_dynamic',body_complete=d['body_complete'] and not omitted,
               omitted=omitted,references=refs,dynamic_content_evidence=evidence)
    return obs,published

def access_batch(observations, state):
    if not observations:
        return None, {'items':0, 'state_written':False}
    patches = []
    for obs in observations:
        identity,url = canonical(obs['url'])
        item = state['items'].get(identity)
        check(item is not None and item['url'] == url and item['author'] == obs['author'],
              'Access observation must match one indexed identity')
        evidence = obs['access_attempt']
        check(evidence['status'] == 'blocked' and evidence['observed_at'] == obs['observed_at'],
              'Blocked attempt needs its actual observation time')
        check(evidence.get('error') and not obs.get('body') and not obs.get('images'),
              'An access-only attempt may not contain original text or images')
        patch = {key:deepcopy(item[key]) for key in ('id','platform','kind','source_id','url','author')}
        patch.update(observed_at=obs['observed_at'], status={'body':'blocked'}, attempts={'body':{
            'at':obs['observed_at'],'status':'blocked',
            'error':json.dumps(dict(evidence,url=url),ensure_ascii=True,sort_keys=True)}})
        patches.append(patch)
    times = [p['observed_at'] for p in patches]
    started,finished = min(times,key=time_value),max(times,key=time_value)
    collection_id = clock['run_id']+'-body-access'
    batch = {'schema_version':1,'run':{
        'id':'body-access-'+stable_hash([collection_id,source['id'],patches])[:20],
        'source_id':source['id'],'collection_id':collection_id,'purpose':'supplement',
        'started_at':started,'finished_at':finished,'status':'blocked',
        'coverage':{'window_start':None,'window_end':None,'reached_boundary':False,
                    'notes':'Observed original-body access restrictions only. No source-window coverage is claimed.'}},
        'items':patches}
    dry,counts = ingest_document(state,batch,now=finished,sources=sources)
    validate_state(dry)
    check(set(dry['items']) == set(state['items']) and tide_view(dry,sources) == tide_view(state,sources),
          'Access attempts must not create entries or change Tide')
    for p in patches:
        before,after = state['items'][p['id']],dry['items'][p['id']]
        check(all(after[k] == before[k] for k in ('body','images','references','comments','reuse')),
              'Access attempts may not replace existing content')
    return batch,dict(items=len(patches),counts=counts,tide_unchanged=True,state_written=False,
                      retained_content=True,blocked_body_count=sum(dry['items'][p['id']]['status']['body']=='blocked' for p in patches))


def generate(phase):
    listing, prefix, vids, dyns, boundary = news()
    top = listing['btime']
    if phase=='prefix': return
    raw = capture('dyn') if dyns else {'dyn':{},'btime':top}
    raw.setdefault('profiles',listing.get('profiles',[]))
    check(raw.get('btime',top)==top and set(map(int,raw['dyn']))==set(dyns),'Dynamic snapshot mismatch')
    videos = capture('videos') if phase!='check-dyn' and vids else {}
    check(phase=='check-dyn' or set(map(int,videos))==set(vids),'Video snapshot mismatch')
    state = read_state(root)
    rows, observations, access, targets, seen = [], [], [], {}, set()
    for idx,name,label,card_url,title,repost in prefix:
        i = str(idx)
        if phase=='check-dyn' and idx in vids: continue
        if idx in vids:
            obs = videos[i].copy()
            check(not obs.get('error') and canonical(card_url)==canonical(obs['url']),'Video identity '+i)
            check(obs['author']['name']==name and not repost, 'Video author '+i)
            obs['author'] = dict(name=name, **profile(obs['author']['url']))
            check(obs['author']['id']==str(videos[i]['author']['id']), 'Video UID '+i)
            published = displayed_time(obs['published_display'])
            title = obs.get('title') or title
        else:
            d = raw['dyn'][i]
            obs,published = dynamic(i,d,raw,name,repost,title,state,card_url)
            if not obs.get('access_attempt'):
                title = d.get('title') or title
        author = obs['author']
        ident,url = canonical(obs['url'])
        check(ident not in seen and published and time_value(source['window_start'])<=time_value(published)<=time_value(top),
              'Duplicate ID or unverified event time '+i)
        seen.add(ident)
        obs['url']=url
        row = dict(author=name,uid=author['id'],title=title,url=card_url if repost and card_url else url,permalink=url,
                   published_at=published,observed_at=obs['observed_at'],repost=repost)
        if obs.get('related_item_id'): row['related_item_id']=obs['related_item_id']
        rows.append(row)
        if obs.get('access_attempt'):
            access.append(obs)
        elif author['id'] in grantids:
            check(grantids[author['id']]['url']==author['url'],'Grant profile mismatch '+i)
            if idx in vids or 'body' in obs:
                observations.append(obs)
            else:
                print('No original because of blocked access at index',i)
        else:
            print('Metadata only for index',i)
        if author['id'] in commenters and not obs.get('access_attempt'):
            targets[i]=dict(item_id=ident,url=url,preview_phase='initial')
    if phase=='check-dyn':
        print(json.dumps(dict(phase=phase,items=len(rows),blocked=len(access),
                              images=sum(len(x.get('images',[])) for x in observations))))
        return
    end = max([listing['bfinish'],raw.get('checked') or top,*(r['observed_at'] for r in rows)],key=time_value)
    live_indices = [r[0] for r in listing['items'] if r[2]=='\u76f4\u64ad\u4e86']
    start = next(i for i in range(boundary+1) if i not in live_indices and i not in {r[0] for r in prefix})
    notes = ('All follows. %d cards loaded. Card %d displayed a date before the frozen cutoff. '
             'Non-live cards %d-%d match the previous verified listing in order by author, item link, title and repost flag.' %
             (len(listing['items']),boundary,start,boundary))
    if rows:
        notes += ' New prefix checked against source permalinks and creator profiles.'
    else:
        notes += ' No new standalone content identified.'
    if live_indices:
        notes += ' Excluded transient live-room notice(s) with no standalone content permalink at index '+str(live_indices)+'.'
    if listing['prior_live_indices']:
        notes += ' Prior transient notices excluded by their visible labels and absent standalone links at index '+str(listing['prior_live_indices'])+'.'
    if access:
        notes += ' '+str(len(access))+' new item(s) had an observed original-body access restriction; their visible metadata is retained.'
    data = dict(key='bilibili',observed_at=top,finished_at=end,status='complete',reached_boundary=True,notes=notes,items=rows)
    if phase in ('discovery','preflight'):
        batch,counts,missing = normalized(data,action,source,state)
        check(not missing and len(batch['items'])==len(rows),'Unexpected duplicate or unresolved metadata '+str(counts))
        dry,_ = ingest_document(state,batch,now=end,sources=sources)
        validate_state(dry)
        if phase=='preflight':
            original_report = {'body_ready':0,'body_not_applicable':0,'image_records':0}
            if observations:
                original_batches,original_report = originals(observations,dry,registry,sources,
                    collection_id=clock['run_id']+'-originals')
                for _,original_batch in original_batches:
                    dry,_ = ingest_document(dry,original_batch,now=original_batch['run']['finished_at'],sources=sources)
            _,blocked_report = access_batch(access,dry)
            print(json.dumps(dict(phase=phase,run_id=clock['run_id'],counts=counts,
                originals=original_report,access=blocked_report,comment_indices=list(targets),state_written=False)))
            return
        save_once(work/'bili14.json',data)
        save_once(work/'bili14-originals.json',observations)
        save_once(work/'bili14-access.json',access)
        save_once(inbox/'targets.json',targets)
        print(json.dumps(dict(file='bili14.json',status=batch['run']['status'],counts=counts,
                              blocked=len(access),comment_indices=list(targets),state_written=False)))
        return
    check(data==load(work/'bili14.json'),'Discovery metadata changed')
    check(observations==load(work/'bili14-originals.json'),'Original observations changed')
    check(access==load(work/'bili14-access.json'),'Access evidence changed')
    check(all(i in state['items'] for i in seen),'Ingest the discovery batch first')
    check(any(x['id']==action['ingest_run_id'] for x in state['runs']),'Missing bound discovery run')
    if observations:
        batches,report=originals(observations,state,registry,sources,collection_id=clock['run_id']+'-originals')
        check(len(batches)==1 and len(batches[0][1]['items'])==len(observations),'Unexpected supplement count')
        batch=batches[0][1]
        save_once(work/'bili14-originals-batch.json',batch)
        if not any(r['id']==batch['run']['id'] for r in state['runs']):
            save_once(work/'bili14-originals-report.json',report)
        print(json.dumps(dict(file='bili14-originals-batch.json',ready=report['body_ready'],empty=report['body_not_applicable'],
                              images=report['image_records'],partial=sum(x['status']['body']=='partial' for x in batch['items']))))
    blocked_batch,blocked_report = access_batch(access,state)
    if blocked_batch:
        save_once(work/'bili14-access-batch.json',blocked_batch)
        if not any(r['id']==blocked_batch['run']['id'] for r in state['runs']):
            save_once(work/'bili14-access-report.json',blocked_report)
        print(json.dumps(dict(file='bili14-access-batch.json',**blocked_report)))

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase',choices=['prefix','preflight','discovery','originals','check-dyn'])
    generate(p.parse_args().phase)
