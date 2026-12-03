"""Co-Scientist Discovery OS: single-operator biomedical research ledger, Python 3.10+.
No model calls, clinical actions or automatic external transfers. Public searches are opt-in.
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import random
import re
import sqlite3
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

STAGES = ('knowledge','discovery','validation','scientific-review','ethics-review','pi-review','manuscript')
PROVIDERS = ('pubmed','europe-pmc','crossref','clinicaltrials')
class ResearchError(ValueError): pass

def require(ok, message):
    if not ok: raise ResearchError(message)
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def canonical(value): return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',',':'))
def digest(value): return hashlib.sha256(canonical(value).encode()).hexdigest()
def finite(value): return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)
def string(value, maximum=12000): return isinstance(value,str) and 0<len(value.strip())<=maximum

def fetch_json(url, params):
    # Only fixed HTTPS provider endpoints are constructed by search(); refuse redirects.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): raise ResearchError('provider redirect refused')
    req=urllib.request.Request(url+'?'+urllib.parse.urlencode(params),headers={'User-Agent':'Co-Scientist/10.0 public biomedical research','Accept':'application/json'})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=25) as r:
        data=r.read(4_000_001)
    require(len(data)<=4_000_000,'provider response exceeds limit')
    return json.loads(data)

def record(provider, ident, title, abstract='', doi='', pmid='', nct='', kind='metadata', flags=None):
    return {'provider':provider,'id':str(ident),'title':str(title or ''),'excerpt':str(abstract or '')[:8000], 'doi':str(doi or '').lower(),'pmid':str(pmid or ''),'nct':str(nct or ''),'access':kind,'flags':flags or []}

def search(provider, query, limit=10, fetch=fetch_json):
    require(provider in PROVIDERS and string(query,500) and type(limit) is int and 1<=limit<=25,'invalid provider, query or limit')
    if provider=='pubmed':
        base='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
        ids=fetch(base+'esearch.fcgi',{'db':'pubmed','term':query,'retmode':'json','retmax':limit,'tool':'co-scientist'})['esearchresult']['idlist'][:limit]
        if not ids:return []
        require(all(re.fullmatch(r'\d+',str(i)) for i in ids),'invalid PubMed IDs')
        from time import sleep
        if fetch is fetch_json: sleep(.4)
        data=fetch(base+'esummary.fcgi',{'db':'pubmed','id':','.join(ids),'retmode':'json','tool':'co-scientist'})['result']
        return [record(provider,i,data[i].get('title',''),doi=next((a.get('value','') for a in data[i].get('articleids',[]) if a.get('idtype')=='doi'),''),pmid=i,flags=[x for x in data[i].get('pubtype',[]) if re.search('retract|correct|erratum',x,re.I)]) for i in ids if i in data]
    if provider=='europe-pmc':
        data=fetch('https://www.ebi.ac.uk/europepmc/webservices/rest/search',{'query':query,'format':'json','resultType':'core','pageSize':limit})
        return [record(provider,str(x.get('source',''))+':'+str(x.get('id','')),x.get('title'),x.get('abstractText'),x.get('doi'),x.get('pmid'),kind='abstract' if x.get('abstractText') else 'metadata',flags=[str(x.get('pubType',''))] if re.search('retract|correct|erratum',str(x.get('pubType','')),re.I) else []) for x in data.get('resultList',{}).get('result',[])[:limit] if x.get('id')]
    if provider=='crossref':
        data=fetch('https://api.crossref.org/works',{'query.bibliographic':query,'rows':limit})
        return [record(provider,x['DOI'],(x.get('title') or [''])[0],doi=x['DOI'],flags=[str(z.get('type','update')) for z in x.get('update-to',[])]) for x in data['message']['items'][:limit] if x.get('DOI')]
    data=fetch('https://clinicaltrials.gov/api/v2/studies',{'query.term':query,'pageSize':limit,'format':'json'})
    out=[]
    for x in data.get('studies',[])[:limit]:
        p=x.get('protocolSection',{}); ident=p.get('identificationModule',{}); nct=ident.get('nctId','')
        if nct: out.append(record(provider,nct,ident.get('briefTitle'),p.get('descriptionModule',{}).get('briefSummary',''),nct=nct,kind='registry',flags=[p.get('statusModule',{}).get('overallStatus','unknown')]))
    return out

class Ledger:
    def __init__(self,path):
        os.umask(0o077); path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path); self.db.row_factory=sqlite3.Row; self.db.execute('PRAGMA foreign_keys=ON'); self.db.execute('PRAGMA busy_timeout=5000')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,title TEXT NOT NULL,department TEXT NOT NULL,parent TEXT REFERENCES projects(id),created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS searches(id TEXT PRIMARY KEY,project TEXT REFERENCES projects(id),provider TEXT,query TEXT,at TEXT,status TEXT,count INTEGER);
        CREATE TABLE IF NOT EXISTS evidence(project TEXT REFERENCES projects(id),hash TEXT,record TEXT,search_id TEXT REFERENCES searches(id),at TEXT,PRIMARY KEY(project,hash));
        CREATE TABLE IF NOT EXISTS edges(project TEXT,source_hash TEXT,claim TEXT,relation TEXT,note TEXT,PRIMARY KEY(project,source_hash,claim,relation),FOREIGN KEY(project,source_hash) REFERENCES evidence(project,hash));
        CREATE TABLE IF NOT EXISTS hypotheses(project TEXT REFERENCES projects(id),id TEXT,body TEXT,parent TEXT,elo REAL DEFAULT 1500,PRIMARY KEY(project,id),FOREIGN KEY(project,parent) REFERENCES hypotheses(project,id));
        CREATE TABLE IF NOT EXISTS matches(project TEXT REFERENCES projects(id),seq INTEGER PRIMARY KEY AUTOINCREMENT,a TEXT,b TEXT,score REAL,cycle INTEGER,before_a REAL,before_b REAL,after_a REAL,after_b REAL,rationale TEXT,evidence TEXT);
        CREATE TABLE IF NOT EXISTS evaluations(project TEXT REFERENCES projects(id),id TEXT,body TEXT,PRIMARY KEY(project,id));
        CREATE TABLE IF NOT EXISTS errors(project TEXT REFERENCES projects(id),id TEXT,body TEXT,PRIMARY KEY(project,id));
        CREATE TABLE IF NOT EXISTS stages(project TEXT REFERENCES projects(id),stage TEXT,decision TEXT,reviewer TEXT,artifact_hash TEXT,at TEXT,note TEXT,PRIMARY KEY(project,stage));''')
    def close(self): self.db.close()
    def project(self,title,department,parent=None):
        require(string(title,300) and string(department,100),'title and department required'); ident=str(uuid.uuid4())
        with self.db: self.db.execute('INSERT INTO projects VALUES(?,?,?,?,?)',(ident,title,department,parent,now()))
        return ident
    def check(self,p): require(self.db.execute('SELECT 1 FROM projects WHERE id=?',(p,)).fetchone() is not None,'unknown project')
    def retrieve(self,p,provider,query,limit=10,fetch=fetch_json):
        self.check(p); require(provider in PROVIDERS and string(query,500) and type(limit) is int and 1<=limit<=25,'invalid search'); sid=str(uuid.uuid4()); stamp=now()
        try: records=search(provider,query,limit,fetch)
        except Exception:
            with self.db:self.db.execute('INSERT INTO searches VALUES(?,?,?,?,?,?,?)',(sid,p,provider,query,stamp,'failed',0))
            raise ResearchError('retrieval failed; no fabricated records, see search log') from None
        with self.db:
            self.db.execute('INSERT INTO searches VALUES(?,?,?,?,?,?,?)',(sid,p,provider,query,stamp,'retrieved',len(records)))
            for r in records:self.db.execute('INSERT OR IGNORE INTO evidence VALUES(?,?,?,?,?)',(p,digest(r),canonical(r),sid,stamp))
        return {'search_id':sid,'count':len(records),'status':'retrieved','notice':'Bounded metadata/abstract search, not systematic or verified claim evidence.'}
    def evidence(self,p,query='',limit=25):
        self.check(p);require(type(limit) is int and 1<=limit<=100 and isinstance(query,str) and len(query)<=500,'invalid retrieval')
        terms=set(re.findall(r'\w+',query.lower())); out=[]
        for x in self.db.execute('SELECT * FROM evidence WHERE project=?',(p,)):
            r=json.loads(x['record']); words=set(re.findall(r'\w+', (r['title']+' '+r['excerpt']).lower())); score=len(terms&words)
            if not terms or score:out.append({'hash':x['hash'],'record':r,'at':x['at'],'lexical_score':score})
        return sorted(out,key=lambda x:(-x['lexical_score'],x['hash']))[:limit]
    def edge(self,p,h,claim,relation,note):
        self.check(p);require(relation in ('supports','contradicts','uncertain') and string(claim,2000) and string(note,4000),'invalid edge')
        with self.db:self.db.execute('INSERT INTO edges VALUES(?,?,?,?,?)',(p,h,claim,relation,note))
    def export_sources(self,p,query='',limit=10):
        records=[{'id':x['hash'][:32],'citation':x['record']['provider']+':'+x['record']['id']+' '+x['record']['title']+' [retrieved '+x['at']+'; '+x['record']['access']+']','excerpt':(x['record']['excerpt'] or 'Metadata only; no abstract or full text retrieved.')[:2000]} for x in self.evidence(p,query,limit)]
        require(len(canonical(records).encode())<=32000,'source export exceeds v4 runtime corpus limit; reduce limit');return records
    def hypothesis(self,p,ident,body,parent=None):
        self.check(p);require(string(ident,100) and isinstance(body,dict) and all(string(body.get(k),4000) for k in ('mechanism','prediction','falsifier')),'hypothesis mechanism, prediction and falsifier required')
        with self.db:self.db.execute('INSERT INTO hypotheses(project,id,body,parent) VALUES(?,?,?,?)',(p,ident,canonical(body),parent))
    def match(self,p,a,b,score,cycle,rationale,evidence):
        self.check(p);require(a!=b and finite(score) and score in (0,.5,1) and type(cycle) is int and 1<=cycle<=5 and string(rationale,4000) and isinstance(evidence,list) and len(evidence)<=25 and all(isinstance(x,str) for x in evidence),'invalid match')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE'); r={x['id']:x['elo'] for x in self.db.execute('SELECT id,elo FROM hypotheses WHERE project=? AND id IN (?,?)',(p,a,b))}; require(set(r)=={a,b},'unknown hypothesis')
            for h in evidence:require(self.db.execute('SELECT 1 FROM evidence WHERE project=? AND hash=?',(p,h)).fetchone(),'unknown evidence')
            require(not self.db.execute('SELECT 1 FROM matches WHERE project=? AND cycle=? AND ((a=? AND b=?) OR (a=? AND b=?))',(p,cycle,a,b,b,a)).fetchone(),'duplicate pair in cycle')
            before_a,before_b=r[a],r[b]; delta=32*(score-1/(1+10**((before_b-before_a)/400))); aa,bb=before_a+delta,before_b-delta
            self.db.execute('UPDATE hypotheses SET elo=? WHERE project=? AND id=?',(aa,p,a));self.db.execute('UPDATE hypotheses SET elo=? WHERE project=? AND id=?',(bb,p,b))
            self.db.execute('INSERT INTO matches(project,a,b,score,cycle,before_a,before_b,after_a,after_b,rationale,evidence) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(p,a,b,score,cycle,before_a,before_b,aa,bb,rationale,canonical(evidence)))
        return {a:aa,b:bb,'notice':'Heuristic ranking, not probability.'}
    def evaluate(self,p,ident,body):
        self.check(p);require(string(ident,100) and isinstance(body,dict) and string(body.get('model'),100) and string(body.get('dataset'),100) and body.get('split')=='held-out','held-out evaluation metadata required'); result=calibrate(body.get('forecasts')); row={**body,**result}
        with self.db:self.db.execute('INSERT INTO evaluations VALUES(?,?,?)',(p,ident,canonical(row)))
        return result
    def error(self,p,ident,body):
        self.check(p);require(string(ident,100) and isinstance(body,dict) and all(string(body.get(k),4000) for k in ('cause','severity','fix','regression_case')),'error record incomplete')
        with self.db:self.db.execute('INSERT INTO errors VALUES(?,?,?)',(p,ident,canonical(body)))
    def gate(self,p,stage,decision,reviewer,artifact_hash,note):
        self.check(p);require(stage in STAGES and decision in ('ready','revisions_required','insufficient_information','not_suitable') and string(reviewer,200) and isinstance(artifact_hash,str) and re.fullmatch('[a-f0-9]{64}',artifact_hash) and string(note,4000),'invalid stage decision')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE'); prior={x['stage']:x for x in self.db.execute('SELECT * FROM stages WHERE project=?',(p,))}; n=STAGES.index(stage)
            require(stage not in prior,'immutable stage; revise in a new linked project'); require(all(x in prior and prior[x]['decision']=='ready' for x in STAGES[:n]),'prior stage not ready')
            if stage=='pi-review':require(reviewer not in (prior['scientific-review']['reviewer'],prior['ethics-review']['reviewer']),'PI must be separately identified')
            if stage=='ethics-review':require(reviewer!=prior['scientific-review']['reviewer'],'separate advisory review identities required')
            self.db.execute('INSERT INTO stages VALUES(?,?,?,?,?,?,?)',(p,stage,decision,reviewer,artifact_hash,now(),note))
    def status(self,p):
        self.check(p); result={}
        for t in ('searches','evidence','edges','hypotheses','matches','evaluations','errors','stages'):
            result[t]=[dict(x) for x in self.db.execute('SELECT * FROM '+t+' WHERE project=?',(p,))]
        result['project']=dict(self.db.execute('SELECT * FROM projects WHERE id=?',(p,)).fetchone()); result['manuscript_ready']=any(x['stage']=='manuscript' and x['decision']=='ready' for x in result['stages']);result['notice']='Local recorded decisions; not independently verified approvals, recruitment authorization or clinical validation.';return result

def calibrate(rows):
    require(isinstance(rows,list) and 1<=len(rows)<=10000,'forecast rows required'); require(all(isinstance(x,dict) and set(x)=={'p','y'} and finite(x['p']) and 0<=x['p']<=1 and type(x['y']) is int and x['y'] in (0,1) for x in rows),'invalid forecast/label')
    return {'n':len(rows),'brier':sum((x['p']-x['y'])**2 for x in rows)/len(rows),'accuracy':sum((x['p']>=.5)==bool(x['y']) for x in rows)/len(rows)}
def route(candidates, allow, min_n, max_cost):
    require(isinstance(candidates,list) and isinstance(allow,list) and type(min_n) is int and min_n>0 and finite(max_cost) and max_cost>=0,'invalid route policy'); eligible=[]
    for c in candidates:
        require(isinstance(c,dict) and string(c.get('model'),100) and type(c.get('n')) is int and c['n']>=0 and finite(c.get('brier')) and 0<=c['brier']<=1 and finite(c.get('cost')) and c['cost']>=0,'invalid model metrics')
        if c['model'] in allow and c['n']>=min_n and c['cost']<=max_cost: eligible.append(c)
    return {'recommendation':min(eligible,key=lambda c:(c['brier'],c['cost'],c['model']))['model'] if eligible else None,'notice':'Advisory routing; compare same held-out dataset and obtain cost authorization before calls.'}
def pool_sites(rows,floor=20,authorized=False,independent=False):
    require(authorized is True and independent is True,'explicit sharing and independent common-estimand confirmation required');require(type(floor) is int and floor>=10 and isinstance(rows,list) and 2<=len(rows)<=1000,'invalid site count or floor')
    keys={'site','estimate','se','n','estimand','scale'}
    require(all(isinstance(x,dict) and set(x)==keys and string(x['site'],100) and string(x['estimand'],200) and string(x['scale'],100) and finite(x['estimate']) and abs(x['estimate'])<=1e12 and finite(x['se']) and 1e-12<=x['se']<=1e12 and type(x['n']) is int and x['n']>=floor for x in rows),'invalid aggregate or small cell');require(len({x['site'] for x in rows})==len(rows) and len({(x['estimand'],x['scale']) for x in rows})==1,'duplicate sites or incompatible estimands/scales');w=[1/x['se']**2 for x in rows];mean=sum(a*x['estimate'] for a,x in zip(w,rows))/sum(w);se=math.sqrt(1/sum(w));q=sum(a*(x['estimate']-mean)**2 for a,x in zip(w,rows));return {'sites':len(rows),'estimate':mean,'se':se,'ci95':[mean-1.96*se,mean+1.96*se],'Q':q,'df':len(rows)-1,'I2_percent':max(0,(q-len(rows)+1)/q*100) if q else 0,'notice':'Fixed-effect synthesis; not secure federation or privacy guarantee.'}
def bootstrap(values,seed=42,reps=1000):
    require(isinstance(values,list) and 2<=len(values)<=2000 and all(finite(x) and abs(x)<=1e12 for x in values) and type(seed) is int and type(reps) is int and 100<=reps<=5000,'invalid bootstrap inputs');rng=random.Random(seed);n=len(values);means=sorted(sum(rng.choices(values,k=n))/n for _ in range(reps));return {'mean':sum(values)/n,'percentile_ci95':[means[int(.025*(reps-1))],means[int(.975*(reps-1))]],'seed':seed,'reps':reps,'n':n,'notice':'Assumes independent observations; use synthetic or authorized non-sensitive inputs.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--db',required=True);parser.add_argument('action',choices=['project','search','evidence','edge','sources','hypothesis','match','evaluate','error','route','pool','bootstrap','gate','status']);parser.add_argument('--input',type=Path,required=True,help='JSON arguments file');parser.add_argument('--confirm-biomedical',action='store_true');parser.add_argument('--public-data-only',action='store_true');parser.add_argument('--authorize-network',action='store_true');a=parser.parse_args(); ledger=None
    try:
        require(a.confirm_biomedical and a.public_data_only,'confirm biomedical scope and public/authorized nonsensitive data');require(a.input.stat().st_size<=128000,'input exceeds limit');args=json.loads(a.input.read_text());require(isinstance(args,dict),'JSON object required');ledger=Ledger(a.db)
        if a.action=='search':require(a.authorize_network,'explicit public search authorization required')
        actions={'project':ledger.project,'search':ledger.retrieve,'evidence':ledger.evidence,'edge':ledger.edge,'sources':ledger.export_sources,'hypothesis':ledger.hypothesis,'match':ledger.match,'evaluate':ledger.evaluate,'error':ledger.error,'route':route,'pool':pool_sites,'bootstrap':bootstrap,'gate':ledger.gate,'status':ledger.status};require('fetch' not in args,'injected transport not allowed from CLI'); print(json.dumps(actions[a.action](**args),indent=2,ensure_ascii=False,allow_nan=False))
    except (ResearchError,TypeError,KeyError,ValueError,sqlite3.Error,OSError) as e:parser.exit(1,'Error: '+str(e)+'\n')
    finally:
        if ledger:ledger.close()
if __name__=='__main__':main()
