"""Screenshot Rescue — localhost-only image library and hybrid retrieval."""
import os
from pathlib import Path
from runtime_config import CPU_THREADS, SEMANTIC_ENABLED
ROOT=Path(__file__).resolve().parent
for key,value in {'HF_HOME':str(ROOT/'.cache/huggingface'),'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_HUB_DISABLE_TELEMETRY':'1','DO_NOT_TRACK':'1'}.items():os.environ[key]=value
import asyncio,hashlib,io,queue,re,sqlite3,threading,time,uuid
from contextlib import asynccontextmanager
from datetime import datetime,timezone
from decimal import Decimal,InvalidOperation
from functools import lru_cache
import numpy as np
from PIL import Image,ImageOps,UnidentifiedImageError
from fastapi import FastAPI,File,UploadFile,HTTPException,Request
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from phase1.retrieval import keyword_rank,fuse,amount_candidates
DATA=ROOT/'data'; ORIGINALS=DATA/'originals'; THUMBS=DATA/'thumbnails'
for folder in (ORIGINALS,THUMBS,ROOT/'static'):folder.mkdir(parents=True,exist_ok=True)
Image.MAX_IMAGE_PIXELS=25_000_000
DB=DATA/'library.sqlite3'
def connect():
    con=sqlite3.connect(DB,timeout=30);con.row_factory=sqlite3.Row;con.execute('PRAGMA secure_delete=ON');return con
with connect() as con:
    con.execute('PRAGMA journal_mode=WAL')
    con.execute('CREATE TABLE IF NOT EXISTS screenshots (id TEXT PRIMARY KEY, hash TEXT UNIQUE NOT NULL, filename TEXT, created_at TEXT, width INTEGER,height INTEGER,status TEXT,ocr_text TEXT DEFAULT \'\', error TEXT, image_vector BLOB,text_vector BLOB)')
jobs=queue.Queue(); mutation=threading.RLock(); model_lock=threading.Lock()
state={'model_status':'loading','model_error':None,'ocr_status':'loading','model_name':'EmbeddingGemma 2 · text + vision' if SEMANTIC_ENABLED else 'OCR/text-only mode'}
model=None;ocr=None

def item(row):
    d=dict(row)
    for key in ('hash','image_vector','text_vector'):d.pop(key,None)
    d['thumbnail_url']=f'/api/screenshots/{d["id"]}/thumbnail';d['original_url']=f'/api/screenshots/{d["id"]}/original'
    return d

def get_row(sid):
    with connect() as con:row=con.execute('SELECT * FROM screenshots WHERE id=?',(sid,)).fetchone()
    if row is None:raise HTTPException(404,'Screenshot not found')
    return row

def vector(value,prompt=None):
    args={'normalize_embeddings':True,'convert_to_numpy':True,'show_progress_bar':False}
    if prompt:args['prompt_name']=prompt
    with model_lock:v=model.encode(value,**args)
    v=np.asarray(v,dtype=np.float32).reshape(-1)
    if not np.isfinite(v).all() or not np.linalg.norm(v):raise ValueError('Invalid embedding produced by model')
    return v

@lru_cache(maxsize=96)
def query_vector(q):return vector(q,'SearchQuery')

def worker():
    global model,ocr
    try:
        from rapidocr import RapidOCR
        ocr=RapidOCR(params={'Global.model_root_dir':str(ROOT/'models/ocr'),'Global.log_level':'error','EngineConfig.onnxruntime.intra_op_num_threads':CPU_THREADS,'EngineConfig.onnxruntime.inter_op_num_threads':1})
        state['ocr_status']='ready'
    except Exception as exc:state['ocr_status']='error: '+str(exc)[:300]
    try:
        if not SEMANTIC_ENABLED:
            raise RuntimeError('Semantic model disabled by RESCUE_SEMANTIC=0; OCR/text-only mode')
        import torch
        from sentence_transformers import SentenceTransformer
        torch.set_num_threads(CPU_THREADS)
        torch.set_num_interop_threads(1)
        model=SentenceTransformer(str(ROOT/'models/embeddinggemma-2'),device='cpu',local_files_only=True,config_kwargs={'audio_config':None},model_kwargs={'torch_dtype':torch.float32,'low_cpu_mem_usage':True})
        model.max_seq_length=1024
        vector('startup check','SearchQuery')
        state['model_status']='ready'
    except Exception as exc:
        model=None;state['model_status']='error';state['model_error']=str(exc)[:600]
    while True:
        sid=jobs.get()
        try:
            with connect() as con:
                row=con.execute('SELECT * FROM screenshots WHERE id=?',(sid,)).fetchone()
                if row is None:continue
                con.execute("UPDATE screenshots SET status='processing',error=NULL WHERE id=?",(sid,))
            if ocr is None:raise RuntimeError(state['ocr_status'])
            path=ORIGINALS/(sid+'.png')
            result=ocr(str(path))
            text='\n'.join(getattr(result,'txts',None) or [])
            iv=tv=None; warning=None
            if model is not None:
                try:
                    iv=vector({'image':str(path)}).tobytes()
                    if text.strip():tv=vector(text[:6000],'Document').tobytes()
                except Exception as exc:warning='Semantic indexing failed; OCR search available. '+str(exc)[:250]
            with mutation,connect() as con:
                con.execute("UPDATE screenshots SET status='ready',ocr_text=?,image_vector=?,text_vector=?,error=? WHERE id=?",(text,iv,tv,warning,sid))
        except Exception as exc:
            with connect() as con:con.execute("UPDATE screenshots SET status='failed',error=? WHERE id=?",(str(exc)[:500],sid))
        finally:jobs.task_done()

