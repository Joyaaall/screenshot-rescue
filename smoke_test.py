"""One compact end-to-end check, not a benchmark suite. Run with app running."""
import io,json,time,urllib.request,urllib.error,uuid
from PIL import Image,ImageDraw
from portable_fonts import load_font
BASE='http://127.0.0.1:8765'
def call(path,method='GET',body=None,headers=None):
    with urllib.request.urlopen(urllib.request.Request(BASE+path,data=body,method=method,headers=headers or {}),timeout=180) as r:return json.load(r)
def main():
    image=Image.new('RGB',(1000,600),'white'); draw=ImageDraw.Draw(image)
    font=load_font(38)
    draw.text((60,80),'Python installation error',font=font,fill='black')
    draw.text((60,160),'ModuleNotFoundError: missing package',font=font,fill='black')
    draw.text((60,250),'Payment INR 850.00',font=font,fill='black')
    draw.text((60,350),uuid.uuid4().hex[:8],font=font,fill='black')
    out=io.BytesIO();image.save(out,format='PNG');raw=out.getvalue()
    boundary='SmokeBoundary123'
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="smoke-python.png"\r\nContent-Type: image/png\r\n\r\n'.encode()+raw+f'\r\n--{boundary}--\r\n'.encode())
    headers={'Content-Type':'multipart/form-data; boundary='+boundary}
    result=call('/api/import','POST',body,headers); assert result['items'],result
    sid=result['items'][0]['id']
    duplicate=call('/api/import','POST',body,headers); assert duplicate['duplicates']==1,duplicate
    deadline=time.monotonic()+240
    while time.monotonic()<deadline:
        item=call('/api/screenshots/'+sid)
        if item['status'] in ('ready','failed'):break
        time.sleep(2)
    assert item['status']=='ready',item
    assert 'python' in item['ocr_text'].lower(),item
    result=call('/api/search?q=Python&mode=exact');assert any(x['id']==sid for x in result['items']),result
    result=call('/api/search?q=payment&mode=exact&amount=850');assert any(x['id']==sid for x in result['items']),result
    result=call('/api/search?q=payment&mode=exact&amount=851');assert not any(x['id']==sid for x in result['items']),result
    print('PASS: upload, duplicate detection, real OCR, exact search, amount isolation')
    current=call('/api/status')
    if current['model_status']=='ready':
        assert not item.get('error'),item
        result=call('/api/search?q=Python%20installation%20problem&mode=semantic')
        assert any(x['id']==sid for x in result['items']),result
        print('PASS: real image/text indexing and semantic retrieval path (not an accuracy benchmark)')
    call('/api/screenshots/'+sid,'DELETE')
    assert not any(x['id']==sid for x in call('/api/screenshots')['items'])
    print('PASS: deletion. Smoke image removed.'); print(json.dumps(call('/api/status'),indent=2))
if __name__=='__main__':main()
