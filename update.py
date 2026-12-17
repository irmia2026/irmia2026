from pathlib import Path
from datetime import datetime, timedelta
import subprocess, json, re
from urllib.parse import quote

base=Path(__file__).resolve().parent
owner='irmia2026'
def fetch(path):
    return json.loads(subprocess.check_output(['gh','api','repos/'+owner+'/'+path]))
events=[]
for repo in ['I.R.M.I.A','irmia_devkit_open','irmia-releases']:
    if fetch(repo)['visibility']!='public':
        continue
    url=f'https://github.com/{owner}/{repo}/'
    name='弥亚开发工具箱' if repo=='irmia_devkit_open' else 'I.R.M.I.A'
    if repo!='irmia-releases':
        for pr in fetch(repo+'/pulls?state=closed&sort=updated&per_page=100'):
            if not pr['merged_at'] or pr['user']['login'].endswith('[bot]'):continue
            title=re.sub(r'^[a-z]+(?:\([^)]*\))?[:：]\s*','',pr['title'])
            title={'适配 Ubuntu 后端与桌面客户端':'桌面版支持 Ubuntu','降低事件日志和 GUI 的常驻资源占用':'减少事件日志和桌面窗口的资源占用'}.get(title,title)
            events.append((pr['merged_at'],title,url+'pull/'+str(pr['number']),repo+str(pr['number'])))
    for r in fetch(repo+'/releases?per_page=10'):
        if r['draft'] or not r['published_at']:continue
        tag=r['tag_name']
        events.append((r['published_at'],name+' '+tag+(' 预发布' if r['prerelease'] else ' 发布'),url+'releases/tag/'+quote(tag,safe=''),name+tag))
rows=[];seen=set()
for dt,title,link,key in sorted(events,reverse=True):
    if key in seen:continue
    seen.add(key)
    date=(datetime.fromisoformat(dt.replace('Z','+00:00'))+timedelta(hours=8)).strftime('%Y.%m.%d')
    title=' '.join(title.split())
    rows.append([date,title,link])
    if len(rows)==3:break
if len(rows)!=3:raise RuntimeError('Insufficient public history')
(base/'news.json').write_bytes((json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode())
