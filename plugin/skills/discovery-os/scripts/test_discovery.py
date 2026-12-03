import tempfile, unittest, sqlite3, math
from pathlib import Path
from discovery import *

class TestOS(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'research.sqlite';self.ledger=Ledger(self.path);self.p=self.ledger.project('AKI recovery','Nephrology')
    def tearDown(self):self.ledger.close();self.temp.cleanup()
    def fixture(self,url,params):
        if 'esearch' in url:return {'esearchresult':{'idlist':['123']}}
        if 'esummary' in url:return {'result':{'123':{'title':'AKI recovery','articleids':[{'idtype':'doi','value':'10.1234/example'}],'pubtype':['Journal Article']}}}
        if 'europepmc' in url:return {'resultList':{'result':[{'source':'MED','id':'123','pmid':'123','title':'AKI recovery','abstractText':'Synthetic evidence fixture','doi':'10.1234/example'}]}}
        if 'crossref' in url:return {'message':{'items':[{'DOI':'10.1234/example','title':['AKI recovery'],'update-to':[{'type':'retraction'}]}]}}
        if 'clinicaltrials' in url:return {'studies':[{'protocolSection':{'identificationModule':{'nctId':'NCT00000001','briefTitle':'AKI trial'},'statusModule':{'overallStatus':'RECRUITING'},'descriptionModule':{'briefSummary':'Synthetic registry fixture'}}}]}
        raise RuntimeError()
    def retrieve(self,provider='europe-pmc'):return self.ledger.retrieve(self.p,provider,'AKI',fetch=self.fixture)
    def h(self,ident,parent=None):self.ledger.hypothesis(self.p,ident,{'mechanism':'M','prediction':'P','falsifier':'F'},parent)
    def gate(self,stage,decision='ready',reviewer='researcher'):
        self.ledger.gate(self.p,stage,decision,reviewer,'a'*64,'Synthetic review record')
    def sites(self):return [{'site':s,'estimate':e,'se':se,'n':40,'estimand':'mean difference','scale':'mg/dL'} for s,e,se in [('a',1,1),('b',3,1)]]
    def test_four_providers(self):
        for p in PROVIDERS:self.assertEqual(self.retrieve(p)['count'],1)
        ev=self.ledger.evidence(self.p);self.assertEqual(len(ev),4);self.assertTrue(any('retraction' in x['record']['flags'] for x in ev));self.assertTrue(any(x['record']['access']=='registry' for x in ev))
    def test_search_failure_log(self):
        with self.assertRaises(ResearchError):self.ledger.retrieve(self.p,'crossref','AKI',fetch=lambda *_:None)
        self.assertEqual(self.ledger.status(self.p)['searches'][0]['status'],'failed');self.assertEqual(self.ledger.evidence(self.p),[])
    def test_immutable_revision_dedup(self):
        self.retrieve();self.retrieve();self.assertEqual(len(self.ledger.evidence(self.p)),1)
        self.ledger.retrieve(self.p,'europe-pmc','AKI',fetch=lambda *_:{'resultList':{'result':[{'source':'MED','id':'123','title':'AKI corrected title'}]}});self.assertEqual(len(self.ledger.evidence(self.p)),2)
    def test_graph_and_scope(self):
        self.retrieve();h=self.ledger.evidence(self.p)[0]['hash'];self.ledger.edge(self.p,h,'AKI recovery','uncertain','Abstract only');q=self.ledger.project('CKD','Nephrology')
        with self.assertRaises(sqlite3.IntegrityError):self.ledger.edge(q,h,'other','supports','not authorized')
        self.assertEqual(self.ledger.evidence(q),[])
    def test_export_v4_schema(self):
        self.retrieve();r=self.ledger.export_sources(self.p,'recovery');self.assertEqual(set(r[0]),{'id','citation','excerpt'});self.assertEqual(self.ledger.export_sources(self.p,'zzzz'),[])
    def test_persistence_and_portfolio(self):
        q=self.ledger.project('Revision','Nephrology',self.p);self.ledger.close();self.ledger=Ledger(self.path);self.assertEqual(self.ledger.status(q)['project']['parent'],self.p)
    def test_elo_lineage(self):
        self.h('a');self.h('b');r=self.ledger.match(self.p,'a','b',1,1,'Fixture verdict',[]);self.assertEqual(r['a'],1516);self.assertEqual(r['b'],1484);self.h('a2','a');self.assertEqual(next(x for x in self.ledger.status(self.p)['hypotheses'] if x['id']=='a2')['elo'],1500)
    def test_match_rejects_duplicate(self):
        self.h('a');self.h('b');self.ledger.match(self.p,'a','b',.5,1,'tie',[])
        with self.assertRaises(ResearchError):self.ledger.match(self.p,'b','a',1,1,'dup',[])
    def test_match_rejects_unknown_evidence(self):
        self.h('a');self.h('b')
        with self.assertRaises(ResearchError):self.ledger.match(self.p,'a','b',1,1,'test',['absent'])
    def test_forecast_calibration(self):
        r=self.ledger.evaluate(self.p,'e1',{'model':'fixture','dataset':'heldout01','split':'held-out','forecasts':[{'p':.8,'y':1},{'p':.2,'y':0}]});self.assertAlmostEqual(r['brier'],.04);self.assertEqual(r['accuracy'],1)
    def test_bad_forecast(self):
        with self.assertRaises(ResearchError):calibrate([{'p':float('nan'),'y':1}])
    def test_advisory_routing(self):
        c=[{'model':'A','n':20,'brier':.1,'cost':.1},{'model':'B','n':3,'brier':.01,'cost':.05}];self.assertEqual(route(c,['A','B'],10,.2)['recommendation'],'A');self.assertIsNone(route(c,['B'],10,.2)['recommendation'])
    def test_error_log(self):
        self.ledger.error(self.p,'e',{'cause':'fixture','severity':'major','fix':'review','regression_case':'test'});self.assertEqual(len(self.ledger.status(self.p)['errors']),1)
    def test_pool_calculation(self):
        r=pool_sites(self.sites(),authorized=True,independent=True);self.assertAlmostEqual(r['estimate'],2);self.assertAlmostEqual(r['se'],math.sqrt(.5));self.assertAlmostEqual(r['Q'],2)
    def test_pool_requires_authorization(self):
        with self.assertRaises(ResearchError):pool_sites(self.sites())
    def test_pool_rejects_small_cell_and_mixed_scale(self):
        r=self.sites();r[1]['n']=5
        with self.assertRaises(ResearchError):pool_sites(r,authorized=True,independent=True)
        r=self.sites();r[1]['scale']='mmol/L'
        with self.assertRaises(ResearchError):pool_sites(r,authorized=True,independent=True)
    def test_seeded_bootstrap(self):self.assertEqual(bootstrap([1,2,3],seed=4,reps=100),bootstrap([1,2,3],seed=4,reps=100))
    def test_gates_order(self):
        with self.assertRaises(ResearchError):self.gate('manuscript')
        for x in STAGES:self.gate(x,reviewer=x)
        self.assertTrue(self.ledger.status(self.p)['manuscript_ready'])
    def test_ethics_gate_blocks(self):
        for x in STAGES[:4]:self.gate(x,reviewer=x)
        self.gate('ethics-review','revisions_required','ethics')
        with self.assertRaises(ResearchError):self.gate('pi-review',reviewer='PI')
        self.assertFalse(self.ledger.status(self.p)['manuscript_ready'])
    def test_separate_reviews(self):
        for x in STAGES[:4]:self.gate(x)
        with self.assertRaises(ResearchError):self.gate('ethics-review')
    def test_gate_immutable(self):
        self.gate('knowledge')
        with self.assertRaises(ResearchError):self.gate('knowledge')
if __name__=='__main__':unittest.main()
