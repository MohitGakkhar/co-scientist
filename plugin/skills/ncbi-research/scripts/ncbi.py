"""Read-only official NCBI E-utilities client. Requires internet and NCBI_EMAIL."""
import argparse, datetime, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error
import xml.etree.ElementTree as ET
BASE='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
DBS=('pubmed','pmc','gene','protein','nuccore','gds','sra','mesh','clinvar')
OPS=('esearch','esummary','efetch','elink')
class Client:
    def __init__(self, email=None, key=None, opener=urllib.request.urlopen):
        self.email=email or os.environ.get('NCBI_EMAIL'); self.key=key or os.environ.get('NCBI_API_KEY'); self.opener=opener; self.last=0
        if not self.email or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',self.email): raise ValueError('Configure NCBI_EMAIL in the runtime environment.')
    def request(self, op, params):
        if op not in OPS or params.get('db') not in DBS: raise ValueError('Unsupported operation or database')
        p=dict(params,tool='co_scientist',email=self.email)
        if self.key: p['api_key']=self.key
        data=urllib.parse.urlencode(p).encode()
        req=urllib.request.Request(BASE+op+'.fcgi',data=data,headers={'User-Agent':'CoScientist/3.0','Content-Type':'application/x-www-form-urlencoded'})
        for attempt in range(3):
            time.sleep(max(0,0.5-(time.monotonic()-self.last))); self.last=time.monotonic()
            try:
                with self.opener(req,timeout=25) as r: raw=r.read(25_000_001)
                if len(raw)>25_000_000: raise ValueError('Response exceeds safety limit; reduce batch size')
                if params.get('retmode')=='json':
                    out=json.loads(raw)
                    if 'error' in out or 'ERROR' in out: raise ValueError('NCBI returned an API error; inspect query or rate limits')
                    return out
                root=ET.fromstring(raw)
                if root.find('.//ERROR') is not None: raise ValueError('NCBI returned an XML error')
                return raw.decode('utf-8')
            except urllib.error.HTTPError as e:
                if e.code not in (429,500,502,503,504) or attempt==2: raise RuntimeError(f'NCBI HTTP {e.code}') from None
                retry=e.headers.get('Retry-After',''); time.sleep(min(60,int(retry)) if retry.isdigit() else 2**attempt)
            except (urllib.error.URLError,TimeoutError):
                if attempt==2: raise RuntimeError('NCBI network request failed') from None
                time.sleep(2**attempt)
    def search(self, db, term, limit):
        if not 1<=limit<=200 or not term.strip(): raise ValueError('Provide a query and limit 1–200')
        result=self.request('esearch',{'db':db,'term':term,'retmax':limit,'retmode':'json'})['esearchresult']
        return {'query':term,'query_translation':result.get('querytranslation'),'total_count':int(result['count']),'retrieved_count':len(result['idlist']),'truncated':int(result['count'])>len(result['idlist']),'ids':result['idlist'],'warnings':result.get('warninglist'),'errors':result.get('errorlist')}
    @staticmethod
    def ids(value):
        ids=value.split(',');
        if not 1<=len(ids)<=100 or any(not re.fullmatch(r'[1-9][0-9]{0,14}',i) for i in ids): raise ValueError('Supply 1–100 comma-separated numeric IDs')
        return ','.join(dict.fromkeys(ids))
    def summary(self, db, ids): return self.request('esummary',{'db':db,'id':self.ids(ids),'retmode':'json'})
    def link(self, db, target, ids):
        if target not in DBS: raise ValueError('Unsupported target database')
        return self.request('elink',{'dbfrom':db,'db':target,'id':self.ids(ids),'retmode':'json'})
    def fetch(self, ids): return self.request('efetch',{'db':'pubmed','id':self.ids(ids),'retmode':'xml'})
def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    for cmd in ('search','summary','fetch','link'):
        s=sub.add_parser(cmd);s.add_argument('--out');
        if cmd!='fetch': s.add_argument('--db',choices=DBS,default='pubmed')
        if cmd=='search': s.add_argument('--term',required=True);s.add_argument('--limit',type=int,default=25)
        else: s.add_argument('--ids',required=True)
        if cmd=='link':s.add_argument('--target',choices=DBS,default='pmc')
    a=p.parse_args()
    try:
        c=Client(); stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
        if a.command=='search': data=c.search(a.db,a.term,a.limit)
        elif a.command=='summary': data=c.summary(a.db,a.ids)
        elif a.command=='link': data=c.link(a.db,a.target,a.ids)
        else: data=c.fetch(a.ids)
        result=json.dumps({'source':'NCBI E-utilities','retrieved_at_utc':stamp,'operation':a.command,'database':getattr(a,'db','pubmed'),'data':data},ensure_ascii=False,indent=2)
        if a.out:
            with open(a.out,'x',encoding='utf-8') as f:f.write(result+'\n')
        else: print(result)
    except (ValueError,RuntimeError,KeyError,ET.ParseError,OSError) as e: print('NCBI request not completed: '+str(e),file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
