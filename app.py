from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from backend.engine import simulate
import json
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
        files={'/forecast':('forecast.html','text/html'),'/results.json':('results.json','application/json'),'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
        route=self.path.split("?",1)[0]
        if route not in files: return self.send_error(404)
        name,kind=files[route]
        self.reply((ROOT/name).read_bytes(),kind)
    def do_POST(self):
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
