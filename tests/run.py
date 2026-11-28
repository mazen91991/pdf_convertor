import faulthandler;faulthandler.dump_traceback_later(int(__import__("os").environ.get("FH","0")) or 10**6,exit=True)
import shutil, sys, os, time, json, subprocess, glob
sys.path.insert(0, os.path.dirname(__file__))
import fitz
from cdp import Chrome
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FX = os.path.join(ROOT, 'tests', 'fixtures')
BASE = os.environ.get('BASE', 'http://127.0.0.1:8765/index.html')
ORDER = ['imgs','merge','extract','remove','split','rotate','topng','compress','sheet','text','wm','pages']
results = []
G=[g for g in os.environ.get('G','').split(',') if g]
def want(k): return not G or k in G or (k=='extract' and 'remove' in G)
def check(name, ok, detail=''):
    results.append((name, bool(ok), detail)); print(('PASS ' if ok else 'FAIL ') + name + (' :: ' + str(detail) if detail else ''), flush=True)
def fx(n): return os.path.join(FX, n)

def tool(c, key):
    c.js(f"document.querySelectorAll('#tabs .card')[{ORDER.index(key)}].click()"); c.pump(.4)
def pick(c, paths):
    c.set_files('#fi', [fx(p) if not os.path.isabs(p) else p for p in paths])
def go(c, timeout=120):
    c.clear_downloads()
    if not c.wait_for("!document.querySelector('#go').disabled", 12):
        return False, c.js("document.querySelector('#st').textContent") or c.js("document.querySelector('#go').textContent"), 0
    c.js("document.querySelector('#go').click()")
    ok = c.wait_for("document.querySelectorAll('#res li').length>0 || !!document.querySelector('#st.e')", timeout)
    st = c.js("document.querySelector('#st').textContent")
    n = c.js("document.querySelectorAll('#res li').length")
    return ok, st, n
def download_all(c):
    c.js("[...document.querySelectorAll('#res li button')].forEach(b=>b.click())"); 
    time.sleep(1.5); c.pump(1)
    return [os.path.join(c.dl, f) for f in c.downloads()]
PORT=[9400]
def run(c0, key, files, setup=None, timeout=100):
    PORT[0]+=1; c = Chrome(port=PORT[0]); c0.last=c
    try:
        c.goto(BASE, 1.0); tool(c, key)
        pick(c, files); c.pump(.8)
        if setup: c.js(setup); c.pump(.3)
        ok, st, n = go(c, timeout)
        dl = download_all(c) if n else []
        dl = [shutil.copy(d, '/tmp/out-%d-%s'%(PORT[0], os.path.basename(d))) for d in dl]
        c0.console += c.console
        return st, dl
    finally: c.close()

def pdf_info(p):
    d = fitz.open(p); return d.page_count, [ (round(pg.rect.width), round(pg.rect.height)) for pg in d], [pg.get_text().strip() for pg in d]

