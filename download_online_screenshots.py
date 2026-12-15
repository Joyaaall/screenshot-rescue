"""Collect 100 unique public documentation screenshots with provenance."""
from pathlib import Path
import io,json,hashlib,urllib.request,concurrent.futures,random,csv,zipfile
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'online-screenshots';IMAGES=OUT/'images';IMAGES.mkdir(parents=True,exist_ok=True)
HEADERS={'User-Agent':'ScreenshotRescue-public-demo-collection'}
TOPICS=['python','debugtest','terminal','sourcecontrol','configure','editing','datascience','containers','remote','nodejs','java','cpp','csharp','typescript','languages','getstarted','devcontainers','azure']
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers=HEADERS),timeout=35) as response:return response.read()
def main():
    tree=json.loads(fetch('https://api.github.com/repos/microsoft/vscode-docs/git/trees/main?recursive=1'))
    if tree.get('truncated'):raise RuntimeError('Source tree truncated')
    revision=tree['sha'];base='https://media.githubusercontent.com/media/microsoft/vscode-docs/'+revision+'/'
    license_url='https://raw.githubusercontent.com/microsoft/vscode-docs/'+revision+'/LICENSE.md'
    license_text=fetch(license_url).decode()
    (OUT/'SOURCE_LICENSE.md').write_text(license_text,encoding='utf-8')
    grouped={topic:[] for topic in TOPICS}
    for entry in tree['tree']:
        p=entry['path'];parts=p.split('/')
        if len(parts)<4 or parts[0]!='docs' or parts[1] not in grouped or not p.lower().endswith('.png'):continue
        if any(word in Path(p).stem.lower() for word in ['logo','icon','diagram','architecture','workflow','hero','banner','badge','overview-flow']):continue
        grouped[parts[1]].append(p)
    rng=random.Random(20261215)
    for group in grouped.values():rng.shuffle(group)
    candidates=[]
    while any(grouped.values()):
        for topic in TOPICS:
            if grouped[topic]:candidates.append(grouped[topic].pop())
    records=[];seen=set();errors=[]
    def get_image(path):
        try:
            raw=fetch(base+path)
            with Image.open(io.BytesIO(raw)) as im:
                im.verify()
            with Image.open(io.BytesIO(raw)) as im:width,height=im.size
            if width<600 or height<280 or width/height>3.7 or width*height>12_000_000:return None
            return path,raw,width,height
        except Exception as exc:return {'path':path,'error':str(exc)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for offset in range(0,len(candidates),24):
            for value in pool.map(get_image,candidates[offset:offset+24]):
                if not value:continue
                if isinstance(value,dict):errors.append(value);continue
                path,raw,width,height=value;digest=hashlib.sha256(raw).hexdigest()
                if digest in seen or len(records)>=100:continue
                seen.add(digest);topic=path.split('/')[1];filename=f'{len(records)+1:03d}-{topic}-{Path(path).name}'
                (IMAGES/filename).write_bytes(raw)
                records.append({'filename':filename,'topic':topic,'width':width,'height':height,'bytes':len(raw),'sha256':digest,'source_url':'https://github.com/microsoft/vscode-docs/blob/'+revision+'/'+path,'download_url':base+path,'source_revision':revision,'attribution':'Microsoft Corporation and vscode-docs contributors','license':'CC BY 3.0 US (documentation)','license_url':'https://creativecommons.org/licenses/by/3.0/us/'})
            (OUT/'manifest.json').write_text(json.dumps({'source_repository':'https://github.com/microsoft/vscode-docs','revision':revision,'images':records,'download_errors':errors},indent=2),encoding='utf-8')
            print('Collected',len(records),'of 100',flush=True)
            if len(records)==100:break
    if len(records)!=100:raise RuntimeError(f'Only collected {len(records)} valid unique screenshots')
    with (OUT/'manifest.csv').open('w',newline='',encoding='utf-8') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
    sheet=Image.new('RGB',(2000,1700),'#e8ebe5');draw=ImageDraw.Draw(sheet)
    for i,entry in enumerate(records):
        with Image.open(IMAGES/entry['filename']) as image:
            image=image.convert('RGB');image.thumbnail((190,140));x=(i%10)*200;y=(i//10)*170;sheet.paste(image,(x+(190-image.width)//2,y))
        draw.text((x+4,y+144),entry['filename'][:27],fill='black')
    sheet.save(OUT/'contact-sheet.jpg',quality=85)
    topics={t:sum(r['topic']==t for r in records) for t in TOPICS}
    (OUT/'README.md').write_text('# 100 public software screenshots\n\nDownloaded from Microsoft Visual Studio Code documentation. These are real public documentation images, not generated screenshots. Topics: '+', '.join(t for t,n in topics.items() if n)+'.\n\n## Import\nSelect only the 100 PNG files inside `images/` in Screenshot Rescue. They have NOT been automatically imported. On the small CPU server, start with 10–20 and let indexing finish before a larger batch.\n\n## Attribution\nMicrosoft Corporation and vscode-docs contributors. Documentation license: Creative Commons Attribution 3.0 United States. See SOURCE_LICENSE.md and manifest.csv/json for exact source URLs, dimensions, hashes and source revision. Images are downloaded without image-content modifications; filenames were changed for organization. Microsoft trademark/logo rights are not granted by the documentation license.\n\nRepository: https://github.com/microsoft/vscode-docs\nPinned source revision: '+revision+'\n\nThis is a developer-tools collection, not a representative personal gallery or a retrieval benchmark. It does not include real payment/receipt screenshots; use the separate synthetic demo collection for those examples. Public documentation screenshots may show example account or project names. Do not present them as your own personal screenshots.\n\nContact sheet: contact-sheet.jpg\n',encoding='utf-8')
    files=list(IMAGES.glob('*.png'))
    assert len(files)==100
    assert len({hashlib.sha256(p.read_bytes()).hexdigest() for p in files})==100
    for path in files:
        with Image.open(path) as im:im.verify()
    dest=ROOT/'online-screenshots-100.zip'
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_STORED) as archive:
        for path in sorted(OUT.rglob('*')):
            if path.is_file():archive.write(path,path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(dest) as archive:assert archive.testzip() is None
    print(json.dumps({'verified_images':len(files),'unique_hashes':len(seen),'total_image_bytes':sum(r['bytes'] for r in records),'topics':topics,'folder':str(OUT),'zip':str(dest),'zip_bytes':dest.stat().st_size},indent=2))
if __name__=='__main__':main()
