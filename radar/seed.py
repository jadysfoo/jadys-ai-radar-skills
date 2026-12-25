"""Read only the metadata and headers from a pinned archive. No code extraction."""
from .core import DATA, ROOT, LABEL, REV, UP, url, ident, write
import zipfile,json,sys,re

def main(archive):
    prefix='awesome-muse-skills-'+REV+'/'
    rows=[]
    with zipfile.ZipFile(archive) as z:
        if z.read(prefix+'LICENSE')!=(ROOT/'LICENSE.upstream').read_bytes():
            raise ValueError('Upstream license changed. Review it first.')
        for s in json.loads(z.read(prefix+'skills.json')):
            if s['category'] not in LABEL: continue
            path=s['path']+'/SKILL.md'
            assert s['license']=='MIT' and s['path']=='skills/'+s['name']
            assert re.fullmatch('[a-z0-9._-]+',s['name'])
            with z.open(prefix+path) as raw:
                assert raw.read(3)==b'---',s['name']
            rows.append(dict(id=ident(UP,path),name=s['name'],category=s['category'],description=s['description'],
                     repo=UP,path=path,license='MIT',url=url(UP,REV,path),sources=['Awesome Muse Skills']))
    assert len({s['id'] for s in rows})==len(rows)==837
    write(DATA/'seed.json',rows)
    print('Verified',len(rows),'files in',len({i['category'] for i in rows}),'categories')
if __name__=='__main__': main(sys.argv[1])
