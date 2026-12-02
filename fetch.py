import re,json,html,urllib.request,time
UA={'User-Agent':'Mozilla/5.0'}
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25).read().decode('utf-8','ignore')
rss=get('https://www.ynet.co.il/Integration/StoryRss1854.xml')
out=[]
for it in re.findall(r'<item>(.*?)</item>',rss,re.S)[:30]:
    g=lambda t:(re.search(r'<%s><!\[CDATA\[(.*?)\]\]></%s>'%(t,t),it,re.S) or [None,''])[1]
    link=g('link'); body=''
    try:
        h=get(link); m=re.search(r'"articleBody":\s*("(?:[^"\\]|\\.)*")',h)
        if m: body=json.loads(m.group(1))
    except Exception as e: pass
    out.append({'id':link.rsplit('/',1)[-1],'title':g('title').strip(),'text':body.strip(),'url':link,'time':g('pubDate')})
    time.sleep(0.3)
json.dump({'source':'ynet','items':out},open('data.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(len(out),sum(1 for o in out if o['text']))
