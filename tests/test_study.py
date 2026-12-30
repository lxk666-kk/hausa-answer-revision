import unittest, threading, json, subprocess, sys, urllib.request as http
from urllib.error import HTTPError
from unittest.mock import patch
import numpy as np
from src.archive import APP,DATA,RUNS,BRANCH,read
from src.decision import decide,extract,letter,number
from src.learn import fit
from src.report import verify,ratio,load
from src.service import Study,server


class Checks(unittest.TestCase):
    def setUp(self):
        self.body=read(APP/'examples/sample.json')
        self.x=self.body['pair']

    def test_no_revision(self):
        self.x['new']=None
        self.assertEqual(decide(self.x)['choice'],'A')

    def test_same(self):
        self.x['new']['choice']='A'
        self.assertFalse(decide(self.x,'B2')['changed'])
        self.assertIn('不变',decide(self.x)['reason'])

    def test_boundary(self):
        for old,new,expected in [(.1,.5,True),(.1,.499,False),(.5,.5,False),(.6,.5,False)]:
            self.x['old']['support_score']=old
            self.x['new']['support_score']=new
            self.assertEqual(decide(self.x,'B2')['adopt'],expected)

    def test_invalid(self):
        for k,v in [('doc',1),('choice','AB'),('support_score',1.1),('contrastive',float('nan')),('claim','')]:
            with patch.dict(self.x['old'],{k:v}),self.assertRaises(ValueError):
                extract(self.x)
        del self.x['new']['contradiction']
        with self.assertRaisesRegex(ValueError,'contradiction'):
            extract(self.x)

    def test_clues(self):
        self.assertEqual(letter('Option A is correct.','A'),'match')
        self.assertEqual(letter('The correct answer is B.','A'),'conflict')
        for s in ('Option A is not right','Option B mentions an island','Option A is correct or B',
                  '"Option C is correct"','Option A is correct, unlike option B','Not option A','...'):
            self.assertEqual(letter(s,'A'),'unknown')
        self.assertEqual(number('7.5 cm','7.5'),'match')
        self.assertEqual(number('7 cm','17'),'conflict')
        self.assertEqual(number('none','1'),'unknown')

    def test_fallback(self):
        model=fit(np.ones((3,1)),np.ones(3),np.arange(3),['gap'],1)
        self.assertIn('fallback',model)
        self.assertIsNone(ratio(0,0))
        self.assertEqual(decide(self.x,'M',model)['choice'],'A')

    def test_http_and_cli(self):
        with server(0) as s:
            t=threading.Thread(target=s.serve_forever,daemon=True)
            t.start()
            try:
                url='http://127.0.0.1:'+str(s.server_port)
                def post(body):
                    req=http.Request(url+'/api/decide',json.dumps(body).encode(),{'Content-Type':'application/json'})
                    return json.load(http.urlopen(req,timeout=8))
                self.assertTrue(json.load(http.urlopen(url+'/api/health'))['ok'])
                self.assertEqual(post(self.body),Study().predict(self.body))
                self.assertEqual(post(self.body),json.loads(subprocess.check_output([sys.executable,'-m','src','decide'])))
                for value,code in [({},400),({'n':0},400),({'pair':'x'*140000},413)]:
                    with self.assertRaises(HTTPError) as caught:
                        post(value)
                    self.assertEqual(caught.exception.code,code)
                with self.assertRaises(HTTPError) as err:
                    http.urlopen(url+'/../src/archive.py')
                self.assertEqual(err.exception.code,404)
            finally:
                s.shutdown()
                t.join()

    @unittest.skipUnless((RUNS/'latest.json').exists(),'需要真实实验')
    def test_archive(self):
        run=RUNS/read(RUNS/'latest.json')
        verify(run)
        study=Study()
        labels=read(DATA/'labels.json')
        expected={(r['branch'],int(r['n'])):r['choice'] for r in load(run/'predictions.csv') if r['method']=='M'}
        for b in BRANCH:
            for i,x in enumerate(study.x):
                y=labels[i]
                self.assertEqual(decide(x[b],'B2')['adopt'],y[b]['adopted'])
                self.assertEqual(study.predict({'branch':b,'n':i+1})['M']['choice'],expected[b,i+1])
                self.assertTrue({'gold','judge','adopted','id','group'}.isdisjoint(x[b]))

    @unittest.skipUnless((RUNS/'latest.json').exists(),'需要真实实验')
    def test_blind(self):
        study=Study()
        origin=study.predict({'n':129})
        real=read
        def blind(path):
            if path.name=='labels.json':
                raise FileNotFoundError
            return real(path)
        with patch('src.service.read',blind):
            self.assertEqual(Study().predict({'n':129}),origin)
        for key in 'ABCD':
            self.assertEqual(study.predict({'n':129,'gold':key,'judge':[1,0,0]}),origin)

