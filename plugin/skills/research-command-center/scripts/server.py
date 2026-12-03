"""Single-instance research job API. No public network binding by default."""
import contextlib, fcntl, hashlib, hmac, json, os, re, sqlite3, sys, threading, time, uuid
from pathlib import Path
from typing import Annotated, Literal
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, Field, ConfigDict
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'independent-runtime'/'scripts'))
import runtime

TERMINAL={'completed','partial','failed','cancelled'}
MAX_BODY=64000
class BodyLimit:
    def __init__(self,app): self.app=app
    async def __call__(self,scope,receive,send):
        if scope['type']!='http': return await self.app(scope,receive,send)
        chunks=[]; total=0
        while True:
            msg=await receive()
            if msg['type']=='http.disconnect': return
            part=msg.get('body',b''); total+=len(part)
            if total>MAX_BODY:
                return await JSONResponse({'detail':'Request too large'},413)(scope,receive,send)
            chunks.append(part)
            if not msg.get('more_body',False):break
        pending=True
        async def replay():
            nonlocal pending
            if pending: pending=False;return {'type':'http.request','body':b''.join(chunks),'more_body':False}
            return await receive()
        await self.app(scope,replay,send)

class Source(BaseModel):
    model_config=ConfigDict(extra='forbid')
    id:str=Field(min_length=1,max_length=100); citation:str=Field(min_length=1,max_length=1000); excerpt:str=Field(min_length=1,max_length=12000)
class Project(BaseModel):
    model_config=ConfigDict(extra='forbid')
    title:str=Field(min_length=1,max_length=120)
class Job(BaseModel):
    model_config=ConfigDict(extra='forbid')
    question:str=Field(min_length=1,max_length=12000)
    sources:list[Source]=Field(default_factory=list,max_length=40)
    max_calls:int=Field(default=16,ge=1,le=32)
    max_output_tokens:int=Field(default=1600,ge=256,le=8000)
    parallel:int=Field(default=4,ge=1,le=8)
    confirm_biomedical:Literal[True]
    public_data_only:Literal[True]
    authorize_api_cost:bool=False

