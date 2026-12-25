"""Resolve each candidate to a public repo and a real, versioned SKILL.md."""
import re
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
from .core import clean, classify, ident, url
from .sources import api, get, GH, valid

# Only link new material. Never install, mirror or run candidate files.
LICENSES=set('MIT Apache-2.0 BSD-2-Clause BSD-3-Clause MPL-2.0 ISC GPL-2.0 GPL-3.0 AGPL-3.0 Unlicense CC0-1.0 LGPL-2.1 LGPL-3.0 0BSD BSL-1.0 EPL-2.0 Zlib'.split())
def header(body):
    body=body.lstrip('\ufeff').replace('\r\n','\n')
    if not body.startswith('---\n'): return
    head,mark,rest=body[4:].partition('\n---\n')
    if not mark or len(head)>10000 or len(rest.strip())<40: return
    # Conservative YAML subset: only two strings, no type resolution or tags.
    def field(k):
        m=re.search(r'^'+k+r':[ \t]*([^\n]*(?:\n[ \t]+[^\n]*)*)',head,re.M)
        if not m: return ''
        s=re.sub(r'^[>|][-+]?\s*','',m[1].strip())
        if s.startswith(('*','&','!','[','{')): return ''
        return clean(s.strip('"\''),600)
    name,desc=field('name'),field('description')
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',name) or len(name)>64 or len(desc)<6: return
    return name,desc
def eligible(path):
    return (len(path)<=300 and all(re.fullmatch(r'[.a-zA-Z_0-9@+-]+',p) and p not in ('.','..')
            for p in path.split('/')) and path.split('/')[-1]=='SKILL.md'
            and not set(path.lower().split('/'))&{'fixtures','tests','test','node_modules','vendor','__tests__'})
def parse_skill(repo,sha,path,license,body,source):
    parsed=header(body)
    if not parsed: return
    name,desc=parsed
    if '/' in path and path.split('/')[-2]!=name: return
    cat=classify(name,desc)
    if cat:
        return dict(id=ident(repo,path),repo=repo,path=path,category=cat,name=name,
                    url=url(repo,sha,path),license=license,sources=source,description='')
def meta(repo):
    if not valid(repo): raise ValueError('invalid slug')
    obj=api(GH+'/repos/'+repo)
    lic=(obj.get('license') or {}).get('spdx_id')
    if (obj.get('full_name','').lower()!=repo.lower() or obj.get('private',True)
        or obj.get('archived') or obj.get('disabled') or obj.get('fork') or lic not in LICENSES):
        return
    return dict(repo=repo,license=lic,url='https://github.com/'+repo,created=obj['created_at'],
                stars=int(obj.get('stargazers_count',0)),pushed=obj.get('pushed_at') or '',
                category=classify(repo, (obj.get('description') or '')+' '+' '.join(obj.get('topics',[]))))
def shorterr(exc):
    return 'HTTP '+str(exc.code) if hasattr(exc,'code') else type(exc).__name__
def inspect(repo,source,last,limit):
    result={'repo':repo,'skills':[],'errors':[],'offset':0,'pushed':'','skipped':0}
    try:
        info=meta(repo)
        if not info:
            result['filtered']=True
            return result
        result['info']=info
        push=info['pushed']
        if last.get('pushed')==push and push and last.get('done'):
            result.update(done=True,pushed=push)
            return result
        # If a pack is large, keep its revision pinned until we finish this pass.
        sha=last.get('rev') if last.get('offset') else None
        if not sha: sha=api(GH+'/repos/'+repo+'/commits?per_page=1')[0]['sha']
        if not re.fullmatch('[a-f0-9]{40}',sha): raise ValueError('commit')
        tree=api(GH+'/repos/'+repo+'/git/trees/'+sha+'?recursive=1',limit=18000000)
        if tree.get('truncated'):result['errors'].append('tree truncated')
        paths=sorted(t['path'] for t in tree['tree'] if t.get('type')=='blob' and
                    t.get('mode') in ('100644','100755') and eligible(t['path']) and 0<t.get('size',0)<=200000)
        start=last.get('offset',0)
        todo=paths[start:start+limit]
        def read_one(p):
            try:
                body=get('https://raw.githubusercontent.com/'+repo+'/'+sha+'/'+quote(p),limit=210000)
                return parse_skill(repo,sha,p,info['license'],body,source),None
            except (OSError,ValueError,KeyError) as exc: return None,shorterr(exc)
        with ThreadPoolExecutor(max_workers=2) as w:
            for record,error in w.map(read_one,todo):
                if error: result['errors'].append(error)
                elif record: result['skills'].append(record)
                else: result['skipped']+=1
        end=start+len(todo)
        result.update(offset=end if end<len(paths) else 0,rev=sha,
                      pushed=last.get('pushed',push) if start else push,
                      done=end>=len(paths) and not result['errors'] and not last.get('had_error'),
                      had_error=bool(end<len(paths) and (last.get('had_error') or result['errors'])))
    except Exception as exc:
        result['errors'].append(shorterr(exc))
        result.update({k:last[k] for k in ('rev','offset','pushed','had_error') if k in last})
    return result
