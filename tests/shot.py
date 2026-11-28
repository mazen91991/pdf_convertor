import sys,os,time
sys.path.insert(0,os.path.dirname(__file__))
from cdp import Chrome
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'));FX=R+'/tests/fixtures'
c=Chrome(port=9533)
try:
    c.viewport(390,844,True)
    c.goto('file://'+R+'/index.html',1.5)
    c.js("document.querySelectorAll('#tabs .card')[7].click()");c.set_files('#fi',[FX+'/images-4pages.pdf']);c.pump(1)
    c.wait_for("!document.querySelector('#go').disabled",10);c.js("document.querySelector('#go').click()")
    c.wait_for("document.querySelectorAll('#res li').length>0",60);c.js("document.querySelector('#panel').scrollIntoView()");c.pump(.5)
    c.shot('/downloads/atlas-mobile-compress.png')
finally:c.close()