class Service:
    def __init__(self,root,users,model,worker_factory,mode='disabled',rates=None,poll=.15):
        self.root=Path(root).resolve(); self.root.mkdir(mode=0o700,parents=True,exist_ok=True);self.root.chmod(0o700)
        self.path=self.root/'jobs.sqlite'; self.users=users;self.model=model;self.factory=worker_factory;self.mode=mode;self.rates=rates;self.poll=poll;self.stop=threading.Event()
        if not users or len(set(users.values()))!=len(users) or any(not re.fullmatch(r'[a-f0-9]{64}',v) for v in users.values()): raise ValueError('Configure unique SHA-256 token hashes for each user')
        if mode not in ('disabled','live','fixture'): raise ValueError('invalid mode')
        if mode=='live' and (not model or not os.environ.get('OPENAI_API_KEY')): raise ValueError('Live mode requires API key and model')
        if rates is not None and (len(rates)!=2 or any(not isinstance(v,(int,float)) or not 0<=v<=10000 for v in rates)):raise ValueError('Invalid per-million-token rates')
        self.lockfile=open(self.root/'service.lock','a+'); self.lockfile.close()
        with self.db() as db:
            db.executescript('CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,owner TEXT NOT NULL,title TEXT NOT NULL,created REAL NOT NULL); CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,project TEXT NOT NULL,status TEXT NOT NULL,parallel INTEGER NOT NULL,created REAL NOT NULL,updated REAL NOT NULL,mode TEXT NOT NULL,input_rate REAL,output_rate REAL); CREATE INDEX IF NOT EXISTS queue ON jobs(status,created); CREATE INDEX IF NOT EXISTS owner ON projects(owner);')
        self.path.chmod(0o600)
    @contextlib.contextmanager
    def db(self):
        with contextlib.closing(sqlite3.connect(self.path,timeout=10)) as db,db:
            db.row_factory=sqlite3.Row; db.execute('PRAGMA busy_timeout=10000');yield db
    def auth(self,authorization):
        if not authorization or not authorization.startswith('Bearer ') or len(authorization)>300:raise HTTPException(401,'Authentication required',headers={'WWW-Authenticate':'Bearer'})
        candidate=hashlib.sha256(authorization[7:].encode()).hexdigest(); user=None
        for name,digest in self.users.items():
            if hmac.compare_digest(candidate,digest):user=name
        if user is None:raise HTTPException(401,'Invalid token')
        return user
    def owned(self,db,user,job):
        row=db.execute('SELECT j.* FROM jobs j JOIN projects p ON p.id=j.project WHERE j.id=? AND p.owner=?',(job,user)).fetchone()
        if not row:raise HTTPException(404,'Job not found')
        return dict(row)
    def runpath(self,job):return self.root/(uuid.UUID(job).hex+'.sqlite')
    def command(self,job):
        if self.stop.is_set():return 'pause'
        with self.db() as db:r=db.execute('SELECT status FROM jobs WHERE id=?',(job,)).fetchone()
        return 'run' if r and r['status']=='running' else 'stop'
    def snapshot(self,row):
        data=dict(row); rep=runtime.report(self.runpath(data['id'])); tasks=rep['tasks']; totals={'input_tokens':0,'output_tokens':0}; measured=0
        for t in tasks.values():
            usage=(t.get('metadata') or {}).get('usage')
            if isinstance(usage,dict) and all(type(usage.get(k)) is int and usage[k]>=0 for k in totals):
                measured+=1
                for k in totals:totals[k]+=usage[k]
        estimate=None
        if data['mode']=='live' and data['input_rate'] is not None and data['output_rate'] is not None:
            estimate=(totals['input_tokens']*data['input_rate']+totals['output_tokens']*data['output_rate'])/1e6
        data.update(report=rep,usage={**totals,'measured_responses':measured,'unmeasured_attempts':max(0,rep['attempted_calls']-measured),'estimated_usd':estimate,'notice':'Estimate from recorded token usage and configured rates; not an invoice or hard dollar limit. Cached pricing and failed/uncertain requests may differ. Fixture usage is synthetic.'})
        return data
    def recover(self):
        # Only service-owned run DBs, under exclusive OS process lock. Never share with CLI.
        with self.db() as db:
            stale=db.execute("SELECT id,status FROM jobs WHERE status IN ('running','pausing','cancelling')").fetchall()
            for row in stale:
                path=self.runpath(row['id']); Path(str(path)+'.lock').unlink(missing_ok=True)
                if path.exists():
                    with contextlib.closing(runtime.open_db(path)) as r,r:r.execute("UPDATE tasks SET status='failed',error='interrupted; possible charge; no retry',ended=? WHERE status='running'",(time.time(),))
                db.execute('UPDATE jobs SET status=?,updated=? WHERE id=?',('cancelled' if row['status']=='cancelling' else 'paused',time.time(),row['id']))
    def loop(self):
        while not self.stop.is_set():
            job=None
            with self.db() as db:
                db.execute('BEGIN IMMEDIATE')
                if self.mode!='disabled':
                    r=db.execute("SELECT * FROM jobs WHERE status='queued' AND mode=? ORDER BY created LIMIT 1",(self.mode,)).fetchone()
                    if r:
                        job=dict(r);db.execute("UPDATE jobs SET status='running',updated=? WHERE id=?",(time.time(),job['id']))
            if not job:self.stop.wait(self.poll);continue
            status='failed'
            try:
                path=self.runpath(job['id'])
                with contextlib.closing(runtime.open_db(path)) as r:cfg=runtime.config(r)
                rep=runtime.run(path,self.factory(cfg),job['parallel'],control=lambda:self.command(job['id']))
                tasks=rep['tasks']; status='completed' if all(t['status']=='done' for t in tasks.values()) else 'partial'
            except Exception: status='failed'  # don't leak secrets/remote response bodies
            with self.db() as db:
                cur=db.execute('SELECT status FROM jobs WHERE id=?',(job['id'],)).fetchone()['status']
                if cur=='cancelling':status='cancelled'
                elif cur=='pausing' or self.stop.is_set():status='paused'
                db.execute('UPDATE jobs SET status=?,updated=? WHERE id=?',(status,time.time(),job['id']))
    def action(self,user,job,action):
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE'); row=self.owned(db,user,job); old=row['status']; transitions={'pause':{'queued':'paused','running':'pausing'},'cancel':{'queued':'cancelled','paused':'cancelled','running':'cancelling','pausing':'cancelling'},'resume':{'paused':'queued'}}
            new=transitions[action].get(old)
            if not new:raise HTTPException(409,'Action not allowed in current state')
            if action=='resume' and (self.mode=='disabled' or row['mode']!=self.mode):raise HTTPException(409,'Original execution mode unavailable')
            db.execute('UPDATE jobs SET status=?,updated=? WHERE id=?',(new,time.time(),job));return {'id':job,'status':new}

def fixture(role,context):
    time.sleep(.04);return {'summary':'Fixture output: '+role,'evidence_ids':[],'limitations':['Synthetic test, not research evidence'],'disposition':'ready' if role in runtime.GATES else 'not_applicable'},{'fixture':True,'usage':{'input_tokens':10,'output_tokens':5}}

