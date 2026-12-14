from intake import *
idx=int(sys.argv[1])
clock=load(root/"data/workflow/current.json")
key=['galaster','heluowu_answers','heluowu_posts'][idx]
src=next(s for s in load(root/clock['plan_ref']['path'])['plan']['sources'] if s['id']==SOURCE_KEYS[key])
rows=load(Path('/workspace/shared/feed14/z'+str(idx)+'.json'))
items=[{**x,'observed_at':r['observed_at']} for r in rows for x in r['items']]
last=items[-1]['published_at']
assert time_value(last)<time_value(src['window_start'])
d=dict(key=key,observed_at=rows[0]['observed_at'],finished_at=rows[-1]['observed_at'],status='complete',reached_boundary=True,notes=f'Time-ordered creator tab. {len(items)} listing items. Last observed publication {last}, older than frozen cutoff.',items=items)
save_once(work/('z14-'+str(idx)+'.json'),d)
