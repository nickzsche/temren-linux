"""OpenAPI 3 / Swagger 2 tanimindan deneme noktasi uretir."""
import json
from pathlib import Path
from urllib.parse import quote, urlencode, urljoin
from ..ortak import Hata
from .gezgin import SAKINCALI, JsonNokta, Nokta

def ayristir(m):
    try: return json.loads(m)
    except ValueError: pass
    try: import yaml
    except ImportError: raise Hata("YAML tanımı için: sudo apt install python3-yaml") from None
    try: return yaml.safe_load(m)
    except (yaml.YAMLError, RecursionError): raise Hata("API tanımı okunamadı.") from None

def _ref(k, n, d=0):
    while isinstance(n, dict) and "$ref" in n and d < 10:
        r = n["$ref"]; x = k
        if not str(r).startswith("#/"): return {}
        for p in r[2:].split("/"): x = x.get(p.replace("~1", "/").replace("~0", "~"), {}) if isinstance(x, dict) else {}
        n, d = x, d + 1
    return n if isinstance(n, dict) else {}

def ornek(k, sema, d=0, ad=""):
    s = _ref(k, sema)
    for a in ("example", "default"):
        if a in s: return s[a]
    if s.get("examples") and isinstance(s["examples"], list): return s["examples"][0]
    if s.get("enum"): return s["enum"][0]
    if s.get("allOf"): r = {}; [r.update(x) for y in s["allOf"] if isinstance(x := ornek(k, y, d+1), dict)]; return r
    for a in ("oneOf", "anyOf"):
        if s.get(a): return ornek(k, s[a][0], d+1, ad)
    t = s.get("type"); t = next((x for x in t if x != "null"), "string") if isinstance(t, list) else t
    if t == "object" or "properties" in s: return {} if d > 5 else {a: ornek(k, v, d+1, a) for a, v in s.get("properties", {}).items() if not _ref(k, v).get("readOnly")}
    if t == "array": return [] if d > 5 else [ornek(k, s.get("items", {}), d+1, ad)]
    if t in ("integer", "number"): return s.get("minimum", 1)
    if t == "boolean": return True
    return {"date": "2026-01-01", "date-time": "2026-01-01T00:00:00Z", "email": "deneme@example.com", "uuid": "00000000-0000-4000-8000-000000000001", "uri": "http://127.0.0.1/"}.get(s.get("format"), "deneme")

def noktalar(k, kok):
    """(noktalar, taranacak GET adresleri, atlanan)"""
    if not isinstance(k, dict) or not isinstance(k.get("paths"), dict): raise Hata("Bu bir OpenAPI/Swagger tanımı değil.")
    t = (k.get("servers") or [{}])[0].get("url", "") if "openapi" in k else k.get("basePath", ""); taban = urljoin(kok, t.rstrip("/") + "/") if t and "{" not in t else kok; n, adres, atla = [], [], []
    for yol, y in k["paths"].items():
        for yon, i in (y if isinstance(y, dict) else {}).items():
            yon = yon.upper()
            if yon not in ("GET", "POST", "PUT", "PATCH", "DELETE"): continue
            if yon == "DELETE" or SAKINCALI.search(yol) or SAKINCALI.search(str(i.get("operationId", ""))): atla.append(f"{yon} {yol}"); continue
            p = {(x.get("in"), x.get("name")): x for x in (_ref(k, z) for z in [*y.get("parameters", []), *i.get("parameters", [])])}; dg = {a: str(x.get("example", ornek(k, x.get("schema", x)))) for a, x in p.items()}; u = yol
            for (yer, ad), v in dg.items():
                if yer == "path": u = u.replace("{" + ad + "}", quote(v, safe=""))
            if "{" in u: atla.append(f"{yon} {yol}"); continue
            u = urljoin(taban, u.lstrip("/")); q = [(ad, v) for (yer, ad), v in dg.items() if yer == "query"]
            if yon == "GET":
                adres.append(u + ("?" + urlencode(q) if q else ""))
                if q: n.append(Nokta(u, "GET", q, yol))
                continue
            b = _ref(k, i.get("requestBody", {})).get("content", {}); js = next((v for a, v in b.items() if "json" in a), None); g = None
            if js: g = js.get("example", ornek(k, js.get("schema", {})))
            elif ("body", x := next((a for yer, a in p if yer == "body"), None)) in p: g = ornek(k, p["body", x].get("schema", {}))
            if isinstance(g, (dict, list)) and g:
                z = JsonNokta(u + ("?" + urlencode(q) if q else ""), yon, g, yol)
                if z.alan: n.append(z)
            f = b.get("application/x-www-form-urlencoded", {}).get("schema"); f = ornek(k, f) if f else {a: v for (yer, a), v in dg.items() if yer == "formData"}
            if isinstance(f, dict) and f and yon == "POST": n.append(Nokta(u, "POST", [(a, str(v)) for a, v in f.items()], yol))
    return n, adres, atla

def yukle(ist, yer):
    if "://" in yer:
        y = ist.iste(yer, takip=True)
        if not y or y.durum != 200: raise Hata(f"API tanımı alınamadı: {yer}")
        return ayristir(y.metin)
    try: return ayristir(Path(yer).read_text("utf-8"))
    except OSError as e: raise Hata(f"{yer} okunamadı: {e.strerror}") from None
