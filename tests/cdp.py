"""Minimal Chrome DevTools driver (no external deps besides websocket-client)."""
import json, subprocess, time, urllib.request, os, tempfile, shutil, threading
import websocket

class Chrome:
    def __init__(self, port=9333, mobile=False, extra=None):
        self.port = port
        self.dl = tempfile.mkdtemp(prefix='dl')
        self.ud = tempfile.mkdtemp(prefix='ud')
        args = ['google-chrome','--headless=new','--no-sandbox','--disable-gpu',f'--remote-debugging-port={port}',
                f'--user-data-dir={self.ud}','--allow-file-access-from-files','--no-first-run','about:blank']
        if extra: args += extra
        self.p = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            try:
                self.targets = json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json'))
                break
            except Exception: time.sleep(.25)
        t = [x for x in self.targets if x['type']=='page'][0]
        self.ws = websocket.create_connection(t['webSocketDebuggerUrl'], max_size=None, timeout=120)
        self.id = 0; self.events = []
        self.send('Page.enable'); self.send('Runtime.enable'); self.send('Network.enable'); self.send('DOM.enable')
        self.send('Browser.setDownloadBehavior', behavior='allow', downloadPath=self.dl, eventsEnabled=True)
        self.console = []
    def send(self, method, **params):
        self.id += 1; i = self.id
        self.ws.send(json.dumps({'id': i, 'method': method, 'params': params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get('id') == i:
                if 'error' in m: raise RuntimeError(f'{method}: {m["error"]}')
                return m.get('result', {})
            self._ev(m)
    def _ev(self, m):
        self.events.append(m)
        if m.get('method') == 'Runtime.consoleAPICalled':
            self.console.append(' '.join(str(a.get('value', a.get('description',''))) for a in m['params']['args']))
        if m.get('method') == 'Runtime.exceptionThrown':
            self.console.append('EXC: ' + json.dumps(m['params']['exceptionDetails'].get('exception',{}).get('description', ''))[:300])
    def pump(self, secs):
        end = time.time() + secs
        self.ws.settimeout(0.2)
        while time.time() < end:
            try: self._ev(json.loads(self.ws.recv()))
            except Exception: pass
        self.ws.settimeout(120)
    def goto(self, url, wait=1.5):
        self.send('Page.navigate', url=url); self.pump(wait)
    def js(self, expr, await_=True):
        r = self.send('Runtime.evaluate', expression=expr, awaitPromise=await_, returnByValue=True)
        if 'exceptionDetails' in r:
            raise RuntimeError(json.dumps(r['exceptionDetails'])[:500])
        return r['result'].get('value')
    def wait_for(self, expr, timeout=60):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.js(expr): return True
            except Exception: pass
            self.pump(.3)
        return False
    def set_files(self, selector, paths):
        doc = self.send('DOM.getDocument', depth=1)
        n = self.send('DOM.querySelector', nodeId=doc['root']['nodeId'], selector=selector)
        self.send('DOM.setFileInputFiles', files=paths, nodeId=n['nodeId'])
    def shot(self, path, full=False):
        import base64
        r = self.send('Page.captureScreenshot', format='png', captureBeyondViewport=full)
        open(path,'wb').write(base64.b64decode(r['data']))
    def viewport(self, w, h, mobile=False):
        self.send('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=2 if mobile else 1, mobile=mobile)
    def offline(self, on=True):
        self.send('Network.emulateNetworkConditions', offline=on, latency=0, downloadThroughput=-1, uploadThroughput=-1)
    def downloads(self):
        time.sleep(.5)
        return sorted(f for f in os.listdir(self.dl) if not f.endswith('.crdownload'))
    def clear_downloads(self):
        for f in os.listdir(self.dl): os.remove(os.path.join(self.dl, f))
    def close(self):
        try: self.p.terminate()
        except Exception: pass
        shutil.rmtree(self.ud, ignore_errors=True)
