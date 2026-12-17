from pathlib import Path
import base64, hashlib, html, json, re, unicodedata
from xml.etree import ElementTree

root = Path(__file__).resolve().parent
config = json.loads((root/'主页.json').read_text(encoding='utf-8-sig'))
news = json.loads((root/'news.json').read_text(encoding='utf-8'))
portrait = base64.b64encode((root/'portrait.png').read_bytes()).decode()
ink, blue, gray = '#222b32', '#395c78', '#59646b'
escape = html.escape
images = {}

def units(s):
    return sum(1 if unicodedata.east_asian_width(c) in 'WF' else
               .33 if c in ' .ilI,' else .67 if c.islower() else .8 for c in s)

def wrap(s, limit):
    line = ''
    for token in re.findall(r'[a-zA-Z0-9._-]+|.', s):
        if line and units(line + token) > limit and token not in '。，？！、；：':
            yield line.rstrip()
            line = ''
        for c in token:
            if units(line+c)>limit+1:
                yield line
                line=''
            line += c
    if line:
        yield line

def draw(small):
    w, x = (440,24) if small else (880,52)
    right = w-x
    body, rows = [], []
    def line(y, start=x, color=ink):
        body.append(f'<path stroke="{color}" d="M{start} {y}H{right}"/>')
    def text(s,y,size,color=ink,left=x,weight=400,space=0,width=None):
        width = width or right-left
        size = min(size, (width-space*len(s))/max(1,units(s)))
        if size < 10:
            raise ValueError('请缩短标题或名称 '+s)
        body.append(f'<text x="{left}" y="{y}" font-size="{size:.2f}" fill="{color}" font-weight="{weight}" letter-spacing="{space}">{escape(s)}</text>')
    def row(name,h,alt,url=''):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Georgia,Source Han Serif CN,Songti SC,Noto Serif SC,SimSun,serif">'
               f'<rect width="100%" height="100%" fill="#faf8f1"/>'+''.join(body)+'</svg>')
        ElementTree.fromstring(svg)
        body.clear()
        path='assets/'+name+('-small' if small else '')+'.svg'
        images[path]=svg
        version=hashlib.sha256(svg.encode()).hexdigest()[:10]
        rows.append((path+'?v='+version,alt,url))
    line(20)
    n=124 if small else 188
    text(config['姓名'],100 if small else 119,44 if small else 62,weight=650,space=5 if small else 10,width=w-2*x-n-12)
    body.append(f'<image x="{right-n}" y="{24 if small else 33}" width="{n}" height="{n}" href="data:image/png;base64,{portrait}"/>')
    y,size,step=(170,15,27) if small else (170,19,32)
    for paragraph in config['介绍']:
        for part in wrap(paragraph,(w-2*x-(0 if small else n+12))/size-1):
            text(part,y,size,blue)
            y+=step
    height=max(y+7,229 if small else 244)
    line(height-4)
    row('intro',height,config['姓名']+' · '+''.join(config['介绍']))
    def section(name,title):
        text(title,42,21 if small else 24,weight=650,space=5)
        line(34,x+len(title)*29+16,'#b4b5ac')
        row(name,60,title)
    section('works',config['作品栏'])
    for i,item in enumerate(config['项目']):
        repo=item['仓库']
        if not re.fullmatch(r'[\w.-]+',repo) or repo in ('.','..'):
            raise ValueError('仓库字段只填仓库名')
        text(item['名称'],28,20 if small else 22,blue)
        size=14.5 if small else 17
        y=57
        for part in wrap(item['介绍'],(w-2*x)/size-.1):
            text(part,y,size,gray)
            y+=24
        row('project'+str(i),y-2,item['名称']+' · '+item['介绍'],'https://github.com/irmia2026/'+repo)
    section('notes',config['近况栏'])
    for i,(date,title,link) in enumerate(news):
        if not link.startswith('https://github.com/irmia2026/'):
            raise ValueError(link)
        offset,size=(120,15) if small else (200,19)
        text(date,30,13 if small else 16,gray)
        parts=list(wrap(title,(right-offset)/size-1))
        text(parts[0]+('…' if len(parts)>1 else ''),30,size,blue,offset)
        row('note'+str(i),46,date+' '+title,link)
    line(22)
    row('foot',48,'')
    return rows

tags=[]
for (desktop,alt,url),(mobile,_,_) in zip(draw(False),draw(True),strict=True):
    pic=f'<picture><source media="(max-width: 900px)" srcset="{mobile}"><img align="top" width="100%" src="{desktop}" alt="{escape(alt)}"></picture>'
    tags.append(f'<a href="{escape(url)}">{pic}</a>' if url else pic)
for path,data in images.items():
    (root/path).write_bytes(data.encode())
for path in (root/'assets').glob('project*.svg'):
    if re.fullmatch(r'project\d+(-small)?\.svg',path.name) and 'assets/'+path.name not in images:
        path.unlink()
(root/'README.md').write_bytes(('<!-- 自动生成。修改主页请编辑 主页.json，保存到 main 后会重新排版。 -->\n<p>'+''.join(tags)+'</p>\n').encode())