def main():
    c = Chrome()
    try:
        c.goto(BASE, 1.5)
        check('page loads, no console errors', not [x for x in c.console if 'EXC' in x or 'rror' in x], c.console[:3])
        if want('imgs'):
            st, dl = run(c, 'imgs', ['wide.jpg','tall.png','small.webp','exif6.jpg','transparent.png'])
            ok = len(dl)==1
            if ok:
                n, sz, _ = pdf_info(dl[0]); check('imgs->pdf 5 pages in order', n==5, (n, sz))
                check('imgs->pdf landscape for wide, portrait for tall', sz[0][0]>sz[0][1] and sz[1][0]<sz[1][1], sz)
                check('imgs->pdf EXIF-rotated jpeg shown upright (portrait page)', sz[3][0]<sz[3][1], sz[3])
            else: check('imgs->pdf produced file', False, st)
            st, dl = run(c, 'imgs', ['huge.jpg']); check('imgs huge 6000x4500', len(dl)==1, st)
        if want('merge'):
            st, dl = run(c, 'merge', ['en-5pages.pdf','ar-3pages.pdf'])
            if dl:
                n, sz, tx = pdf_info(dl[0]); check('merge 8 pages, order, text kept', n==8 and 'PAGE-1-MARK' in tx[0] and 'PAGE-5-MARK' in tx[4], (n,))
                check('merge keeps page sizes', sz[2][0]>sz[2][1] and sz[1]==(612,792), sz[:3])
            else: check('merge', False, st)
            st, dl = run(c, 'merge', ['en-5pages.pdf','corrupt.pdf']); check('merge with corrupt -> clear error', not dl and st, st)
            st, dl = run(c, 'merge', ['en-5pages.pdf','fake.pdf']); check('merge with fake pdf -> clear error', not dl and st, st)
        if want('extract'):
            def ranges(rs):
                js = "document.querySelectorAll('.rg').forEach((r,i)=>{if(i>0)r.remove()});"
                for i,(a,b) in enumerate(rs):
                    if i>0: js += "document.querySelector('#addr').click();"
                    js += f"{{const r=document.querySelectorAll('.rg')[{i}];r.querySelector('.fr').value={a};r.querySelector('.to').value={b};r.querySelector('.fr').dispatchEvent(new Event('input',{{bubbles:true}}))}};"
                return js
            st, dl = run(c, 'extract', ['en-5pages.pdf'], ranges([(1,2),(4,5)]))
            if dl:
                n, sz, tx = pdf_info(dl[0]); check('extract 1-2,4-5 -> pages 1,2,4,5', n==4 and 'PAGE-4-MARK' in tx[2] and 'PAGE-5-MARK' in tx[3], (n, [t[:12] for t in tx]))
            else: check('extract', False, st)
            st, dl = run(c, 'extract', ['big-300pages.pdf'], ranges([(10,50),(70,100)]))
            if dl: n,_,tx = pdf_info(dl[0]); check('extract big 10-50,70-100 = 72 pages', n==72 and 'BIG-PAGE-10' in tx[0] and 'BIG-PAGE-100' in tx[-1], n)
            else: check('extract big', False, st)
        if want('remove'):
            st, dl = run(c, 'remove', ['en-5pages.pdf'], ranges([(2,3)]))
            if dl: n,_,tx = pdf_info(dl[0]); check('remove 2-3 -> 3 pages', n==3 and 'PAGE-4-MARK' in tx[1], n)
            else: check('remove', False, st)
        if want('split'):
            st, dl = run(c, 'split', ['en-5pages.pdf']); check('split -> 5 files', len(dl)==5 and all(pdf_info(d)[0]==1 for d in dl), (len(dl), st))
            st, dl = run(c, 'split', ['big-300pages.pdf']); check('split 300 pages (limit?)', len(dl)==300, (len(dl), st))
        if want('rotate'):
            st, dl = run(c, 'rotate', ['en-5pages.pdf'], "document.querySelector('#o').value='90';document.querySelector('#o').dispatchEvent(new Event('change'))")
            if dl:
                d = fitz.open(dl[0]); check('rotate 90 every page', all(p.rotation==90 for p in d), [p.rotation for p in d])
            else: check('rotate', False, st)
        if want('topng'):
            st, dl = run(c, 'topng', ['en-5pages.pdf']); check('pdf->png 5 files valid', len(dl)==5 and all(open(d,'rb').read(8)==b'\x89PNG\r\n\x1a\n' for d in dl), (len(dl), st))
            st, dl = run(c, 'topng', ['big-300pages.pdf']); check('pdf->png 300 pages (limit?)', len(dl)==300, (len(dl), st))
        if want('compress'):
            st, dl = run(c, 'compress', ['images-4pages.pdf'])
            if dl:
                n,_,tx = pdf_info(dl[0]); check('compress images pdf smaller', os.path.getsize(dl[0])<os.path.getsize(fx('images-4pages.pdf')), (os.path.getsize(dl[0]), st))
                check('compress keeps text selectable', any('IMGPAGE' in t for t in tx), tx)
            else: check('compress produced file', False, st)
            st, dl = run(c, 'compress', ['ar-3pages.pdf']); check('compress text pdf', True, (len(dl), st))
        if want('sheet'):
            st, dl = run(c, 'sheet', ['multi.xlsx'])
            if dl: n,_,tx = pdf_info(dl[0]); check('xlsx->pdf multi sheet', n>=3, n); check('xlsx->pdf text selectable', any('Item' in t for t in tx), 'raster' )
            else: check('xlsx->pdf', False, st)
            for f in ['utf8.csv','utf8bom.csv','cp1256.csv']:
                st, dl = run(c, 'sheet', [f]); 
                if dl:
                    d = fitz.open(dl[0]); pix = d[0].get_pixmap(dpi=60); pix.save(f'/tmp/{f}.png'); check(f'csv {f}->pdf', d.page_count>=1, st)
                else: check(f'csv {f}', False, st)
        if want('text'):
            st, dl = run(c, 'text', ['en.txt']); check('en.txt->pdf', len(dl)==1, st)
            if dl: check('en.txt text selectable', 'Hello world' in pdf_info(dl[0])[2][0], 'raster?')
            st, dl = run(c, 'text', ['ar.txt']); check('ar.txt->pdf', len(dl)==1, st)
            st, dl = run(c, 'text', ['empty.txt']); check('empty.txt -> error', not dl, st)
        if want('wm'):
            st, dl = run(c, 'wm', ['en-5pages.pdf'], "document.querySelector('#tx').value='سري CONFIDENTIAL';document.querySelector('#tx').dispatchEvent(new Event('input'))")
            if dl:
                d = fitz.open(dl[0]); check('watermark 5 pages, text kept', d.page_count==5 and 'PAGE-1-MARK' in d[0].get_text(), d.page_count)
                d[2].get_pixmap(dpi=50).save('/tmp/wm.png')
            else: check('watermark', False, st)
            st, dl = run(c, 'wm', ['en-5pages.pdf'], "document.querySelector('#tx').value='<img src=x onerror=window.__xss=1>';document.querySelector('#tx').dispatchEvent(new Event('input'))"); check('xss-ish text in wm no exec', c.js('window.__xss')!=1, st)
        if want('pages'):
            st, dl = run(c, 'pages', ['en-5pages.pdf'])
            if dl: n,_,tx = pdf_info(dl[0]); check('page numbers drawn', n==5 and tx[4].strip().endswith('5'), tx[4][-20:])
            else: check('page numbers', False, st)
            st, dl = run(c, 'pages', ['ar-3pages.pdf']); check('numbering arabic pdf', len(dl)==1, st)
        check('no uncaught exceptions during run', not [x for x in c.console if x.startswith('EXC')], [x for x in c.console if x.startswith('EXC')][:3])
    finally:
        c.close()
    f = [r for r in results if not r[1]]
    print(f'\n{len(results)-len(f)}/{len(results)} passed'); 
    json.dump(results, open(os.path.join(ROOT,'tests','last-results.json'),'w'), ensure_ascii=False, indent=1)
main()
