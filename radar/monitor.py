"""Public, bounded polling. The cursor is an integer, independent of clock skew."""
import sys,argparse
from datetime import datetime,timedelta,timezone
from concurrent.futures import ThreadPoolExecutor
from .core import DATA, UP, read, write
from .sources import NAMES, collect,valid
from .verify import inspect,shorterr

def timestamp(dt): return dt.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def eligible_new(created,now):
    dt=datetime.fromisoformat(created.replace('Z','+00:00'))
    return timedelta(0)<=now-dt<=timedelta(hours=72)
def merge(db,results,now):
    projects={p['repo']:p for p in db['projects']}
    # A skill can be distributed to many agent directories in the same repo.
    # Keep a stable primary path and all mirrors, with one notification per name.
    skills={}
    def record(row):
        key=(row['repo'].lower(),row['name'])
        primary=skills.get(key)
        entry={k:v for k,v in row.items() if k!='mirrors'}
        if primary is None:
            skills[key]=entry
            return True
        primary['sources']=sorted(set(primary['sources']+row['sources']))
        if primary['id']==row['id']:
            entry.update(added=primary['added'],sources=primary['sources'])
            primary.update(entry)
        else:
            copies=primary.setdefault('mirrors',[])
            for i,c in enumerate(copies):
                if c['id']==entry['id']:
                    entry.update(added=c['added'],sources=sorted(set(c['sources']+row['sources'])))
                    copies[i]=entry
                    break
            else:
                copies.append(entry)
        return False
    for existing in db['added']:
        record(existing)
        for copy in existing.get('mirrors',[]): record(copy)
    events=db['events']
    before=db['cursor']
    def emit(kind,record):
        db['cursor']+=1
        events.append(dict(seq=db['cursor'],kind=kind,date=timestamp(now),
                           name=record.get('name',record['repo']),repo=record['repo'],
                           category=record['category'],url=record['url']))
    for r in results:
        repo=r['repo']; info=r.get('info')
        if not info: continue
        if info.get('category') and (repo in projects or eligible_new(info['created'],now)):
            if repo not in projects:
                projects[repo]=dict(info,added=timestamp(now),sources=r['sources'])
                emit('project',projects[repo])
            else:
                projects[repo]['sources']=sorted(set(projects[repo]['sources']+r['sources']))
        for s in r['skills']:
            entry=dict(s,added=timestamp(now))
            if record(entry): emit('skill',entry)
    db['projects']=list(projects.values())
    db['added']=list(skills.values())
    db['events']=events[-600:]
    return db['cursor']-before
def scan_one(source,now):
    try: return collect(source,now)
    except Exception as exc: return [],{'state':'error','reason':shorterr(exc),'items':0,'repos':0}
def discover(now):
    with ThreadPoolExecutor(max_workers=6) as w:
        results=list(w.map(lambda name:scan_one(name,now),NAMES))
    return dict(zip(NAMES,results))
def enqueue(queue,inputs,now):
    # Round-robin across sources. Refresh existing entries without losing their pending offsets.
    maxlen=max([len(r[0]) for r in inputs.values()]+[0])
    for i in range(maxlen):
        for k,(items,_) in inputs.items():
            if i>=len(items): continue
            repo=items[i].lower()
            if not valid(repo) or repo==UP: continue
            row=queue.setdefault(repo,{'sources':[],'seen':timestamp(now),'checked':''})
            row['seen']=timestamp(now)
            if k not in row['sources']:row['sources'].append(k)
    for repo,row in list(queue.items()):
        if row['seen']<timestamp(now-timedelta(days=7)) and not row.get('offset'): del queue[repo]
def plan(queue,now,limit):
    # Reserve half the slots for fresh discoveries. Resume big or incomplete packs fairly.
    fresh=[r for r in queue if not queue[r]['checked']]
    old=sorted((r for r in queue if queue[r]['checked'] and
         (queue[r].get('offset') or queue[r].get('error') or
          queue[r]['checked']<=timestamp(now-timedelta(hours=23)))),key=lambda r:queue[r]['checked'])
    return list(dict.fromkeys(fresh[:(limit+1)//2]+old+fresh))[:limit]
def run(now,inputs,limit,batch,folder=DATA):
    queue=read(folder/'queue.json',{})
    db=read(folder/'catalog.json',dict(projects=[],added=[],events=[],cursor=0))
    enqueue(queue,inputs,now)
    todo=plan(queue,now,limit)
    status={name:a[1] for name,a in inputs.items()}
    results=[]
    with ThreadPoolExecutor(max_workers=4) as w:
        for result in w.map(lambda k:inspect(k,queue[k]['sources'],queue[k],batch),todo):
            key=result['repo']; row=queue[key]
            for k in ['rev','offset','pushed','done','had_error']: row[k]=result.get(k)
            row.update(checked=timestamp(now),error=bool(result['errors']))
            result['sources']=row['sources']
            results.append(result)
            print(key,len(result['skills']),'skills',result['errors'][:2],flush=True)
    count=merge(db,results,now)
    report={'checked':timestamp(now),'sources':status,'examined':len(results),
        'errors':{r['repo']:r['errors'][0] for r in results if r['errors']},
        'skipped':sum(r['skipped'] for r in results),'filtered':sum(bool(r.get('filtered')) for r in results),
        'pending':sum(1 for row in queue.values() if not row['checked'] or row.get('offset') or row.get('error')),
        'new':count}
    write(folder/'catalog.json',db)
    write(folder/'queue.json',queue)
    write(folder/'status.json',report)
    print('New',count,'Pending',report['pending'],'Errors',len(report['errors']))
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--repos',type=int,default=32)
    p.add_argument('--files',type=int,default=8)
    args=p.parse_args()
    now=datetime.now(timezone.utc)
    sources=discover(now)
    for name,(_,state) in sources.items():print(name,state,flush=True)
    if all(s[1]['state'] in ('error','no_key') for s in sources.values()): sys.exit('No sources reachable')
    run(now,sources,max(1,min(args.repos,64)),max(1,min(args.files,20)))
