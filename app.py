from contextlib import asynccontextmanager
import threading,asyncio,time,hashlib,json,os,logging
from datetime import datetime,date
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import HTMLResponse,PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from records import assemble
from audit import audit
from publish import build, published, snapshot
from campus import expand
from sources import ROOT,scan,saved,SOURCES
import uvicorn
lock=threading.Lock()
state={'busy':False,'done':0,'total':len(SOURCES),'error':''}
last=0
pref=ROOT/'data/automatic.json'
automatic=pref.exists() and pref.read_text().strip()=='true'
def work():
    try:
        state.update(done=0,total=len(SOURCES),phase='')
        def progress(*args):
            state['done']+=1
        data=scan(progress)
        state['phase']='核查公告日期和专业'
        audit(data['results'])
        state['phase']='扫描国际平台和院校招聘页'
        rows,meta=expand()
        state['phase']='多语言检索与高校官网发现'
        def verified(i,total):
            state.update(phase=f'逐条核查官网 · {i} / {total}',done=i,total=total)
        build(assemble(),rows,meta,verified)
    except Exception:
        logging.exception('Scan interrupted')
        state['error']='扫描中断，保留最近一次数据'
    finally:
        state.update(busy=False,phase='')
def start():
    global last
    with lock:
        if not state['busy'] and (not last or time.monotonic()-last>60):
            state.update(busy=True,done=0,total=len(SOURCES),error='',phase='')
            last=time.monotonic()
            threading.Thread(target=work,daemon=True).start()
async def periodic():
    while True:
        stamp=snapshot().get('time') if automatic else None
        if automatic and (not last or time.monotonic()-last>=3600) and (not stamp or time.time()-datetime.fromisoformat(stamp).timestamp()>43200):start()
        await asyncio.sleep(60)
@asynccontextmanager
async def lifespan(app):
    task=asyncio.create_task(periodic())
    yield
    task.cancel()
app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(GZipMiddleware,minimum_size=800)
@app.middleware('http')
async def local_only(request,call_next):
    host=request.headers.get('host','').split(':')[0]
    if host not in ('127.0.0.1','localhost'):
        return PlainTextResponse('Local access only',status_code=403)
    if request.method=='POST':
        origin=request.headers.get('origin')
        if request.headers.get('x-radar')!='scan' or origin and origin!='http://'+request.headers['host']:
            return PlainTextResponse('Invalid origin',status_code=403)
    response=await call_next(request)
    response.headers['Cache-Control']='no-store'
    response.headers['X-Frame-Options']='DENY'
    return response
@app.post('/api/automatic')
def schedule(enabled:bool):
    global automatic
    pref.write_text(json.dumps(enabled))
    automatic=enabled
    return {'automatic':automatic}
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/')
def index():
    template=ROOT/'ui.template'
    if not template.exists():template=ROOT/'index.html'
    return HTMLResponse(template.read_text(encoding='utf-8').replace(' data-public>', '>'))
@app.get('/api/data')
def data():
    data=published()
    for r in data['results']:
        path='logos/'+hashlib.md5(r['school'].encode()).hexdigest()[:12]+'.png'
        r['logo']=path if (ROOT/'static'/path).is_file() else ''
    return data
@app.get('/api/status')
def status():
    data=published()
    return {**state,'elapsed':int(time.monotonic()-last) if last and state['busy'] else 0,'app':'PhD-Radar-Local','automatic':automatic,'total':state['total'] if state['busy'] else len(data['sources']),'stamp':data['time'],'version':data['version'],'cooldown':max(0,int(last+61-time.monotonic())) if last else 0}
@app.post('/api/scan')
def refresh(request:Request):
    if request.headers.get('x-radar')!='scan':raise HTTPException(403)
    start()
    return status()
if __name__=='__main__':uvicorn.run(app,host='127.0.0.1',port=3000)
