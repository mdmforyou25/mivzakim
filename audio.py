import os,asyncio,json
items=json.load(open('data.json',encoding='utf-8')).get('items',[])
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
    async def one(o):
        txt=(o.get('title','')+'. '+(o.get('text') or '')).strip()[:3000]
        if not txt: return
        for attempt in (1,2):
            try:
                await asyncio.wait_for(edge_tts.Communicate(txt,'he-IL-AvriNeural').save('audio/%s.mp3'%o['id']),timeout=25)
                print('tts ok',o['id']); return
            except Exception as e:
                print('tts fail',o['id'],attempt,repr(e)); await asyncio.sleep(2)
    async def main():
        import asyncio as a
        await a.gather(*[one(o) for o in todo[:20]])
    asyncio.run(main())
for o in items[:KEEP]:
    if os.path.exists('audio/%s.mp3'%o['id']): o['audio']=1
json.dump({'items':items},open('data.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('audio done; withaudio',sum(1 for o in items if o.get('audio')))
