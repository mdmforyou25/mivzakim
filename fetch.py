import re,json,html,gzip,time
import urllib.request,urllib.error,urllib.parse
from email.utils import parsedate_to_datetime
UA={'User-Agent':'Mozilla/5.0','Accept-Encoding':'identity'}
def get(u,depth=4):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25)
        b=r.read()
    except urllib.error.HTTPError as e:
        if e.code in (301,302,303,307,308) and depth:
            loc=e.headers.get('Location')
            if loc: return get(urllib.parse.urljoin(u,loc),depth-1)
        raise
    if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
    return b.decode('utf-8','ignore')
def tag(it,t):
    m=re.search(r'<%s(?:\s[^>]*)?>(.*?)</%s>'%(t,t),it,re.S)
    if not m: return ''
    s=m.group(1)
    c=re.match(r'\s*<!\[CDATA\[(.*)\]\]>\s*$',s,re.S)
    if c: s=c.group(1)
    return html.unescape(s).strip()
def clean(s):
    s=re.sub(r'(?i)<br\s*/?>','\n',s); s=re.sub(r'(?i)</p\s*>','\n\n',s)
    return re.sub(r'[ \t]+',' ',re.sub(r'<[^>]+>',' ',s).replace('&nbsp;',' ')).strip()
def body_from_page(u):
    try:
        h=get(u)
        m=re.search(r'"articleBody"\s*:\s*("(?:[^"\\]|\\.)*")',h)
        return json.loads(m.group(1)).strip() if m else ''
    except Exception:
        return ''
SOURCES=[
    ('ynet','https://www.ynet.co.il/Integration/StoryRss1854.xml','page'),
    ('walla','https://rss.walla.co.il/feed/22','desc'),
    ('maariv','https://www.maariv.co.il/Rss/RssFeedsMivzakiChadashot','page'),
]
out=[]
for src,url,mode in SOURCES:
    try:
        rss=get(url)
    except Exception as e:
        print(src,'FEED_FAIL',repr(e)); continue
    items=re.findall(r'<item>(.*?)</item>',rss,re.S)
    ok=0
    for it in items[:30]:
        title=tag(it,'title')
        link=tag(it,'link')
        if not title or not link: continue
        if mode=='desc':
            body=clean(tag(it,'description'))
        else:
            body=body_from_page(link); time.sleep(0.2)
        ts=0
        try: ts=parsedate_to_datetime(tag(it,'pubDate')).timestamp()
        except Exception: pass
        out.append({'id':'%s-%s'%(src,link.rstrip('/').rsplit('/',1)[-1]),'title':title,'text':body,'url':link,'time':tag(it,'pubDate'),'ts':ts,'src':src})
        ok+=1
    print(src,ok,'items')
old={}
try:
    old={o['id']:o for o in json.load(open('data.json',encoding='utf-8')).get('items',[])}
except Exception:
    old={}
for o in out: old[o['id']]=o
items=sorted(old.values(),key=lambda o:-o.get('ts',0))[:1500]
json.dump({'items':items},open('data.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('total',len(items),'withtext',sum(1 for o in items if o['text']))
