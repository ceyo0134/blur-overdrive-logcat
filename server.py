import subprocess, sys, io
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from PIL import Image
TOKEN = sys.argv[1]
STATE = {"scale": 1.0, "dw": None, "dh": None}
PAGE = """<!doctype html><meta name=viewport content="width=device-width,initial-scale=1,user-scalable=no">
<style>
html,body{margin:0;background:#111;color:#ccc;font-family:sans-serif;text-align:center;overscroll-behavior:none}
*{-webkit-touch-callout:none;-webkit-user-select:none;user-select:none;-webkit-tap-highlight-color:transparent}
#w{position:relative;display:inline-block;line-height:0}
#s{max-width:100vw;max-height:86vh;pointer-events:none}
#o{position:absolute;left:0;top:0;right:0;bottom:0;touch-action:none}
button{padding:8px 12px;font-size:15px}
#fps{position:fixed;top:2px;right:4px;font-size:11px;color:#666}
</style>
<div style="padding:6px"><button onclick="k(4)">Geri</button> <button onclick="k(3)">Ana ekran</button> <button onclick="k(187)">Son</button></div>
<div id=w><img id=s draggable=false><div id=o></div></div>
<div id=fps></div>
<script>
const T="__T__";
const im=document.getElementById('s'),o=document.getElementById('o'),fps=document.getElementById('fps');
let last=performance.now();
function load(){const n=new Image();const t0=performance.now();n.onload=()=>{im.src=n.src;const dt=performance.now()-t0;fps.textContent=Math.round(dt)+'ms';setTimeout(load,60)};n.onerror=()=>setTimeout(load,1200);n.src='/shot?k='+T+'&t='+Date.now();}
load();
function pt(e){const r=im.getBoundingClientRect();
 return [Math.round((e.clientX-r.left)*im.naturalWidth/r.width),Math.round((e.clientY-r.top)*im.naturalHeight/r.height),e.clientX,e.clientY];}
let st=null;
o.addEventListener('pointerdown',e=>{e.preventDefault();st={p:pt(e),t:Date.now()};try{o.setPointerCapture(e.pointerId)}catch(_){}});
o.addEventListener('pointerup',e=>{e.preventDefault();if(!st)return;const p=pt(e),a=st.p,d=Date.now()-st.t;
 const dist=Math.hypot(p[2]-a[2],p[3]-a[3]);
 if(dist<15&&d<500) fetch('/tap?k='+T+'&x='+a[0]+'&y='+a[1]);
 else fetch('/swipe?k='+T+'&x1='+a[0]+'&y1='+a[1]+'&x2='+p[0]+'&y2='+p[1]+'&d='+Math.max(d,100));
 st=null;});
o.addEventListener('contextmenu',e=>e.preventDefault());
function k(c){fetch('/key?k='+T+'&c='+c)}
</script>"""
def device_size():
    if STATE["dw"]: return STATE["dw"], STATE["dh"]
    out = subprocess.run(['adb','shell','wm','size'],capture_output=True,timeout=10).stdout.decode(errors='ignore')
    w,h = 1080,1920
    for tok in out.split():
        if 'x' in tok and tok.replace('x','').isdigit():
            w,h = map(int, tok.split('x')); break
    STATE["dw"],STATE["dh"]=w,h
    return w,h
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        u=urlparse(self.path); q=parse_qs(u.query)
        if q.get('k',[''])[0]!=TOKEN:
            self.send_response(403); self.end_headers(); return
        if u.path=='/shot':
            raw = subprocess.run(['adb','exec-out','screencap','-p'],capture_output=True,timeout=20).stdout
            try:
                im = Image.open(io.BytesIO(raw)); im = im.convert('RGB')
                dw,dh = device_size()
                target_w = 480
                scale = target_w/im.width
                STATE["scale"]=scale
                im = im.resize((target_w, max(1,int(im.height*scale))), Image.BILINEAR)
                buf = io.BytesIO(); im.save(buf,'JPEG',quality=55)
                data = buf.getvalue()
                ctype='image/jpeg'
            except Exception:
                data = raw; ctype='image/png'
            self.send_response(200); self.send_header('Content-Type',ctype); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
        elif u.path=='/tap':
            sc = STATE["scale"] or 1.0
            x = int(int(q['x'][0])/sc); y = int(int(q['y'][0])/sc)
            subprocess.run(['adb','shell','input','tap',str(x),str(y)],timeout=10)
            self.send_response(200); self.end_headers(); self.wfile.write(b'ok')
        elif u.path=='/swipe':
            sc = STATE["scale"] or 1.0
            x1=int(int(q['x1'][0])/sc); y1=int(int(q['y1'][0])/sc)
            x2=int(int(q['x2'][0])/sc); y2=int(int(q['y2'][0])/sc)
            subprocess.run(['adb','shell','input','swipe',str(x1),str(y1),str(x2),str(y2),q['d'][0]],timeout=15)
            self.send_response(200); self.end_headers(); self.wfile.write(b'ok')
        elif u.path=='/key':
            subprocess.run(['adb','shell','input','keyevent',str(int(q['c'][0]))],timeout=10)
            self.send_response(200); self.end_headers(); self.wfile.write(b'ok')
        else:
            self.send_response(200); self.send_header('Content-Type','text/html'); self.end_headers(); self.wfile.write(PAGE.replace('__T__',TOKEN).encode())
ThreadingHTTPServer(('127.0.0.1',6080),H).serve_forever()
