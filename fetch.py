import re,json,html,gzip,time
import urllib.request,urllib.error,urllib.parse
from email.utils import parsedate_to_datetime
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36','Accept-Encoding':'identity','Accept':'application/rss+xml,application/xml,text/xml;q=0.9,*/*;q=0.8','Accept-Language':'he,en;q=0.8'}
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
old={}
try:
    old={o['id']:o for o in json.load(open('data.json',encoding='utf-8')).get('items',[])}
except Exception:
    old={}
SOURCES=[
    ('ynet','https://www.ynet.co.il/Integration/StoryRss1854.xml','page',None),
    ('ynet','https://www.ynet.co.il/Integration/StoryRss2.xml','page',None),
    ('walla','https://rss.walla.co.il/feed/22','desc',None),
    ('walla','https://rss.walla.co.il/feed/1','desc',None),
    ('walla','https://rss.walla.co.il/feed/3','desc','ספורט'),
    ('walla','https://rss.walla.co.il/feed/4','desc','תרבות'),
    ('maariv','https://www.maariv.co.il/Rss/RssFeedsMivzakiChadashot','page',None),
    ('maariv','https://www.maariv.co.il/Rss/RssChadashot','page',None),
    ('ynet','https://www.ynet.co.il/Integration/StoryRss3.xml','page','ספורט'),
    ('ynet','https://www.ynet.co.il/Integration/StoryRss6.xml','page','כלכלה'),
    ('i24','https://www.i24news.tv/he/rss','desc',None),
    ('srugim','https://www.srugim.co.il/feed/','desc',None),
]
out=[]
for src,url,mode,cat in SOURCES:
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
        iid='%s-%s'%(src,link.rstrip('/').rsplit('/',1)[-1])
        if mode=='desc':
            body=clean(tag(it,'description'))
        elif iid in old and old[iid].get('text'):
            body=old[iid]['text']
        else:
            body=body_from_page(link); time.sleep(0.2)
        ts=0
        try: ts=parsedate_to_datetime(tag(it,'pubDate')).timestamp()
        except Exception: pass
        o={'id':iid,'title':title,'text':body,'url':link,'time':tag(it,'pubDate'),'ts':ts,'src':src}
        if cat: o['cat']=cat
        out.append(o)
        ok+=1
    print(src,cat or '',ok,'items')
for o in out:
    if o['id'] in old and 'cat' not in o and 'cat' in old[o['id']]: o['cat']=old[o['id']]['cat']
    old[o['id']]=o
items=sorted(old.values(),key=lambda o:-o.get('ts',0))[:1500]
# audio: Hebrew speech (edge-tts) for the newest KEEP items; prune older mp3s.
# Fully guarded: any audio failure must never break the news refresh.
try:
    import os,asyncio
    os.makedirs('audio',exist_ok=True)
    KEEP=60
    recent_ids={o['id'] for o in items[:KEEP]}
    for fn in os.listdir('audio'):
        if fn.endswith('.mp3') and fn[:-4] not in recent_ids:
            os.remove(os.path.join('audio',fn))
    for o in items:
        if o['id'] not in recent_ids and 'audio' in o: del o['audio']
    todo=[o for o in items[:KEEP] if not os.path.exists('audio/%s.mp3'%o['id'])]
    if todo:
        import edge_tts
        async def tts_all():
            for o in todo:
                txt=(o.get('title','')+'. '+(o.get('text') or '')).strip()[:3000]
                if not txt: continue
                for attempt in (1,2):
                    try:
                        await edge_tts.Communicate(txt,'he-IL-AvriNeural').save('audio/%s.mp3'%o['id'])
                        print('tts ok',o['id']); break
                    except Exception as e:
                        print('tts fail',o['id'],attempt,repr(e)); await asyncio.sleep(2)
        asyncio.run(tts_all())
    for o in items[:KEEP]:
        if os.path.exists('audio/%s.mp3'%o['id']): o['audio']=1
except Exception as e:
    print('audio section skipped:',repr(e))
json.dump({'items':items},open('data.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('total',len(items),'withtext',sum(1 for o in items if o['text']),'withaudio',sum(1 for o in items if o.get('audio')))
