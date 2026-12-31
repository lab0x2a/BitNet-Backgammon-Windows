import json
import os
import secrets
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from queue import Queue

import inference
from concurrent.futures import ThreadPoolExecutor
from game import Session

ROOT = Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
ASSETS = Path(__file__).parent


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send_data(self,data,mime='application/json'):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return self.headers.get('Host')==self.server.address and self.path==self.server.key

    def do_GET(self):
        if not self.allowed():
            return self.send_error(404)
        self.send_data((ASSETS/'board.html').read_bytes(),'text/html')

    def do_POST(self):
        if not self.allowed() or self.headers.get('Content-Type')!='application/json':
            return self.send_error(403)
        try:
            size = int(self.headers['Content-Length'])
            if not 0<size<=4096:
                raise ValueError('Invalid request')
            request = json.loads(self.rfile.read(size))
            result = self.server.worker.submit(self.server.session.request,request).result()
        except Exception as exc:
            result = dict(error=str(exc))
        self.send_data(json.dumps(result).encode())


def serve(folder, notify):
    try:
        path = inference.weights(folder, notify)
        notify('Loading BitNet on CPU')
        native = inference.Native(path)
        # Browser requests run on separate threads. Core and SQLite share one owner.
        with ThreadPoolExecutor(max_workers=1) as worker, ThreadingHTTPServer(
                ('127.0.0.1',0),Handler) as server:
            server.worker = worker
            server.address = '127.0.0.1:'+str(server.server_port)
            server.key = '/'+secrets.token_urlsafe(24)
            server.session = Session(folder,native)
            try:
                notify('http://'+server.address+server.key)
                server.serve_forever()
            finally:
                worker.submit(server.session.close).result()
    except Exception as exc:
        notify('Startup failed · '+str(exc))


def desktop():
    import tkinter as tk
    root = tk.Tk()
    root.title('BitNet Backgammon 1.1.2')
    root.configure(bg='#102b29',padx=28,pady=26)
    status = tk.StringVar(value='Starting…')
    tk.Label(root,text='BitNet  /  Backgammon',font=('Georgia',21),bg='#102b29',fg='#fff2d6').pack()
    tk.Label(root,textvariable=status,wraplength=390,bg='#102b29',fg='#c3d9cc',pady=16).pack()
    queue = Queue()
    def ready():
        while not queue.empty():
            value = queue.get()
            if value.startswith('http://'):
                url = value
                status.set('Local CPU ready  ·  Keep this window open to play')
                edge = Path(os.getenv('ProgramFiles(x86)',''))/'Microsoft/Edge/Application/msedge.exe'
                def launch():
                    if edge.is_file():
                        subprocess.Popen([str(edge),'--app='+url,'--no-first-run','--disable-background-networking'])
                    else:
                        webbrowser.open(url)
                for title,fn in [('Open table',launch),('Open in browser',lambda:webbrowser.open(url))]:
                    tk.Button(root,text=title,command=fn,padx=12,pady=5).pack(side='left',padx=5)
                launch()
                return
            status.set(value)
        root.after(250,ready)
    tk.Button(root,text='Quit',command=root.destroy,padx=12,pady=5).pack(side='right')
    tk.Button(root,text='Licenses',command=lambda:os.startfile(ASSETS/'THIRD_PARTY.txt'),padx=8,pady=5).pack(side='right',padx=4)
    threading.Thread(target=serve,args=(ROOT,queue.put),daemon=True).start()
    ready()
    root.mainloop()


if __name__=='__main__':
    if '--test-game' in sys.argv:
        import smoke
        with (ROOT/'test-game.log').open('w',encoding='utf8') as sys.stdout:
            smoke.run(ROOT)
    elif '--server' in sys.argv:
        serve(ROOT,lambda s:print(s,flush=True))
    else:
        desktop()
