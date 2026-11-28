import sys,os,time
sys.path.insert(0,os.path.dirname(__file__))
from cdp import Chrome
import fitz
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'));FX=R+'/tests/fixtures'
c=Chrome(port=9522)
try:
    c.goto('file://'+R+'/dist/Atlas-PDF-Tools-offline.html',2)
    c.offline(True)
    for k,idx,files in [('pdf.js topng',6,['en-5pages.pdf']),('merge',1,['en-5pages.pdf','ar-3pages.pdf']),('sheet',8,['multi.xlsx'])]:
        c.goto('file://'+R+'/dist/Atlas-PDF-Tools-offline.html',1)
        c.js(f"document.querySelectorAll('#tabs .card')[{idx}].click()");c.clear_downloads();c.set_files('#fi',[FX+'/'+f for f in files]);c.pump(1)
        c.wait_for("!document.querySelector('#go').disabled",10);c.js("document.querySelector('#go').click()")
        c.wait_for("document.querySelectorAll('#res li').length>0 || !!document.querySelector('#st.e')",60)
        c.js("[...document.querySelectorAll('#res li button')].forEach(b=>b.click())");time.sleep(1.2);c.pump(.5)
        print(k,c.downloads()[:3],c.js("document.querySelector('#st').textContent"))
    print('console',c.console[:3])
finally: c.close()
