import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from .archive import DATA,RUNS,APP,read,require,BRANCH
from .decision import decide,extract
from .report import load


class Study:
    def __init__(self):
        self.x=read(DATA/'candidates.json') if (DATA/'candidates.json').exists() else []
        self.run=None
        if (RUNS/'latest.json').exists():
            self.run=RUNS/read(RUNS/'latest.json')
            self.models=read(self.run/'models.json')
            self.metrics=read(self.run/'metrics.json')
            self.folds=[s['outer'] for s in load(self.run/'splits.csv')]

    def pair(self,n,b):
        require(1<=n<=len(self.x),'题号超出范围')
        v=self.x[n-1]
        return dict(n=n,question=v['question'],options=v['options'],pair=v[b])

    def predict(self,body):
        require(isinstance(body,dict),'需要 JSON 对象')
        b=body.get('branch','assisted')
        require(b in BRANCH,'未知分支')
        if 'n' in body:
            require(type(body['n']) is int and self.run,'请先完成实验')
            pair=self.pair(body['n'],b)['pair']
            fold=self.folds[body['n']-1]
        else:
            pair=body.get('pair')
            fold='demo'
        model=self.models[b][fold]['M'] if self.run else None
        return dict(fold=fold,features=extract(pair),M=decide(pair,'M',model),B2=decide(pair,'B2'))

    def get(self,path,query):
        b=query.get('branch',['assisted'])[0]
        require(b in BRANCH,'未知分支')
        if path=='/api/health':
            return dict(ok=True,n=len(self.x),run=self.run.name if self.run else None)
        if path=='/api/cases':
            return self.metrics[b]['cases'] if self.run else {}
        if path.startswith('/api/cases/'):
            return self.pair(int(path.split('/')[-1]),b)
        if path.startswith('/api/key/'):
            n=int(path.split('/')[-1])
            self.pair(n,b)
            return {'gold':read(DATA/'labels.json')[n-1]['gold']}
        if path=='/api/results':
            require(self.run,'未运行实验')
            method=query.get('method',['M'])[0]
            require(method in self.metrics[b]['methods'],'未知方法')
            return dict(run=self.run.name,summary=self.metrics[b],
                        items=[dict(n=int(x['n']),kind=x['outcome'],wrong=x['choice']!=x['gold'])
                               for x in load(self.run/'predictions.csv') if x['branch']==b and x['method']==method])
        raise FileNotFoundError


def server(port):
    study=Study()
    class Handler(BaseHTTPRequestHandler):
        def reply(self,obj,status=200,mime='application/json'):
            data=obj if isinstance(obj,bytes) else json.dumps(obj,ensure_ascii=False,allow_nan=False).encode()
            self.send_response(status)
            self.send_header('Content-Type',mime+'; charset=utf-8')
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; object-src 'none'")
            self.end_headers()
            self.wfile.write(data)

        def route(self):
            try:
                u=urlsplit(self.path)
                if self.command=='POST':
                    if u.path!='/api/decide':
                        raise FileNotFoundError
                    require(self.headers.get_content_type()=='application/json','请使用 application/json')
                    n=int(self.headers.get('Content-Length','0'))
                    if n>131072:
                        # Avoid resetting a Windows TCP connection with unread upload bytes.
                        self.close_connection=True
                        self.connection.settimeout(1)
                        try:
                            self.rfile.read(min(n,262144))
                        except OSError:
                            pass
                        return self.reply({'error':'请求超过 128 KiB'},413)
                    require(n>0,'缺少请求内容')
                    return self.reply(study.predict(json.loads(self.rfile.read(n))))
                types={'/':'text/html','/app.js':'text/javascript','/style.css':'text/css','/sample.json':'application/json'}
                if u.path in types:
                    file=APP/'examples/sample.json' if u.path=='/sample.json' else APP/'web'/(u.path[1:] or 'index.html')
                    return self.reply(file.read_bytes(),mime=types[u.path])
                self.reply(study.get(u.path,parse_qs(u.query)))
            except FileNotFoundError:
                self.reply({'error':'资源不存在'},404)
            except (ValueError,KeyError,TypeError,OverflowError,RecursionError) as e:
                self.reply({'error':str(e)[:150]},400)
        do_GET=do_POST=route
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)


