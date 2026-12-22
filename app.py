from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from backend.engine import simulate
import json
import os
LIVE=os.environ.get("IGNIS_CORE")=="1"
if LIVE:
    from core_trials import fit, environment, simulate as core_run
    ENV=environment(fit()[0])
ROOT=Path(__file__).parent/'frontend'
class Handler(BaseHTTPRequestHandler):
    def reply(self,data,kind):
        self.send_response(200)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        files={'/adaption.html':('../adaption/IGNIS-Adaption.html','text/html'),'/core.html':('core.html','text/html'),'/core.json':('core.json','application/json'),'/core.csv':('../reports/core.csv','text/csv'),'/forecast':('forecast.html','text/html'),'/results.json':('results.json','application/json'),'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
        route=self.path.split("?",1)[0]
        if route not in files: return self.send_error(404)
        name,kind=files[route]
        body=(ROOT/name).read_bytes()
        if LIVE and name=='core.html':body=body.replace(b'<body>',b'<body data-live="yes">')
        self.reply(body,kind)
    def do_POST(self):
        if LIVE and self.path=='/core-run':
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=256:raise ValueError
                body=json.loads(self.rfile.read(n))
                seed,hour,count=(body[k] for k in ('seed','hour','count'))
                if not all(type(v)==int for v in (seed,hour,count)) or not (1<=seed<=99999 and hour in (0,8,16) and count in (4,5,6)):raise ValueError
            except (ValueError,TypeError,KeyError):return self.send_error(400)
            result={p+str(count):core_run(ENV,seed,hour,p,count,True)[1] for p in ('nearest','guided')}
            return self.reply(json.dumps(result).encode(),'application/json')
        if self.path!='/simulate': return self.send_error(404)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=4096: raise ValueError
            result=simulate(json.loads(self.rfile.read(n)))
        except (ValueError,RecursionError): return self.send_error(400)
        self.reply(json.dumps(result).encode(),'application/json')
if __name__=='__main__':
    print('IGNIS  http://127.0.0.1:8769',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8769),Handler).serve_forever()