def create_app(root,users,model,worker_factory,mode='disabled',rates=None):
    service=Service(root,users,model,worker_factory,mode,rates)
    @asynccontextmanager
    async def lifespan(app):
        fd=open(service.root/'service.lock','a+')
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:fd.close();raise RuntimeError('Data directory already served')
        service.stop.clear();service.recover();thread=threading.Thread(target=service.loop,name='research-queue',daemon=True);thread.start()
        try:yield
        finally:
            service.stop.set();thread.join() # drain in-flight bounded API requests before releasing lock
            fd.close()
    app=FastAPI(title='Co-Scientist 4.1',version='4.1.0',lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(BodyLimit)
    @app.middleware('http')
    async def security(request:Request,call_next):
        res=await call_next(request);res.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"});return res
    def user(authorization:Annotated[str|None,Header()]=None):return service.auth(authorization)
    @app.exception_handler(runtime.WorkerError)
    async def invalid(request,exc):return JSONResponse({'detail':'Invalid research inputs or runtime unavailable'},400)
    @app.get('/health')
    def health():return {'status':'ok','version':'4.1.0'}
    @app.get('/',response_class=HTMLResponse)
    def dashboard():return Path(__file__).with_name('dashboard.html').read_text()
    @app.get('/dashboard.js')
    def js():return Response(Path(__file__).with_name('dashboard.js').read_text(),media_type='application/javascript')
    @app.get('/dashboard.css')
    def css():return Response(Path(__file__).with_name('dashboard.css').read_text(),media_type='text/css')
    @app.get('/api/session')
    def session(who=Depends(user)):return {'user':who,'mode':service.mode,'model':service.model,'rates_usd_per_million':service.rates}
    @app.post('/api/projects',status_code=201)
    def project(body:Project,who=Depends(user)):
        pid=str(uuid.uuid4()); title=body.title.strip()
        if not title:raise HTTPException(422,'Title required')
        with service.db() as db:db.execute('INSERT INTO projects VALUES (?,?,?,?)',(pid,who,title,time.time()))
        return {'id':pid,'title':title}
    @app.get('/api/projects')
    def projects(who=Depends(user)):
        with service.db() as db:return [dict(r) for r in db.execute('SELECT id,title,created FROM projects WHERE owner=? ORDER BY created DESC LIMIT 100',(who,))]
    @app.post('/api/projects/{pid}/jobs',status_code=201)
    def submit(pid:uuid.UUID,body:Job,who=Depends(user)):
        if service.mode=='disabled':raise HTTPException(503,'Workers disabled')
        if service.mode=='live' and not body.authorize_api_cost:raise HTTPException(400,'API cost authorization required')
        jid=str(uuid.uuid4());path=service.runpath(jid)
        with service.db() as db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute('SELECT 1 FROM projects WHERE id=? AND owner=?',(str(pid),who)).fetchone():raise HTTPException(404,'Project not found')
            if db.execute("SELECT COUNT(*) FROM jobs j JOIN projects p ON j.project=p.id WHERE p.owner=? AND j.status IN ('queued','running','paused','pausing','cancelling')",(who,)).fetchone()[0]>=5:raise HTTPException(429,'Maximum five active jobs per user')
            runtime.init(path,body.question,[x.model_dump() for x in body.sources],service.model,body.max_calls,body.max_output_tokens)
            rates=service.rates or (None,None);db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?)',(jid,str(pid),'queued',body.parallel,time.time(),time.time(),service.mode,*rates))
        return {'id':jid,'status':'queued','mode':service.mode}
    @app.get('/api/projects/{pid}/jobs')
    def jobs(pid:uuid.UUID,who=Depends(user)):
        with service.db() as db:
            if not db.execute('SELECT 1 FROM projects WHERE id=? AND owner=?',(str(pid),who)).fetchone():raise HTTPException(404,'Project not found')
            return [dict(r) for r in db.execute('SELECT * FROM jobs WHERE project=? ORDER BY created DESC LIMIT 100',(str(pid),))]
    @app.get('/api/jobs/{job}')
    def detail(job:uuid.UUID,who=Depends(user)):
        with service.db() as db:row=service.owned(db,who,str(job))
        return service.snapshot(row)
    @app.post('/api/jobs/{job}/{action}')
    def control(job:uuid.UUID,action:Literal['pause','cancel','resume'],who=Depends(user)):return service.action(who,str(job),action)
    app.state.service=service;return app

def from_env():
    os.umask(0o077)
    users=json.loads(os.environ.get('CS_USER_TOKEN_HASHES','{}'));mode=os.environ.get('CS_MODE','disabled');model=os.environ.get('CS_MODEL','fixture-model' if mode=='fixture' else '')
    rates=json.loads(os.environ['CS_RATES_USD_PER_MILLION']) if 'CS_RATES_USD_PER_MILLION' in os.environ else None
    factory=(lambda cfg:fixture) if mode=='fixture' else (lambda cfg:runtime.APIWorker(cfg['model'],cfg['max_tokens'],timeout=90))
    return create_app(os.environ.get('CS_DATA_DIR','./private-data'),users,model,factory,mode,rates)
