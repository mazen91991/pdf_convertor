"""Builds dist/Atlas-PDF-Tools-offline.html: one self-contained file (no server, no internet)."""
import re, os
R=os.path.dirname(os.path.abspath(__file__)); rd=lambda p:open(os.path.join(R,p),encoding='utf8').read()
safe=lambda t:t.replace('</script','<\\/script')
h=rd('index.html')
h=re.sub(r'<link rel="manifest"[^>]*>','',h); h=h.replace('<link rel="icon" href="icons/icon-192.png"><link rel="apple-touch-icon" href="icons/icon-192.png">','')
h=h.replace('<link rel="stylesheet" href="css/app.css">','<style>'+rd('css/app.css')+'</style>')
for n in ['pdf-lib.min','pdf.min','xlsx.full.min']:
    h=h.replace(f'<script src="lib/{n}.js"></script>','<script>'+safe(rd(f'lib/{n}.js'))+'</script>')
app=rd('js/app.js').replace("pdfjsLib.GlobalWorkerOptions.workerSrc='lib/pdf.worker.min.js';","pdfjsLib.GlobalWorkerOptions.workerSrc=URL.createObjectURL(new Blob([document.getElementById('pdfw').textContent],{type:'text/javascript'}));")
app=re.sub(r"if\('serviceWorker'.*\n?",'',app)
h=h.replace('<script src="js/app.js"></script>','<script type="text/plain" id="pdfw">'+safe(rd('lib/pdf.worker.min.js'))+'</script><script>'+safe(app)+'</script>')
os.makedirs(os.path.join(R,'dist'),exist_ok=True)
open(os.path.join(R,'dist','Atlas-PDF-Tools-offline.html'),'w',encoding='utf8').write(h)
print(len(h))
