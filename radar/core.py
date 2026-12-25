"""Only collect metadata; remote Markdown and repository scripts are never executed."""
from pathlib import Path
import json, re, unicodedata
from urllib.parse import quote

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
HOST='jadysfoo/jadys-ai-radar-skills'
RAW=f'https://raw.githubusercontent.com/{HOST}/main'
UP='aicodedecode/awesome-muse-skills'
REV='89322ddad41ddfe4ddcf2df9f62d092cd41b3fce'
def read(p,default=None):
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default
def write(p,value):
    text=value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2)+'\n'
    tmp=p.with_suffix(p.suffix+'.tmp')
    tmp.write_text(text,encoding='utf-8')
    tmp.replace(p)
CATS=read(DATA/'categories.json')
LABEL={c[0]:c[1] for c in CATS}
def clean(s,n=250):
    return ' '.join(''.join(ch if not unicodedata.category(ch).startswith('C') else ' ' for ch in str(s or '')).split())[:n]
def words(s):
    return ' '+re.sub(r'[^a-z0-9\u3400-\u9fff]+',' ',s.casefold())+' '
def classify(name,desc):
    left,right=words(name),words(desc)
    def score(w):
        term=w if not w.isascii() else f' {w} '
        return (3*(term in left)+(term in right))*(1+(' ' in w))
    weight,cat=max((sum(score(w) for w in row[3].split('|')),row[0]) for row in CATS)
    return cat if weight else None
def url(repo,sha,path):
    return 'https://github.com/'+repo+'/blob/'+sha+'/'+quote(path,safe='/')
def ident(repo,path):
    return repo.lower()+':'+path
