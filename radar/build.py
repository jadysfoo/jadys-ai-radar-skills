"""Render the feed, Atom subscription and standalone Chinese site deterministically."""
from .core import ROOT, DATA, RAW, CATS, LABEL, read, write
from xml.etree import ElementTree as E
import json

def feed(db,status):
    e=db['events']
    return dict(schema=1,cursor=db['cursor'],first_seq=e[0]['seq'] if e else db['cursor']+1,
        checked=status['checked'],labels=LABEL,events=e,status=status,
        total_projects=len(db['projects']),total_skills=len(db['added'])+len(read(DATA/'seed.json')))
def atom(f):
    root=E.Element('feed',xmlns='http://www.w3.org/2005/Atom')
    E.SubElement(root,'id').text=RAW+'/data/feed.atom'
    E.SubElement(root,'title').text='Jadys AI Radar · 项目与技能'
    E.SubElement(root,'updated').text=f['checked']
    E.SubElement(root,'link',rel='self',href=RAW+'/data/feed.atom')
    E.SubElement(E.SubElement(root,'author'),'name').text='Jadys AI Radar'
    for v in reversed(f['events']):
        row=E.SubElement(root,'entry')
        E.SubElement(row,'id').text=RAW+'/data/feed.atom#'+str(v['seq'])
        E.SubElement(row,'title').text=('新项目' if v['kind']=='project' else '新技能')+' · '+v['name']
        E.SubElement(row,'link',href=v['url'])
        E.SubElement(row,'updated').text=v['date']
        E.SubElement(row,'summary').text=LABEL[v['category']]+' / '+v['repo']
    return E.tostring(root,encoding='unicode',xml_declaration=True)+'\n'
def embed(v):
    return json.dumps(v,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
def main():
    db=read(DATA/'catalog.json')
    st=read(DATA/'status.json')
    seed=read(DATA/'seed.json')
    f=feed(db,st)
    assert all(s['category'] in LABEL for s in seed+db['added']+db['projects'])
    assert len({s['id'] for s in seed+db['added']})==len(seed+db['added'])
    assert [x['seq'] for x in f['events']]==list(range(f['first_seq'],f['cursor']+1))
    write(DATA/'feed.json',f)
    write(DATA/'feed.atom',atom(f))
    page=(ROOT/'ui/template.html').read_text(encoding='utf-8')
    muse=(ROOT/'skills/jadys-ai-radar/SKILL.md').read_text(encoding='utf-8').split('---\n')[-1].strip()
    write(ROOT/'MUSE.md',muse+'\n')
    data=dict(feed=f,seed=seed,projects=db['projects'],added=db['added'],raw=RAW,cats=[r[:3] for r in CATS],muse=muse,
              license=(ROOT/'LICENSE.upstream').read_text(encoding='utf-8'))
    write(ROOT/'index.html',page.replace('/*PAYLOAD*/',embed(data)))
    print(f['total_skills'],'skills,',f['total_projects'],'projects, cursor',f['cursor'])
if __name__=='__main__':main()
