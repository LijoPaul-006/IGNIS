"""Open this build once its local HTTP listener is ready."""
from pathlib import Path
from urllib.request import urlopen
from webbrowser import open as browse
from app import Handler, ThreadingHTTPServer, ROOT

def launch():
    for port in range(8769,8780):
        url=f'http://127.0.0.1:{port}/'
        try:
            server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
        except OSError:
            try:
                for route,file in [('', 'index.html'),('core.json','core.json'),('forecast','forecast.html'),('app.js','app.js'),('style.css','style.css')]:
                    with urlopen(url+route,timeout=1) as response:
                        expected=(ROOT/file).read_bytes()
                        if response.read(len(expected)+1)!=expected:break
                else:
                    print('IGNIS is already running at',url)
                    browse(url)
                    return
            except OSError:pass
            continue
        with server:
            print('Keep this window open during the demo.',url,flush=True)
            browse(url)
            try:server.serve_forever()
            except KeyboardInterrupt:pass
            return
    raise SystemExit('No available local port in 8769–8779.')
if __name__=='__main__':launch()
