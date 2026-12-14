"""Prove and optionally record two known supplements after an acquisition receipt."""
import argparse
from copy import deepcopy
from datetime import timedelta
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
WORK = Path(__file__).resolve().parent
ROOT = WORK / 'bizhi-project'
OUT = WORK / 'recovery14'
SNAPDIR = Path('/workspace/scratch/1b0aef262593/feed14')
RUN = 'feed-20261214T020930Z-5a651a08'
ACTION = 'acquire-c041478246c141f3'
sys.path.insert(0, str(ROOT))
from bizhiproof import handoff
from bizhiproof.cli import read_state
from bizhiproof.model import ingest_document, stable_hash, time_value, utc_now, validate_state
from bizhiproof.state_shards import _load_references, _encode_state, _json_bytes
from bizhiproof.storage import StateLock, atomic_json


def load(path):
    return json.loads(Path(path).read_text())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + '\n').encode('ascii')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def prove():
    remote = handoff.snapshot(load(SNAPDIR/'private-base.json'))
    tree = load(SNAPDIR/'private-base-tree.json')
    require(tree['sha'] == remote['tree_sha'] and tree.get('recursive') is True
            and tree.get('truncated') is False, 'Snapshot tree mismatch')
    entries = {v['path']:v for v in tree['tree']}
    before = (ROOT/handoff.CURRENT).read_bytes()
    checkpoint,plan,checkpoint_sha = handoff._read(ROOT)
    require(sha(before) == checkpoint_sha and checkpoint['run_id'] == RUN, 'Unexpected checkpoint')
    require(checkpoint['status'] == 'active' and checkpoint['in_flight'] is None
            and not checkpoint.get('blocker'), 'Recovery only applies between active actions')
    require(set(checkpoint['receipts']) == {ACTION} and checkpoint['base'] == remote,
            'Recovery scope or remote base changed')
    receipt = checkpoint['receipts'][ACTION]
    require(receipt['stage'] == 'acquisition' and receipt['result'] == {
        'status':'complete','evidence':{'run_id':RUN+'-'+ACTION}}, 'Unexpected acquisition receipt')
    current_fingerprint = handoff.fingerprint(ROOT)
    require({k:v for k,v in current_fingerprint.items() if k != 'state_index_sha256'} ==
            {k:v for k,v in checkpoint['fingerprint'].items() if k != 'state_index_sha256'},
            'Configuration changed')
    require(current_fingerprint != checkpoint['fingerprint'], 'There is no state drift to recover')
    for name in ('model.py','policies.py','state_shards.py','handoff.py','collections.py'):
        path = 'bizhi-project/bizhiproof/'+name
        require(blob((WORK/path).read_bytes()) == entries[path]['sha'], 'Replay source changed: '+name)
    base_candidates = []
    for path in sorted((WORK/'final13/batches').glob('*.json')):
        for entry in load(path)['tree_elements']:
            if entry['path'] == 'bizhi-project/data/state.json':
                base_candidates.append(entry['content'].encode('utf-8'))
    require(len(base_candidates) == 1, 'Expected one saved remote state index')
    base_raw = base_candidates[0]
    base_entry = entries['bizhi-project/data/state.json']
    require(blob(base_raw) == base_entry['sha'] and len(base_raw) == base_entry['size'],
            'Saved state index does not match the caller-verified private tree')
    base_doc = json.loads(base_raw)
    loaded = _load_references(ROOT/'data/state.json', base_doc)
    require(loaded is not None, 'Expected the saved sharded state')
    for path in loaded[1]:
        key = str(path.relative_to(WORK))
        require(key in entries and blob(path.read_bytes()) == entries[key]['sha'],
                'A base shard does not match the verified tree')
    base = {k:v for k,v in base_doc.items() if k != '_storage'}
    base['items'] = loaded[0]
    sources = load(ROOT/'config/sources.json')['sources']
    current_raw = (ROOT/'data/state.json').read_bytes()
    current = read_state(ROOT)
    require(sha(current_raw) == current_fingerprint['state_index_sha256'], 'State changed during read')
    paths = [WORK/(RUN+'-'+ACTION+'.intake.json'),WORK/'bili14-originals-batch.json',
             WORK/'bili14-access-batch.json']
    batches = [load(path) for path in paths]
    current_runs = {r['id']:r for r in current['runs']}
    require(len(current['runs']) == len(base['runs'])+3, 'Unexpected extra or missing runs')
    for batch in batches:
        run = current_runs.get(batch['run']['id'])
        require(run is not None and run['input_digest'] == stable_hash(batch), 'Canonical batch digest mismatch')
    require(batches[0]['run']['id'] == receipt['result']['evidence']['run_id'], 'Discovery ID mismatch')
    require(all(b['run']['purpose'] == 'supplement' and b['run']['source_id'] == 'bilibili:following'
                and b['run']['collection_id'].startswith(RUN+'-') for b in batches[1:]),
            'Unexpected supplement scope')
    discovery,_ = ingest_document(base,batches[0],now=receipt['recorded_at'],sources=sources)
    discovery_index = json.loads(_encode_state(discovery)[0])
    observed = time_value(receipt['recorded_at'])
    lower = max(time_value(batches[0]['run']['finished_at']), observed-timedelta(seconds=120))
    matched = []
    for seconds in range(int((observed-lower).total_seconds())+1):
        stamp = (observed-timedelta(seconds=seconds)).isoformat(timespec='seconds')
        discovery_index['updated_at'] = stamp
        candidate = _json_bytes(discovery_index)
        if sha(candidate) == checkpoint['fingerprint']['state_index_sha256']:
            matched.append((stamp,candidate))
    require(len(matched) == 1, 'Could not reproduce the exact recorded acquisition state index')
    discovery['updated_at'] = matched[0][0]
    replay = discovery
    for batch in batches[1:]:
        replay,_ = ingest_document(replay,batch,now=current['updated_at'],sources=sources)
    validate_state(replay)
    replay_raw,_ = _encode_state(replay)
    require(replay == current, 'Current logical state differs from exact known-batch replay')
    require(replay_raw == current_raw, 'Current index bytes differ from exact replay')
    require(handoff.fingerprint(ROOT) == current_fingerprint and (ROOT/handoff.CURRENT).read_bytes() == before,
            'Concurrent state or checkpoint change')
    evidence_ref = 'data/workflow/evidence/'+RUN+'/supplement-checkpoint-recovery/proof.json'
    proof = {
        'format':'bizhi-supplement-checkpoint-recovery-v1','run_id':RUN,'base':remote,
        'before_checkpoint_sha256':checkpoint_sha,'base_state_git_sha':blob(base_raw),
        'recorded_state_index_sha256':sha(matched[0][1]),'reproduced_recorded_state':True,
        'reproduced_recorded_state_updated_at':matched[0][0],
        'current_state_index_sha256':sha(current_raw),'replay_state_index_sha256':sha(replay_raw),
        'logical_replay_equal':True,'index_replay_equal':True,'configuration_unchanged':True,
        'before_fingerprint':checkpoint['fingerprint'],'after_fingerprint':current_fingerprint,
        'inputs':[{'file':p.name,'sha256':sha(p.read_bytes()),'run_id':b['run']['id'],
                   'input_digest':stable_hash(b)} for p,b in zip(paths,batches)],
        'items':len(current['items']),'run_delta':3,'supplements':2,'next_action':handoff._next(checkpoint,plan)['id'],
        'evidence_ref':evidence_ref,
        'reason':'Two validated supplements were ingested after recording their discovery acquisition. '
                 'Exact replay explains all state drift. Record the current fingerprint without changing stage outcomes.',
        'protected_fields_unchanged':['base','plan_ref','receipts','in_flight','status','blocker',
                                      'authorization_evidence','recurring_evidence_ref','authority_note']}
    return proof,checkpoint,plan,before,current_raw,matched[0][1],paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--expect-proof')
    args = parser.parse_args()
    if args.apply:
        require(args.expect_proof, 'Applying requires the reviewed proof SHA-256')
        with StateLock(ROOT):
            proof,checkpoint,plan,before,current,recorded,inputs = prove()
            proof_raw = encoded(proof)
            require(sha(proof_raw) == args.expect_proof, 'The reviewed proof changed')
            evidence_dir = ROOT/Path(proof['evidence_ref']).parent
            require(not evidence_dir.exists(), 'Recovery evidence already exists; inspect before retrying')
            evidence_dir.mkdir(parents=True)
            for name,raw in [('before-checkpoint.json',before),('current-state-index.json',current),
                             ('recorded-state-index.json',recorded),('proof.json',proof_raw)]:
                (evidence_dir/name).write_bytes(raw)
            for path in inputs:
                (evidence_dir/path.name).write_bytes(path.read_bytes())
            after = deepcopy(checkpoint)
            after['fingerprint'] = proof['after_fingerprint']
            after['last_local_consistency_recovery'] = {'evidence_ref':proof['evidence_ref'],
                'evidence_sha256':sha(proof_raw),'before_checkpoint_sha256':sha(before),'at':utc_now()}
            after['updated_at'] = after['last_local_consistency_recovery']['at']
            require(all(after.get(k) == checkpoint.get(k) for k in proof['protected_fields_unchanged']),
                    'A protected workflow field would change')
            handoff._guard(after,handoff.snapshot(proof['base']),handoff.fingerprint(ROOT))
            atomic_json(evidence_dir/'after-checkpoint.json',after)
            atomic_json(ROOT/handoff.CURRENT,after)
            require((ROOT/'data/state.json').read_bytes() == current, 'Recovery must not change canonical state')
            summary = handoff.show(ROOT,proof['base'])
            require(summary['resumable'] and summary['next_action']['id'] == proof['next_action'],
                    'Recovery did not restore the expected next action')
            print(json.dumps({'applied':True,'proof_sha256':sha(proof_raw),
                'checkpoint_sha256':summary['checkpoint_sha256'],'next_action':summary['next_action'],
                'canonical_state_changed':False,'authorization_changed':False},ensure_ascii=True))
    else:
        proof,checkpoint,plan,before,current,recorded,inputs = prove()
        OUT.mkdir(exist_ok=True)
        for name,raw in [('proof.json',encoded(proof)),('before-checkpoint.json',before),
                         ('current-state-index.json',current),('recorded-state-index.json',recorded)]:
            (OUT/name).write_bytes(raw)
        print(json.dumps({'applied':False,'proof_sha256':sha(encoded(proof)),
            'recorded_state_index_sha256':proof['recorded_state_index_sha256'],
            'current_state_index_sha256':proof['current_state_index_sha256'],
            'replay_state_index_sha256':proof['replay_state_index_sha256'],
            'items':proof['items'],'supplements':proof['supplements'],'next_action':proof['next_action'],
            'canonical_state_changed':False},ensure_ascii=True))


if __name__ == '__main__':
    main()
