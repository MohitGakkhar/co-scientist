import hashlib,tempfile,time,threading,unittest,os
from pathlib import Path
from fastapi.testclient import TestClient
import server

class TestServer(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=self.tmp.name
        self.users={u:hashlib.sha256(('test-'+u).encode()).hexdigest() for u in ['alice','bob']};self.a={'Authorization':'Bearer test-alice'};self.b={'Authorization':'Bearer test-bob'};self.started=threading.Event();self.release=threading.Event();self.calls=[]
        def worker(role,ctx):
            self.calls.append(role);self.started.set();self.release.wait(2);return server.fixture(role,ctx)
        self.app=server.create_app(self.root,self.users,'fixture-model',lambda cfg:worker,'fixture');self.client=TestClient(self.app);self.client.__enter__()
    def tearDown(self):self.release.set();self.client.__exit__(None,None,None);self.tmp.cleanup()
    def project(self):return self.client.post('/api/projects',headers=self.a,json={'title':'AKI research'}).json()['id']
    def submit(self,pid,**extra):return self.client.post(f'/api/projects/{pid}/jobs',headers=self.a,json={'question':'AKI recovery','confirm_biomedical':True,'public_data_only':True,**extra})
    def detail(self,jid):return self.client.get('/api/jobs/'+jid,headers=self.a).json()
    def wait(self,jid,status):
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            r=self.detail(jid)
            if r['status']==status:return r
            time.sleep(.03)
        self.fail('expected '+status+' got '+str(r['status']))
    def test_auth_required(self):
        self.assertEqual(self.client.get('/api/projects').status_code,401);self.assertEqual(self.client.get('/api/projects',headers={'Authorization':'Bearer wrong'}).status_code,401)
    def test_project_isolation(self):
        p=self.project();self.assertEqual(self.client.get('/api/projects',headers=self.b).json(),[]);self.assertEqual(self.client.get(f'/api/projects/{p}/jobs',headers=self.b).status_code,404)
        self.assertEqual(self.client.post(f'/api/projects/{p}/jobs',headers=self.b,json={'question':'AKI','confirm_biomedical':True,'public_data_only':True}).status_code,404)
    def test_job_isolation(self):
        j=self.submit(self.project()).json()['id'];self.assertEqual(self.client.get('/api/jobs/'+j,headers=self.b).status_code,404);self.assertEqual(self.client.post('/api/jobs/'+j+'/cancel',headers=self.b).status_code,404)
    def test_pause_resume(self):
        j=self.submit(self.project()).json()['id'];self.assertTrue(self.started.wait(2));self.assertEqual(self.client.post('/api/jobs/'+j+'/pause',headers=self.a).json()['status'],'pausing');self.release.set();r=self.wait(j,'paused');self.assertEqual(r['report']['attempted_calls'],1);self.assertEqual(self.client.post('/api/jobs/'+j+'/resume',headers=self.a).status_code,200);r=self.wait(j,'completed');self.assertEqual(r['report']['attempted_calls'],16);self.assertEqual(len(self.calls),16)
    def test_cancel(self):
        j=self.submit(self.project()).json()['id'];self.assertTrue(self.started.wait(2));self.client.post('/api/jobs/'+j+'/cancel',headers=self.a);self.release.set();r=self.wait(j,'cancelled');self.assertEqual(r['report']['attempted_calls'],1);self.assertEqual(self.client.post('/api/jobs/'+j+'/resume',headers=self.a).status_code,409)
    def test_budget_usage(self):
        self.release.set();j=self.submit(self.project(),max_calls=2).json()['id'];r=self.wait(j,'partial');self.assertEqual(r['report']['attempted_calls'],2);self.assertEqual(r['usage']['input_tokens'],20);self.assertIsNone(r['usage']['estimated_usd'])
    def test_scope_validation(self):self.assertEqual(self.submit(self.project(),public_data_only=False).status_code,422)
    def test_payload_bound(self):self.assertEqual(self.client.post('/api/projects',headers=self.a,content=b'x'*65000).status_code,413)
    def test_path_validation(self):self.assertEqual(self.client.get('/api/jobs/not-a-uuid',headers=self.a).status_code,422)
    def test_headers(self):
        r=self.client.get('/');self.assertEqual(r.status_code,200);self.assertEqual(r.headers['cache-control'],'no-store');self.assertIn("script-src 'self'",r.headers['content-security-policy']);self.assertEqual(self.client.get('/docs').status_code,404)
    def test_persistence_restart(self):
        j=self.submit(self.project()).json()['id'];self.assertTrue(self.started.wait(2));self.client.post('/api/jobs/'+j+'/pause',headers=self.a);self.release.set();self.wait(j,'paused');self.client.__exit__(None,None,None);self.app=server.create_app(self.root,self.users,'fixture-model',lambda cfg:server.fixture,'fixture');self.client=TestClient(self.app);self.client.__enter__();self.assertEqual(self.detail(j)['status'],'paused');self.assertEqual(self.detail(j)['report']['attempted_calls'],1)
    def test_duplicate_process_lock(self):
        app=server.create_app(self.root,self.users,'fixture-model',lambda cfg:server.fixture,'fixture');
        with self.assertRaises(RuntimeError):
            with TestClient(app):pass
    def test_security_dashboard(self):
        js=self.client.get('/dashboard.js').text;self.assertNotIn('innerHTML',js);self.assertNotIn('localStorage',js);self.assertNotIn('sessionStorage',js)
    def test_live_requires_key(self):
        from unittest.mock import patch
        with patch.dict(os.environ,{'OPENAI_API_KEY':''}):
            with self.assertRaises(ValueError):server.create_app(Path(self.root)/'live',self.users,'model',lambda cfg:server.fixture,'live')
if __name__=='__main__':unittest.main()
