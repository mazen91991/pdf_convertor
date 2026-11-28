import sys,os,time
sys.path.insert(0,os.path.dirname(__file__))
from cdp import Chrome
import fitz
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'));FX=R+'/tests/fixtures'
def run(port,tool,files,pre=''):
    c=Chrome(port=port)
    try:
        c.goto('http://127.0.0.1:8765/index.html',1.5);c.js(pre)
        c.js(f"document.querySelectorAll('#tabs .card')[{tool}].click()");c.clear_downloads();c.set_files('#fi',[FX+'/'+f for f in files]);c.pump(2)
        c.wait_for("!document.querySelector('#go').disabled",10);c.js("document.querySelector('#go').click()")
        c.wait_for("document.querySelectorAll('#res li').length>0 || !!document.querySelector('#st.e')",60)
        st=c.js("document.querySelector('#st').textContent");c.js("[...document.querySelectorAll('#res li button')].forEach(b=>b.click())");time.sleep(1.2);c.pump(.5)
        return st,[os.path.join(c.dl,f) for f in c.downloads()]
    finally:c.close()
st,dl=run(9601,1,['en-5pages.pdf','encrypted.pdf'],"window.prompt=()=>'user123'");print('merge+encrypted(correct pw):',st,[fitz.open(d).page_count for d in dl])
st,dl=run(9602,1,['en-5pages.pdf','encrypted.pdf'],"window.prompt=()=>'bad'");print('wrong pw:',st,dl)
st,dl=run(9603,1,['en-5pages.pdf','owner-restricted.pdf']);print('owner-restricted:',st,[fitz.open(d).page_count for d in dl])
st,dl=run(9604,8,['multi.xlsx']);d=fitz.open(dl[0]);print('xlsx pages',d.page_count,[('Item 5' in p.get_text(),'Col1' in p.get_text()) for p in d]);
for i in (0,2):d[i].get_pixmap(dpi=70).save(f'/tmp/xl{i}.png')
