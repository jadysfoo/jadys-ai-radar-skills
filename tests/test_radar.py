"""Offline regression tests. Never need an account or an API key."""
import unittest
from unittest.mock import patch
from datetime import datetime,timezone,timedelta
from xml.etree import ElementTree
from radar import core,monitor,verify,sources,build

class RadarTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,25,tzinfo=timezone.utc)
        self.db=dict(projects=[],added=[],events=[],cursor=0)
        self.repo='someone/test'
        self.body='---\nname: video-editor\ndescription: |\n  Edit video with clean edits and pacing.\n---\n'+('Example. '*8)
    def skill(self):
        return verify.parse_skill(self.repo,'a'*40,'skills/video-editor/SKILL.md','MIT',self.body,['Hacker News'])
    def test_index(self):
        s=core.read(core.DATA/'seed.json')
        self.assertEqual(len(s),837)
        self.assertEqual(len(set(i['id'] for i in s)),837)
        self.assertEqual(set(i['category'] for i in s),set(core.LABEL))
        self.assertEqual(sum(i['category']=='creative-design' for i in s),35)
        self.assertTrue(all(i['license']=='MIT' and core.REV in i['url'] for i in s))
    def test_discovery(self):
        self.assertEqual(sources.trending('<h2><a data-x="y" href="/org/project">Demo</a></h2>'),['org/project'])
        self.assertEqual(sources.skillsh('<a href="/owner/a/skill">foo</a>'),['owner/a'])
        self.assertEqual(list(sources.refs('https://github.com/x/a.git https://github.com/a/b/issues/?x=1')),['x/a','a/b'])
        self.assertFalse(sources.valid('x/..'))
        self.assertFalse(sources.valid(core.HOST))
        self.assertFalse(verify.eligible('../SKILL.md'))
        self.assertFalse(verify.eligible('packages/fixtures/example/SKILL.md'))
    def test_x_and_missing_key(self):
        data={'data':[{'entities':{'urls':[{'expanded_url':'https://github.com/abc/xyz'}]}}]}
        self.assertEqual(sources.xlinks(data),['abc/xyz'])
        with patch.dict('os.environ',{},clear=True):
            self.assertEqual(sources.collect('X',self.now)[1]['state'],'no_key')
    def test_producthunt(self):
        text='<feed><entry>Open Source skills https://www.producthunt.com/r/p/123</entry></feed>'
        self.assertEqual(sources.product(text,lambda u:'https://github.com/o/r'),(['o/r'],1,0))
        self.assertEqual(sources.product(text,lambda u:'https://example.com/r')[0],[])
        with self.assertRaises(ValueError):sources.product('<!DOCTYPE foo><a/>',lambda u:'')
    def test_category(self):
        self.assertEqual(self.skill()['category'],'video')
        self.assertEqual(core.classify('architecture-decision','design a codebase'),'development')
        self.assertEqual(core.classify('github-actions','release automation'),'workflow-automation')
        self.assertIsNone(core.classify('unknown','unrelated'))
        self.assertIsNone(verify.header('hello world!'))
        self.assertIsNone(verify.header(self.body.replace('video-editor','../bad')))
    def test_verify_immutable(self):
        info=dict(repo=self.repo,license='MIT',pushed='recent')
        tree={'tree':[{'path':'skills/video-editor/SKILL.md','mode':'100644','type':'blob','size':120}]}
        with patch.object(verify,'meta',return_value=info),patch.object(verify,'api',side_effect=[[{'sha':'1'*40}],tree]),patch.object(verify,'get',return_value=self.body):
            result=verify.inspect(self.repo,['X'],{},2)
            self.assertEqual(result['skills'][0]['url'],'https://github.com/someone/test/blob/'+'1'*40+'/skills/video-editor/SKILL.md')
            self.assertNotIn('Edit video',str(result))
    def test_license(self):
        with patch.object(verify,'api',return_value={'full_name':self.repo,'private':False,'license':{'spdx_id':'NOASSERTION'}}):
            self.assertIsNone(verify.meta(self.repo))
    def test_events_dedup(self):
        row=dict(repo=self.repo,info=dict(category='video',repo=self.repo,created=monitor.timestamp(self.now),url='https://github.com/'+self.repo),
                 sources=['X'],skills=[self.skill()])
        self.assertEqual(monitor.merge(self.db,[row],self.now),2)
        self.assertEqual(monitor.merge(self.db,[row],self.now),0)
        self.assertEqual([r['seq'] for r in self.db['events']],[1,2])
        self.assertEqual(self.db['events'][0]['kind'],'project')
        f=build.feed(self.db,dict(checked=monitor.timestamp(self.now)))
        self.assertEqual(len(ElementTree.fromstring(build.atom(f)).findall('{*}entry')),2)
        self.assertNotIn('</script>',build.embed({'x':'</script><script>'}))
    def test_mirror_paths_and_migration(self):
        original=self.skill()
        copy=dict(original,id='second',url='https://github.com/someone/test/blob/second',sources=['Skills.sh'])
        row=dict(repo=self.repo,info=dict(category=None),sources=['X'],skills=[original,copy])
        self.assertEqual(monitor.merge(self.db,[row],self.now),1)
        self.assertEqual(len(self.db['added']),1)
        self.assertEqual(len(self.db['added'][0]['mirrors']),1)
        self.assertEqual(monitor.merge(self.db,[row],self.now+timedelta(days=1)),0)
        self.assertEqual(len(self.db['added'][0]['mirrors']),1)
        self.assertEqual(self.db['added'][0]['added'],monitor.timestamp(self.now))
        old_events=list(self.db['events'])
        self.db['added'].append(self.db['added'][0].pop('mirrors')[0])
        self.assertEqual(monitor.merge(self.db,[],self.now),0)
        self.assertEqual(len(self.db['added']),1)
        self.assertEqual(self.db['events'],old_events)
        other=dict(row,repo='org/other',skills=[dict(original,repo='org/other',id='third')])
        self.assertEqual(monitor.merge(self.db,[other],self.now),1)
        self.assertEqual(len(self.db['added']),2)
    def test_old_repo_only_skill(self):
        row=dict(repo=self.repo,info=dict(category='video',repo=self.repo,created=monitor.timestamp(self.now-timedelta(days=7))),sources=['X'],skills=[self.skill()])
        self.assertEqual(monitor.merge(self.db,[row],self.now),1)
        self.assertEqual(len(self.db['projects']),0)
    def test_round_robin(self):
        q={}
        monitor.enqueue(q,{'X':(['A/b','C/d'],{}),'Hacker News':(['a/b','X/y'],{})},self.now)
        self.assertEqual(q['a/b']['sources'],['X','Hacker News'])
        self.assertEqual(len(q),3)
        q['x/y'].update(checked=monitor.timestamp(self.now),error=True)
        self.assertIn('x/y',monitor.plan(q,self.now,2))
    def test_no_injection(self):
        with self.assertRaises(ValueError):sources.get('https://example.com/',token='dummy')
        with self.assertRaises(ValueError):sources.get('https://www.producthunt.com/',token='dummy')
