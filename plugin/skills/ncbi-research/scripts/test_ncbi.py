import io,json,unittest
from urllib.parse import parse_qs
from ncbi import Client
class Tests(unittest.TestCase):
    def test_search(self):
        def fixture(req,timeout):
            self.assertTrue(req.full_url.endswith('esearch.fcgi'))
            p=parse_qs(req.data.decode()); self.assertEqual(p['term'],['AKI AND CKD']);self.assertEqual(p['db'],['pubmed'])
            return io.BytesIO(json.dumps({'esearchresult':{'count':'12','idlist':['1','2'],'querytranslation':'AKI AND CKD'}}).encode())
        c=Client(email='fixture@example.org',opener=fixture);r=c.search('pubmed','AKI AND CKD',2); self.assertEqual(r['total_count'],12);self.assertTrue(r['truncated'])
    def test_fetch(self):
        c=Client(email='fixture@example.org',opener=lambda *a,**kw:io.BytesIO(b'<PubmedArticleSet/>'));self.assertIn('PubmedArticleSet',c.fetch('1,2'))
    def test_validation(self):
        self.assertEqual(Client.ids('1,1,2'),'1,2')
        with self.assertRaises(ValueError):Client.ids('1,abc')
        c=Client(email='fixture@example.org');
        with self.assertRaises(ValueError):c.search('pubmed','AKI',201)
if __name__=='__main__':unittest.main()
