import sys,os,time,zipfile,io
sys.path.insert(0,os.path.dirname(__file__))
from cdp import Chrome
import fitz
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'));FX=R+'/tests/fixtures'
c=Chrome(port=9545)
try:
    c.goto('http://127.0.0.1:8765/index.html',1.5)
    c.js("document.querySelectorAll('#tabs .card')[6].click()");c.set_files('#fi',[FX+'/big-300pages.pdf']);c.pump(1)
    c.wait_for("!document.querySelector('#go').disabled",10);c.clear_downloads();c.js("document.querySelector('#go').click()")
    print('done',c.wait_for("!!document.querySelector('#zipb')",90),c.js("document.querySelector('#st').textContent"))
    c.js("document.querySelector('#zipb').click()");time.sleep(2);c.pump(1)
    f=c.downloads();print(f)
    z=zipfile.ZipFile(os.path.join(c.dl,f[0]));print('testzip',z.testzip(),len(z.namelist()))
    d=z.namelist()[149];print(z.namelist()[149],z.read(z.namelist()[149])[:4])
finally:c.close()