@asynccontextmanager
async def lifespan(app):
    with connect() as con:
        con.execute("UPDATE screenshots SET status='queued' WHERE status='processing'")
        for row in con.execute("SELECT id FROM screenshots WHERE status='queued'"):jobs.put(row['id'])
    threading.Thread(target=worker,daemon=True,name='indexer').start()
    yield

app=FastAPI(title='Screenshot Rescue',lifespan=lifespan,docs_url=None,redoc_url=None)
@app.middleware('http')
async def local_guard(request:Request,call_next):
    host=request.headers.get('host','').split(':')[0]
    if host not in ('localhost','127.0.0.1','testserver'):return JSONResponse({'detail':'Localhost only'},status_code=403)
    origin=request.headers.get('origin')
    if origin and origin not in ('http://127.0.0.1:8765','http://localhost:8765'):return JSONResponse({'detail':'Cross-origin request blocked'},status_code=403)
    length=request.headers.get('content-length')
    if length and int(length)>150*1024*1024:return JSONResponse({'detail':'Batch too large. Upload less than 150 MB.'},status_code=413)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'"
    return response

@app.get('/api/status')
def status():
    with connect() as con:counts=dict(con.execute('SELECT status,count(*) FROM screenshots GROUP BY status').fetchall())
    return {**state,'cpu_threads':CPU_THREADS,'semantic_enabled':SEMANTIC_ENABLED,'total':sum(counts.values()),'ready':counts.get('ready',0),'processing':counts.get('queued',0)+counts.get('processing',0),'failed':counts.get('failed',0)}

@app.get('/api/screenshots')
def listing():
    with connect() as con:rows=con.execute('SELECT * FROM screenshots ORDER BY created_at DESC').fetchall()
    return {'items':[item(r) for r in rows],'total':len(rows)}

@app.post('/api/import')
async def import_files(files:list[UploadFile]=File(...)):
    if len(files)>100:raise HTTPException(400,'Import at most 100 images per batch')
    items=[];errors=[];duplicates=0
    for upload in files:
        sid=None
        try:
            raw=await upload.read(20*1024*1024+1)
            if len(raw)>20*1024*1024:raise ValueError('Image exceeds 20 MB')
            digest=hashlib.sha256(raw).hexdigest()
            with connect() as con:existing=con.execute('SELECT * FROM screenshots WHERE hash=?',(digest,)).fetchone()
            if existing:duplicates+=1;items.append(item(existing));continue
            with Image.open(io.BytesIO(raw)) as source:
                if source.format not in ('PNG','JPEG','WEBP'):raise ValueError('Use PNG, JPEG, or WebP images')
                image=ImageOps.exif_transpose(source).convert('RGB');image.load()
            if image.width*image.height>25_000_000:raise ValueError('Image exceeds 25 megapixels')
            sid=uuid.uuid4().hex
            image.save(ORIGINALS/(sid+'.png'))
            thumb=image.copy();thumb.thumbnail((480,480));thumb.save(THUMBS/(sid+'.jpg'),quality=85)
            filename=(upload.filename or 'Screenshot').replace('\\','/').split('/')[-1][:180]
            with mutation,connect() as con:
                con.execute('INSERT INTO screenshots (id,hash,filename,created_at,width,height,status) VALUES (?,?,?,?,?,?,?)',(sid,digest,filename,datetime.now(timezone.utc).isoformat(),image.width,image.height,'queued'))
            jobs.put(sid);items.append(item(get_row(sid)))
        except Exception as exc:
            if sid:
                (ORIGINALS/(sid+'.png')).unlink(missing_ok=True);(THUMBS/(sid+'.jpg')).unlink(missing_ok=True)
            errors.append({'filename':upload.filename,'error':str(exc)[:200]})
        finally:await upload.close()
    return {'items':items,'errors':errors,'duplicates':duplicates}

