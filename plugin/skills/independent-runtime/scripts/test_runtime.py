import unittest,tempfile,threading,time,sqlite3
from pathlib import Path
import runtime as r

class TestRuntime(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/'run.db'
    def tearDown(self): self.tmp.cleanup()
    def setup_run(self,budget=16): r.init(self.db,'AKI recovery research',[], 'fixture-model',budget,1024)
    def worker(self,role,ctx,gate='ready'):
        return {'summary':role,'evidence_ids':[],'limitations':['synthetic fixture'],'disposition':gate if role in r.GATES else 'not_applicable'}, {'fixture':True}
    def test_parallel_resume(self):
        self.setup_run();lock=threading.Lock(); count=0;peak=0; calls=[]
        def worker(role,ctx):
            nonlocal count,peak
            with lock: count+=1;peak=max(peak,count);calls.append(role)
            time.sleep(.015)
            with lock: count-=1
            return self.worker(role,ctx)
        out=r.run(self.db,worker,4);self.assertGreater(peak,1);self.assertEqual(len(calls),16);self.assertTrue(all(t['status']=='done' for t in out['tasks'].values()));r.run(self.db,worker,4);self.assertEqual(len(calls),16)
    def test_ethics_blocks_publication(self):
        self.setup_run();out=r.run(self.db,lambda role,ctx:self.worker(role,ctx,'not_suitable' if role=='ethics-committee' else 'ready'));self.assertEqual(out['tasks']['publication']['status'],'blocked');self.assertEqual(out['tasks']['meta-review']['status'],'done')
    def test_scope_blocks(self):
        self.setup_run();out=r.run(self.db,lambda role,ctx:self.worker(role,ctx,'not_suitable'));self.assertEqual(out['attempted_calls'],1);self.assertEqual(out['tasks']['literature']['status'],'blocked')
    def test_budget(self):
        self.setup_run(2);out=r.run(self.db,self.worker);self.assertEqual(out['attempted_calls'],2);self.assertEqual(out['tasks']['hypothesis']['status'],'blocked')
    def test_bad_source(self):
        self.setup_run();defective=lambda role,ctx:({'summary':'x','evidence_ids':['invented'],'limitations':[],'disposition':'ready'},{});out=r.run(self.db,defective);self.assertEqual(out['tasks']['chief-scientist']['status'],'failed');self.assertEqual(out['attempted_calls'],1)
    def test_interrupted_no_retry(self):
        self.setup_run();with_db=sqlite3.connect(self.db);with_db.execute("UPDATE tasks SET status='running' WHERE role='chief-scientist'");with_db.execute("INSERT INTO attempts(role,started) VALUES ('chief-scientist',0)");with_db.commit();with_db.close();out=r.run(self.db,self.worker);self.assertEqual(out['attempted_calls'],1);self.assertEqual(out['tasks']['chief-scientist']['status'],'failed')
    def test_exclusive_lock(self):
        self.setup_run();
        with r.lock(self.db):
            with self.assertRaises(r.WorkerError): r.run(self.db,self.worker)
    def test_failed_worker(self):
        self.setup_run()
        def worker(role,ctx):
            if role=='literature': raise r.WorkerError('fixture failure')
            return self.worker(role,ctx)
        out=r.run(self.db,worker);self.assertEqual(out['tasks']['literature']['status'],'failed');self.assertEqual(out['tasks']['hypothesis']['status'],'blocked');self.assertEqual(out['tasks']['meta-review']['status'],'done')

if __name__=='__main__': unittest.main()
