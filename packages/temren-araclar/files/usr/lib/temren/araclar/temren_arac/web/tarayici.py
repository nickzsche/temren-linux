"""Ekransiz Chromium ile gezme: JavaScript'in kurdugu sayfalar, arka plan istekleri, tarayicida calisan XSS.
Tarayiciyla boru uzerinden konusulur (--remote-debugging-pipe); dinleyen port acilmaz.
Kapsam disina ve sakincali adreslere giden istekler tarayici icinde durdurulur."""
import base64, itertools, json, os, queue, shutil, subprocess, tempfile, threading, time
from urllib.parse import quote, urldefrag, urlsplit
from ..ortak import Hata
from .gezgin import SAKINCALI, JsonNokta, Nokta, bicim, govde_nokta

TOPLA = r"""(()=>{const g=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0};
const b=[...document.querySelectorAll('a[href],area[href]')].map(e=>e.href);
document.querySelectorAll('[routerlink]').forEach(e=>b.push(new URL((document.querySelector('app-root')?'#':'')+e.getAttribute('routerlink'),location.href).href));
return JSON.stringify({b:b.slice(0,2000),adres:location.href,parola:!!document.querySelector('input[type=password]')})})()"""
DOLDUR = r"""(async()=>{const bekle=t=>new Promise(r=>setTimeout(r,t)),kotu=/%s/i,ilk=location.href,y=new Set();
const gor=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&!e.disabled};
for(const e of [...document.querySelectorAll('input[type=search],input[type=text],input:not([type])')].filter(gor).slice(0,6)){
 Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(e,'temren');
 for(const t of ['input','change'])e.dispatchEvent(new Event(t,{bubbles:true}));
 for(const t of ['keydown','keypress','keyup'])e.dispatchEvent(new KeyboardEvent(t,{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true}));
 await bekle(150);y.add(location.href)}
for(const e of [...document.querySelectorAll('button,[role=button],[role=tab],summary')].filter(e=>gor(e)&&!(e.type==='submit'&&e.form)&&!kotu.test((e.innerText||'')+' '+(e.id||'')+' '+(e.getAttribute('aria-label')||''))).slice(0,12)){
 if(!e.isConnected)continue;try{e.click()}catch(x){}await bekle(250);y.add(location.href);
 document.querySelectorAll('a[href]').forEach(a=>y.add(a.href))}
return JSON.stringify([...y].slice(0,500))})()"""
KOTU_JS = "log ?out|sign ?out|çıkış|cikis|delete|remove|sil\\b|kaldır|reset|sıfırla|destroy|unsubscribe|satın|öde|pay\\b|buy|order|checkout|onayla"

def bul():
    return next((y for y in map(shutil.which, ("chromium", "chromium-headless-shell", "google-chrome", "chromium-browser")) if y), None)