@app.get('/api/search')
def search(q:str='',mode:str='hybrid',amount:str=''):
    started=time.perf_counter();q=q.strip()[:1000]
    if mode not in ('hybrid','exact','semantic'):raise HTTPException(400,'Unknown search mode')
    with connect() as con:rows=con.execute("SELECT * FROM screenshots WHERE status='ready' ORDER BY created_at DESC").fetchall()
    byid={r['id']:r for r in rows};texts={r['id']:r['ocr_text'] for r in rows}
    names={r['id']:r['ocr_text']+' '+r['filename'] for r in rows}
    allowed=amount_candidates(q,texts)
    if amount.strip():
        try:
            if not re.fullmatch(r'\d+(?:,\d{3})*(?:\.\d{1,2})?',amount.strip()):raise ValueError()
            match=amount_candidates('INR '+amount.strip(),texts)
            allowed=list(set(match) if allowed is None else set(match)&set(allowed))
        except (ValueError,InvalidOperation):raise HTTPException(400,'Enter an amount like 850 or 850.00')
    exact=keyword_rank(q,names) if q else list(byid)
    rankings=[];semantic_ids=set();warnings=[]
    if mode!='semantic':rankings.append(exact)
    if q and mode!='exact':
        if model is None:
            if mode=='semantic':raise HTTPException(503,'Semantic model is not ready. Use text search meanwhile.')
            warnings.append('Semantic model unavailable; showing OCR text matches.')
        else:
            v=query_vector(q)
            for column in ('image_vector','text_vector'):
                scores=[]
                for row in rows:
                    if row[column]:scores.append((float(np.dot(v,np.frombuffer(row[column],dtype=np.float32))),row['id']))
                ordered=[sid for _,sid in sorted(scores,reverse=True)[:30]]
                semantic_ids.update(ordered);rankings.append(ordered)
    if not q:rankings=[list(byid)]
    ranked=fuse(rankings,allowed=allowed)[:60]
    output=[]
    exact_set=set(exact)
    for sid in ranked:
        d=item(byid[sid]);d['match_type']='Text + semantic' if sid in exact_set and sid in semantic_ids else 'Text match' if sid in exact_set and q else 'Semantic similarity' if q else 'Library'
        if allowed is not None:d['match_type']='Exact amount · '+d['match_type']
        output.append(d)
    return {'items':output,'elapsed_ms':round((time.perf_counter()-started)*1000),'query':q,'mode':mode,'warnings':warnings}

@app.get('/api/screenshots/{sid}')
def detail(sid:str):return item(get_row(sid))

@app.get('/api/screenshots/{sid}/original')
def original(sid:str):
    row=get_row(sid);return FileResponse(ORIGINALS/(row['id']+'.png'),media_type='image/png')

@app.get('/api/screenshots/{sid}/thumbnail')
def thumbnail(sid:str):
    row=get_row(sid);return FileResponse(THUMBS/(row['id']+'.jpg'),media_type='image/jpeg')

@app.post('/api/screenshots/{sid}/retry')
def retry(sid:str):
    with mutation,connect() as con:
        row=get_row(sid)
        if row['status'] in ('queued','processing'):return item(row)
        con.execute("UPDATE screenshots SET status='queued',error=NULL WHERE id=?",(sid,))
    jobs.put(sid);return item(get_row(sid))

@app.delete('/api/screenshots/{sid}')
def delete(sid:str):
    with mutation,connect() as con:
        row=get_row(sid)
        if row['status']=='processing':raise HTTPException(409,'Indexing this image. Try deletion again when it finishes.')
        con.execute('DELETE FROM screenshots WHERE id=?',(sid,))
        (ORIGINALS/(sid+'.png')).unlink(missing_ok=True);(THUMBS/(sid+'.jpg')).unlink(missing_ok=True)
    with connect() as con:con.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    return {'deleted':True}

app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/')
def home():return FileResponse(ROOT/'static/index.html')

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=8765,access_log=False)
