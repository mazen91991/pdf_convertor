import sys, os, time, subprocess, signal
sys.path.insert(0, os.path.dirname(__file__))
from cdp import Chrome
import fitz
FX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fixtures')
srv = subprocess.Popen(['python3','-m','http.server','8777','-d',os.path.join(FX,'..','..')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1)
c = Chrome(port=9511)
res=[]
def chk(n,ok,d=''): print(('PASS ' if ok else 'FAIL ')+n+' :: '+str(d),flush=True); res.append(ok)
try:
    c.goto('http://127.0.0.1:8777/index.html', 2)
    ok = c.wait_for("navigator.serviceWorker.getRegistration().then(r=>!!(r&&r.active))", 20)
    chk('service worker active', ok)
    n = c.js("caches.keys().then(async k=>k.length? (await (await caches.open(k[0])).keys()).length:0)")
    chk('assets precached', n==11, n)
    srv.kill(); srv.wait(); time.sleep(.5)   # real offline: server is gone
    c.goto('http://127.0.0.1:8777/index.html', 2)
    chk('reload works with server dead', c.js("document.querySelectorAll('#tabs .card').length")==12)
    order=['imgs','merge','extract','remove','split','rotate','topng','compress','sheet','text','wm','pages']
    def t(key, files, setup=None):
        c.goto('http://127.0.0.1:8777/index.html', 1.2)
        c.js(f"document.querySelectorAll('#tabs .card')[{order.index(key)}].click()"); c.pump(.3)
        c.clear_downloads(); c.set_files('#fi',[os.path.join(FX,f) for f in files]); c.pump(1)
        if setup: c.js(setup)
        c.wait_for("!document.querySelector('#go').disabled",10)
        c.js("document.querySelector('#go').click()")
        c.wait_for("document.querySelectorAll('#res li').length>0 || !!document.querySelector('#st.e')",60)
        st=c.js("document.querySelector('#st').textContent")
        c.js("[...document.querySelectorAll('#res li button')].forEach(b=>b.click())"); time.sleep(1.2); c.pump(.5)
        return st,[os.path.join(c.dl,f) for f in c.downloads()]
    st,dl=t('merge',['en-5pages.pdf','ar-3pages.pdf']); chk('offline merge', dl and fitz.open(dl[0]).page_count==8, st)
    st,dl=t('topng',['en-5pages.pdf']); chk('offline pdf->png (pdf.js worker)', len(dl)==5, st)
    st,dl=t('sheet',['multi.xlsx']); chk('offline xlsx->pdf (SheetJS)', dl and fitz.open(dl[0]).page_count>=3, st)
    st,dl=t('imgs',['wide.jpg','tall.png']); chk('offline images->pdf', dl and fitz.open(dl[0]).page_count==2, st)
    st,dl=t('compress',['images-4pages.pdf']); chk('offline compress', len(dl)==1, st)
    c.shot('/tmp/offline.png')
    ext=[e['params']['request']['url'] for e in c.events if e.get('method')=='Network.requestWillBeSent' and not e['params']['request']['url'].startswith(('http://127.0.0.1','blob:','data:'))]
    chk('no external requests', not ext, ext[:3])
finally:
    c.close(); srv.kill()
print(sum(res),'/',len(res))