class Tarayici:
    def __init__(s, ist, form=False, dis=False):
        y = bul()
        if not y: raise Hata("Tarayıcı bulunamadı: sudo apt install chromium")
        s.i, s.form, s.dis = ist, form, dis; s.no, s.bekleyen, s.olay = itertools.count(1), {}, queue.Queue(); s.nokta, s.adres, s.engel, s.cagri, s.ucan, s.son, s.serbest, s.kez = {}, [], set(), set(), set(), time.monotonic(), False, {}
        s.t = tempfile.TemporaryDirectory(prefix="temren-tarayici-", ignore_cleanup_errors=True); r1, w1 = os.pipe(); r2, w2 = os.pipe()
        k = [y, "--headless=new", "--remote-debugging-pipe", f"--user-data-dir={s.t.name}", "--no-first-run", "--no-default-browser-check", "--disable-background-networking", "--disable-component-update", "--disable-sync", "--disable-extensions", "--disable-gpu", "--disable-dev-shm-usage", "--ignore-certificate-errors", "--mute-audio", "--disable-features=OptimizationHints,MediaRouter,Translate"]
        if "headless-shell" in y: k[1] = "--headless"
        if os.geteuid() == 0: k.append("--no-sandbox")
        if ist.vekil: k += [f"--proxy-server={ist.vekil.hostname}:{ist.vekil.port or 8080}", "--proxy-bypass-list=<-loopback>"]
        elif not dis:       # WebSocket dahil, kapsamda adi gecmeyen hicbir sunucu cozulmez
            k.append("--host-resolver-rules=" + ", ".join(["MAP * ~NOTFOUND", *[f"EXCLUDE {h}" for h in {ist.ana, *[h for h in ist.proje.b["hedefler"] if "/" not in h]} if h]]))
        s.p = subprocess.Popen(["bash", "-c", 'exec "$@" 3<&"$TMR_R" 4>&"$TMR_W"', "temren", *k, "about:blank"], pass_fds=(r1, w2), env={**os.environ, "TMR_R": str(r1), "TMR_W": str(w2)}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        os.close(r1); os.close(w2); s.yaz_, s.oku_ = os.fdopen(w1, "wb", 0), os.fdopen(r2, "rb"); s.kilit = threading.Lock()
        threading.Thread(target=s._oku, daemon=True).start(); threading.Thread(target=s._isle, daemon=True).start(); s.oturum = None
        try:
            h = s("Target.createTarget", url="about:blank")["targetId"]; s.oturum = s("Target.attachToTarget", targetId=h, flatten=True)["sessionId"]
            s("Browser.setDownloadBehavior", _o=None, behavior="deny"); s("Page.enable"); s("Runtime.enable"); s("Network.enable"); s("Network.setCacheDisabled", cacheDisabled=True)
            ua = s("Browser.getVersion", _o=None)["userAgent"].replace("Headless", ""); s("Network.setUserAgentOverride", userAgent=f"{ua} {ist.ajan}"); s("Runtime.addBinding", name="tmrCagri")
            s("Network.setBypassServiceWorker", bypass=True); s("Fetch.enable", patterns=[{"urlPattern": "*"}]); s._cerez_yukle()
        except Hata: s.kapat(); raise
    def __enter__(s): return s
    def __exit__(s, *_): s.kapat()
    def kapat(s):
        try: s.p.terminate(); s.p.wait(5)
        except subprocess.TimeoutExpired: s.p.kill(); s.p.wait()
        for f in (s.yaz_, s.oku_):
            try: f.close()
            except OSError: pass
        s.t.cleanup()
    # --- protokol ---
    def _gonder(s, m, _o=0, **p):
        n = next(s.no); v = {"id": n, "method": m, "params": p}
        if (o := s.oturum if _o == 0 else _o): v["sessionId"] = o
        with s.kilit: s.yaz_.write(json.dumps(v).encode() + b"\0")
        return n
    def __call__(s, m, _o=0, _sure=20, **p):
        q = queue.Queue(1); n = next(s.no); v = {"id": n, "method": m, "params": p}
        if (o := s.oturum if _o == 0 else _o): v["sessionId"] = o
        s.bekleyen[n] = q
        try:
            with s.kilit: s.yaz_.write(json.dumps(v).encode() + b"\0")
            r = q.get(timeout=_sure)
        except (OSError, ValueError, queue.Empty): raise Hata(f"Tarayıcı yanıt vermedi ({m}).") from None
        finally: s.bekleyen.pop(n, None)
        if r is None: raise Hata("Tarayıcı kapandı.")
        if "error" in r: raise Hata(f"Tarayıcı: {r['error'].get('message')}")
        return r["result"]
    def _oku(s):
        t = b""
        try:
            while (p := s.oku_.read1(1 << 16)):
                t += p
                while b"\0" in t:
                    m, t = t.split(b"\0", 1); m = json.loads(m)
                    if "id" in m:
                        if (q := s.bekleyen.get(m["id"])): q.put(m)
                    else: s.olay.put(m)
        except (OSError, ValueError): pass
        s.olay.put(None)
        for q in list(s.bekleyen.values()): q.put(None)
    def _isle(s):
        while (m := s.olay.get()):
            a, p = m["method"], m.get("params", {})
            try:
                if a == "Fetch.requestPaused": s._istek(p)
                elif a == "Network.requestWillBeSent":
                    b = p["request"]["url"].split("?")[0]; s.kez[b] = s.kez.get(b, 0) + 1
                    if s.kez[b] <= 3 and p.get("type") not in ("Image", "Media", "Font", "EventSource", "Ping"): s.ucan.add(p["requestId"]); s.son = time.monotonic()     # surekli yoklayan adresler beklenmez
                elif a in ("Network.loadingFinished", "Network.loadingFailed") and p["requestId"] in s.ucan: s.ucan.discard(p["requestId"]); s.son = time.monotonic()
                elif a == "Runtime.bindingCalled": s.cagri.add(p["payload"])
                elif a == "Page.javascriptDialogOpening": s._gonder("Page.handleJavaScriptDialog", accept=False)
            except (OSError, ValueError): return
    def _istek(s, p):
        r = p["request"]; u = r["url"]; kimlik = p["requestId"]; tur_ = p.get("resourceType", ""); dur = lambda n="BlockedByClient": s._gonder("Fetch.failRequest", requestId=kimlik, errorReason=n)
        if tur_ in ("Image", "Media", "Font"): return dur()          # gezmeye katkisi yok
        if u.split(":")[0] in ("data", "blob", "about"): return s._gonder("Fetch.continueRequest", requestId=kimlik)
        h = urlsplit(u).hostname or ""; tur = tur_; yon = r["method"]
        try: s.i.izinli(h)
        except Hata:
            s.engel.add(h)
            if s.dis and yon == "GET" and tur in ("Script", "Stylesheet", "Font"): return s._gonder("Fetch.continueRequest", requestId=kimlik)
            return dur()
        kaynak = tur in ("Script", "Stylesheet")
        if not kaynak and SAKINCALI.search(urlsplit(u).path + "?" + urlsplit(u).query) and not s.serbest: s.i.sakinca.add(u); return dur()
        if yon == "GET" and not kaynak: s.adres.append(u)
        elif yon in ("POST", "PUT", "PATCH") and not s.serbest:
            g = "".join(base64.b64decode(x.get("bytes", "")).decode("utf-8", "replace") for x in r.get("postDataEntries", [])) or r.get("postData", "")
            n = govde_nokta(u, yon, g, next((v for k, v in r["headers"].items() if k.lower() == "content-type"), ""))
            if n: s.nokta.setdefault(n.anahtar(), n)
        if yon not in ("GET", "HEAD", "OPTIONS") and not ((s.form and yon != "DELETE") or s.serbest): return dur()
        try: s.i.nefes()
        except Hata: return dur()
        b = {k: v for k, v in r["headers"].items()}
        if h == s.i.ana:
            for k, v in b.items():
                if k.lower() == "authorization" and v and not any(x[0].lower() == "authorization" for x in s.i.ek): s.i.ek.append((k, v))    # sayfanin kendi jetonu denemelerde de kullanilir
            for k, v in s.i.ek:
                if k.lower() != "cookie": b = {x: y for x, y in b.items() if x.lower() != k.lower()} | {k: v}
        s._gonder("Fetch.continueRequest", requestId=kimlik, headers=[{"name": k, "value": v} for k, v in b.items()])
    # --- cerez ---
    def _cerez_yukle(s):
        c = dict(s.i.cerez.get(s.i.ana, {}))
        for k, v in s.i.ek:
            if k.lower() == "cookie": c |= dict(x.strip().split("=", 1) for x in v.split(";") if "=" in x)
        for k, v in c.items():
            try: s("Network.setCookie", name=k, value=v, url=s.i.taban)
            except Hata: pass
    def cerez_al(s):
        for c in s("Network.getCookies", urls=[s.i.taban])["cookies"]: s.i.cerez.setdefault(s.i.ana, {})[c["name"]] = c["value"]
    # --- sayfa ---
    def ac(s, u, encok=8, bekle=None):
        s.ucan.clear(); s.kez.clear(); s.son = time.monotonic()
        if urldefrag(u)[1]: s("Page.navigate", url="about:blank")        # yalnizca parca degisirse sayfa yeniden yuklenmez
        r = s("Page.navigate", url=u, _sure=30); s.dur(encok, bekle); return "errorText" not in r
    def dur(s, encok=8, bekle=None):
        b = time.monotonic(); time.sleep(.25)
        while time.monotonic() - b < encok and not (bekle and bekle in s.cagri) and (not s.olay.empty() or time.monotonic() - s.son < .5 or (s.ucan and time.monotonic() - s.son < 3)): time.sleep(.1)
    def js(s, kod, sure=20):
        r = s("Runtime.evaluate", expression=kod, awaitPromise=True, returnByValue=True, _sure=sure)
        return r.get("result", {}).get("value")
    def gez(s, g, encok=30, bildir=lambda *_: None):
        """Bulunan HTML sayfalarini tarayicida acar; yeni adres ve noktalari g'ye ekler."""
        bic = lambda u: (*bicim(u), urldefrag(u)[1].split("?")[0] if urldefrag(u)[1][:1] in "/!" else "")
        sira = [y.url for y in g.sayfa if y.html] + g.parca; gorulen = {bic(u) for u in sira}; n = 0
        while sira and n < encok:
            u = sira.pop(0); n += 1; bildir(n, len(sira), u)
            if not s.ac(u): continue
            try: v = json.loads(s.js(TOPLA) or "{}"); bag = v.get("b", []) + [v.get("adres", "")]; bag += json.loads(s.js(DOLDUR % KOTU_JS) or "[]"); s.dur(4)
            except Hata: s.ac("about:blank"); continue            # tiklama sayfayi degistirdi
            for x in bag:
                g.ekle(x); p = urldefrag(x)[1]
                if not x.startswith("http") or urlsplit(x).netloc != g.host or p[:1] not in ("/", "!") or not p or SAKINCALI.search(p): continue
                if "?" in p and x not in g.parca: g.parca.append(x)
                if bic(x) not in gorulen: gorulen.add(bic(x)); sira.append(x)
        for u in s.adres: g.ekle(u)
        for k, x in s.nokta.items(): g.nokta.setdefault(k, x)
        s.adres.clear(); s.cerez_al(); return n
    def giris(s, u, ad, parola):
        """Giris formunu doldurur. Basariliysa True."""
        s.ac(u)
        for _ in range(20):
            if s.js("!!document.querySelector('input[type=password]')"): break
            time.sleep(.5)
        else: raise Hata("Giriş sayfasında parola alanı bulunamadı.")
        s.serbest = True
        try:
            s.js("""(async(a,p)=>{const P=[...document.querySelectorAll('input[type=password]')].find(e=>e.offsetParent)||document.querySelector('input[type=password]');const K=P.form||document;
const U=[...K.querySelectorAll('input')].find(e=>/^(text|email|tel|)$/.test(e.getAttribute('type')||'')&&e.offsetParent);const yaz=(e,v)=>{e.focus();Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(e,v);for(const t of ['input','change','blur'])e.dispatchEvent(new Event(t,{bubbles:true}))};
if(U)yaz(U,a);yaz(P,p);await new Promise(r=>setTimeout(r,400));const B=[...K.querySelectorAll('button[type=submit],input[type=submit],button')].find(e=>e.offsetParent&&!e.disabled&&(e.type==='submit'||/giri|log ?in|sign ?in|oturum/i.test(e.innerText+e.id)));setTimeout(()=>B?B.click():P.form&&P.form.requestSubmit(),50)})(%s,%s)""" % (json.dumps(ad), json.dumps(parola)))
            time.sleep(1); s.dur(10)
        finally: s.serbest = False
        ok = not s.js("!!([...document.querySelectorAll('input[type=password]')].find(e=>e.offsetParent))"); s.cerez_al(); return ok
    def xss(s, g, encok=25):
        """Adres parametrelerinde yuku gercekten calistirir. (url, param, yuk) uretir."""
        from urllib.parse import parse_qsl, urlencode
        is_ = [(n.url, "", n.alan) for n in g.nokta.values() if type(n) is Nokta and n.yontem == "GET"]
        for x in g.parca: t, f = urldefrag(x); y, _, q = f.partition("?"); is_.append((t, "#" + y, parse_qsl(q, keep_blank_values=True)))
        k = 0
        for u, f, alan in is_:
            for i, (ad, d) in enumerate(alan):
                for kalip in ("<img src=x onerror=\"tmrCagri('%s')\">", "'\"></script><svg onload=\"tmrCagri('%s')\">", "';tmrCagri('%s');'"):
                    if k >= encok * 3: return
                    k += 1; j = f"x{os.urandom(4).hex()}"; yuk = kalip % j; q = urlencode([(a, yuk if m == i else v) for m, (a, v) in enumerate(alan)], quote_via=quote); tam = f"{u}{f}?{q}"
                    if not s.ac(tam, 4, j): continue
                    if j in s.cagri: yield tam, ad, yuk, bool(f); break
