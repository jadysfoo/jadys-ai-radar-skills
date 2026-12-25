"""Public discovery. Only github.com/owner/repo candidates can reach the verifier."""
import os, json, re, html, time, urllib.request as req, urllib.error as err
from urllib.parse import urlsplit, urlencode
import xml.etree.ElementTree as ET
from datetime import timedelta
from .core import HOST

GH="https://api.github.com"
NAMES=('GitHub Trending','GitHub Search','Hacker News','Product Hunt','Skills.sh','X')
REPO=r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}'
LINK=re.compile(r'https?://(?:www\.)?github\.com/('+REPO+r')(?=[/?#\s"\'<>&),]|$)',re.I)
class NoRedirect(req.HTTPRedirectHandler):
    def redirect_request(self,*args): return None
def get(u, *, limit=8000000, token=None, location=False):
    host=urlsplit(u).hostname
    if host not in ('api.github.com','raw.githubusercontent.com','github.com','hn.algolia.com',
                    'www.producthunt.com','www.skills.sh','api.x.com','skills.sh'):
        raise ValueError('unknown host')
    headers={'User-Agent':'Jadys-AI-Radar-Skills/1.0 (+https://github.com/'+HOST+')'}
    if host=='api.github.com':
        token=os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
        headers['Accept']='application/vnd.github+json'
    if token:
        if host not in ('api.github.com','api.x.com'): raise ValueError('untrusted destination')
        headers['Authorization']='Bearer '+token
    client=req.build_opener(NoRedirect()) if token or location or host=='api.github.com' else req.build_opener()
    for attempt in range(2):
        try:
            with client.open(req.Request(u,headers=headers),timeout=12) as f:
                if location: return ''
                data=f.read(limit+1)
                if len(data)>limit: raise ValueError('response too large')
                return data.decode('utf-8',errors='replace')
        except err.HTTPError as e:
            if location and 300<=e.code<400: return e.headers.get('Location','')
            if e.code<500 or attempt: raise
        except (err.URLError,TimeoutError):
            if attempt: raise
        time.sleep(1)
def api(url,**kw):
    return json.loads(get(url,**kw))
def valid(repo):
    return bool(isinstance(repo,str) and re.fullmatch(REPO,repo) and repo.split('/')[1] not in ('.','..') and repo.lower()!=HOST.lower())
def refs(value):
    for item in LINK.findall(html.unescape(str(value))):
        item=re.sub(r'\.git$','',item.rstrip('.'))
        if valid(item): yield item
def trending(body):
    out=[]
    for block in re.findall(r'<h2\b[^>]*>(.*?)</h2>',body,re.S|re.I):
        m=re.search(r'href="/('+REPO+r')/?["?]',block)
        if m and valid(m[1]): out.append(m[1])
    if not out: raise ValueError('GitHub Trending layout')
    return out
def skillsh(body):
    out=[r for r in re.findall(r'href="/('+REPO+r')/[\w.-]+[/]?"',body) if valid(r) and not r.startswith('_')]
    if not out: raise ValueError('Skills.sh layout')
    return out
def product(body,resolve):
    if '<!DOCTYPE' in body.upper(): raise ValueError('unexpected XML')
    root=ET.fromstring(body)
    items=root.findall('{*}entry')+root.findall('.//item')
    if not items: raise ValueError('empty feed')
    out=[]; hits=0; errors=0
    for it in items[:50]:
        text=html.unescape(ET.tostring(it,encoding='unicode'))
        out.extend(refs(text))
        redir=re.search(r'https://www\.producthunt\.com/r/p/([0-9]+)',text)
        if redir and hits<8 and re.search(r'agent|skills?|github|open.source|developer|coding|\bAI\b',text,re.I):
            hits+=1
            try:
                out.extend(refs(resolve(redir[0])))
            except (OSError,ValueError): errors+=1
    return out,len(items),errors
def xlinks(data):
    if data.get('errors') or ('data' not in data and 'meta' not in data): raise ValueError('X API')
    out=[]
    for post in data.get('data',[]):
        out.extend(refs(post.get('text','')))
        for link in post.get('entities',{}).get('urls',[]):
            out.extend(refs(link.get('unwound_url') or link.get('expanded_url') or ''))
    return out
def collect(name,now):
    out=[]; n=0; partial=0
    if name==NAMES[0]:
        out=trending(get('https://github.com/trending?since=daily')); n=len(out)
    elif name==NAMES[1]:
        since=(now-timedelta(days=3)).date().isoformat()
        # New projects as well as published skill packs. Zero stars are allowed.
        for q,sort in [(f'topic:agent-skills pushed:>={since}','updated'),
                       (f'"SKILL.md" in:description,readme created:>={since}','updated'),
                       (f'topic:ai-agents created:>={since}','stars'),
                       (f'"Muse AI" in:name,description,readme created:>={since}','updated')]:
            try:
                a=api(GH+'/search/repositories?'+urlencode(dict(q=q+' fork:false archived:false',sort=sort,per_page=20)))
                out.extend(i['full_name'] for i in a['items']); n+=len(a['items'])
                partial+=int(bool(a.get('incomplete_results')))
            except (OSError,KeyError,ValueError): partial+=1
        if partial==4 and not n: raise ValueError('search unavailable')
    elif name==NAMES[2]:
        since=int((now-timedelta(hours=36)).timestamp())
        for q in ('SKILL.md','agent skills','Show HN'):
            try:
                a=api('https://hn.algolia.com/api/v1/search_by_date?'+urlencode(dict(query=q,tags='story',numericFilters=f'created_at_i>{since}',hitsPerPage=60)))
                for i in a['hits']:
                    n+=1; out.extend(refs(str(i.get('url'))+' '+str(i.get('story_text'))))
            except (OSError,KeyError,ValueError): partial+=1
        if partial==3: raise ValueError('news unavailable')
    elif name==NAMES[3]:
        out,n,partial=product(get('https://www.producthunt.com/feed'),lambda u:get(u,location=True))
    elif name==NAMES[4]:
        out=skillsh(get('https://www.skills.sh/')); n=len(out)
    elif name==NAMES[5]:
        token=os.getenv('X_BEARER_TOKEN')
        if not token: return [],dict(state='no_key',items=0,repos=0)
        q='("SKILL.md" OR "agent skills" OR "Muse AI" OR "open source AI") url:github.com -is:retweet'
        params={'query':q,'tweet.fields':'entities','max_results':25,
                'start_time':(now-timedelta(hours=5)).strftime('%Y-%m-%dT%H:%M:%SZ')}
        result=api('https://api.x.com/2/tweets/search/recent?'+urlencode(params),token=token)
        out=xlinks(result); n=len(result.get('data',[]))
    else: raise ValueError('unknown source')
    repos=list(dict.fromkeys(r.lower() for r in out if valid(r)))
    return repos,dict(state='partial' if partial else 'ok',items=n,repos=len(repos),partial=partial)
