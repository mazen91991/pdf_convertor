const VER='atlas-v4';
const FILES=['./','index.html','css/app.css','js/app.js','manifest.webmanifest','icons/icon-192.png','icons/icon-512.png','lib/pdf-lib.min.js','lib/pdf.min.js','lib/pdf.worker.min.js','lib/xlsx.full.min.js'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(VER).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==VER).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;
 e.respondWith(caches.match(e.request,{ignoreSearch:true}).then(r=>r||fetch(e.request)))});
