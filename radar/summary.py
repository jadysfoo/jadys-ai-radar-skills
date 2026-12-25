from .core import read,DATA
s=read(DATA/'status.json')
print('## Jadys AI Radar ·',s['checked'])
print('新增',s['new'],'｜核验',s['examined'],'｜待检查',s['pending'],'｜访问异常',len(s['errors']))
print('\n来源 | 状态 | 项目线索\n---|---|---')
for name,r in s['sources'].items():print(name,'|',r['state'],'|',r['repos'])
