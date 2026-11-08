import subprocess, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
TOKEN = sys.argv[1]
PAGE = """<!doctype html><meta name=viewport content="width=device-width,initial-scale=1">
<body style="margin:0;background:#111;color:#ccc;font-family:sans-serif;text-align:center">
<div style="padding:6px">
<button onclick="k(4)">Geri</button> <button onclick="k(3)">Ana ekran</button> <button onclick="k(187)">Son uygulamalar</button>
</div>
<img id=s style="max-width:100%;max-height:88vh;cursor:pointer">
<script>
const T="__T__";let busy=false;
const im=document.getElementById('s');
function load(){const n=new Image();n.onload=()=>{im.src=n.src;setTimeout(load,300)};n.onerror=()=>setTimeout(load,1500);n.src='/shot?k='+T+'&t='+Date.now();}
load();
im.onclick=e=>{const r=im.getBoundingClientRect();
 const x=Math.round((e.clientX-r.left)*im.naturalWidth/r.width);
 const y=Math.round((e.clientY-r.top)*im.naturalHeight/r.height);
 fetch('/tap?k='+T+'&x='+x+'&y='+y)};
function k(c){fetch('/key?k='+T+'&c='+c)}
</script>"""
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        u=urlparse(self.path); q=parse_qs(u.query)
        if q.get('k',[''])[0]!=TOKEN:
            self.send_response(403); self.end_headers(); return
        if u.path=='/shot':
            d=subprocess.run(['adb','exec-out','screencap','-p'],capture_output=True,timeout=20).stdout
            self.send_response(200); self.send_header('Content-Type','image/png'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(d)
        elif u.path=='/tap':
            subprocess.run(['adb','shell','input','tap',str(int(q['x'][0])),str(int(q['y'][0]))],timeout=10)
            self.send_response(200); self.end_headers(); self.wfile.write(b'ok')
        elif u.path=='/key':
            subprocess.run(['adb','shell','input','keyevent',str(int(q['c'][0]))],timeout=10)
            self.send_response(200); self.end_headers(); self.wfile.write(b'ok')
        else:
            self.send_response(200); self.send_header('Content-Type','text/html'); self.end_headers(); self.wfile.write(PAGE.replace('__T__',TOKEN).encode())
ThreadingHTTPServer(('127.0.0.1',6080),H).serve_forever()
