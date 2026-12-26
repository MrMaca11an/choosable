"""Get candidate page photos, keep only Commons files with an explicit allowed license.
Review manifest manually before publication; no unlicensed images are accepted.
"""
import concurrent.futures as cf, hashlib, html, json, os, re, ssl, time
from pathlib import Path
from urllib import parse, request
from PIL import Image
from io import BytesIO
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'web/assets/food'
OUT.mkdir(parents=True,exist_ok=True)
CTX=ssl.create_default_context(cafile=os.environ.get('CODEX_PROXY_CERT') or None)
UA='Choosable/1.0 (https://github.com/MrMaca11an/choosable; food photo catalog; contact repository owner)'
def get(base,params=None):
    url=base+('?' + parse.urlencode(params) if params else '')
    req=request.Request(url,headers={'User-Agent':UA,'Accept':'*/*'})
    with request.urlopen(req,context=CTX,timeout=22) as res:
        return res.read(12*1024*1024)
def api(base,**kw):
    return json.loads(get(base,dict(format='json',formatversion=2,**kw)))
def clean(x):
    return html.unescape(re.sub('<[^>]+>',' ',x or '')).strip()
def load_topics():
    a=json.loads((ROOT/'catalog.json').read_text())
    b=json.loads((ROOT/'ingredients.json').read_text())
    return a,b
def resolve(topics):
    out={}
    for i in range(0,len(topics),25):
        q=api('https://en.wikipedia.org/w/api.php',action='query',redirects=1,titles='|'.join(topics[i:i+25]),prop='pageimages',piprop='name')
        info=q.get('query',{})
        mapping={p['title']:p.get('pageimage') for p in info.get('pages',[])}
        for r in reversed(info.get('redirects',[])): mapping[r['from']]=mapping.get(r['to'])
        out.update(mapping)
    return out
def metadata(names):
    out={}
    for i in range(0,len(names),16):
        q=api('https://commons.wikimedia.org/w/api.php',action='query',titles='|'.join('File:'+x for x in names[i:i+16]),prop='imageinfo',iiprop='url|extmetadata|mime',iiurlwidth=640)
        for p in q.get('query',{}).get('pages',[]):
            if p.get('imageinfo'):out[p['title'].removeprefix('File:').replace(' ','_')]=p['imageinfo'][0]
    return out
def process(row,photo,info):
    if not photo or not info:return None
    m=info.get('extmetadata',{})
    getval=lambda k:clean(m.get(k,{}).get('value',''))
    lic=getval('LicenseShortName')
    if not (lic.startswith(('CC BY','CC0','Public domain')) or lic=='PD'):return None
    artist=getval('Artist') or getval('Credit')
    if not artist and not lic.startswith(('CC0','Public domain','PD')):return None
    url=info.get('thumburl') or info.get('url')
    if not url or not url.startswith(('https://upload.wikimedia.org/','https://thumb.wikimedia.org/')):return None
    key=hashlib.sha256(photo.encode()).hexdigest()[:16]
    file=OUT/(key+'.webp')
    try:
        if not file.exists():
            data=get(url); im=Image.open(BytesIO(data)); im.thumbnail((650,650)); im.convert('RGB').save(file,'WEBP',quality=78)
        return dict(path='/assets/food/'+file.name,source=info.get('descriptionurl'),author=artist or 'Public domain',license=lic,license_url=getval('LicenseUrl'),file=photo,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),changes='Scaled and converted to WebP')
    except Exception as e:
        print('SKIP',row['name'],str(e),flush=True)
def main():
    a,b=load_topics(); rows=a+b
    topics=list(dict.fromkeys(x['topic'] for x in rows))
    photos=resolve(topics); names=list(dict.fromkeys(x for x in photos.values() if x))
    info=metadata(names)
    def task(row):
        photo=photos.get(row['topic']); return row,process(row,photo,info.get(photo.replace(' ','_')) if photo else None)
    with cf.ThreadPoolExecutor(max_workers=5) as pool:
        for row,media in pool.map(task,rows):
            if media:row['media']=media
            else:row.pop('media',None)
            print(row['name'],media['file'] if media else 'NO LICENSED PHOTO',flush=True)
    for name,data in [('catalog.json',a),('ingredients.json',b)]:
        (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Photos',sum('media' in r for r in rows),'/',len(rows))
if __name__=='__main__':main()
