#!/usr/bin/env python3
"""QEMU test yardimcisi. vm.py AD start bios|uefi [iso] [--disk 60G] [--keep] | shot DOSYA | key ret ... | type METIN | click X Y | ga 'komut' | wait SN | quit"""
import base64, json, os, socket, subprocess, sys, time
n, cmd, a = sys.argv[1], sys.argv[2], sys.argv[3:]
D = f"/work/vm/{n}"; os.makedirs(D, exist_ok=True)
class Q:
    def __init__(s, p, ga=False, to=30):
        s.k = socket.socket(socket.AF_UNIX); s.k.settimeout(to); s.k.connect(p); s.f = s.k.makefile("rw")
        if not ga: s.f.readline(); s("qmp_capabilities")
    def __call__(s, e, **kw):
        s.f.write(json.dumps({"execute": e, "arguments": kw}) + "\n"); s.f.flush()
        while True:
            r = json.loads(s.f.readline().lstrip("\xff"))
            if "error" in r: raise SystemExit(f"hata: {r['error']}")
            if "return" in r: return r["return"]
q = lambda: Q(D + "/qmp")
def keys(k): q()("send-key", keys=[{"type": "qcode", "data": x} for x in k.split("-")], **{"hold-time": 40}); time.sleep(.09)
if cmd == "start":
    fw = a[0]; iso = next((x for x in a[1:] if x.endswith(".iso")), None); disk = D + "/disk.qcow2"
    if "--keep" not in a and iso: subprocess.check_call(["qemu-img", "create", "-q", "-f", "qcow2", disk, a[a.index("--disk")+1] if "--disk" in a else "60G"])
    c = ["qemu-system-x86_64", "-name", n, "-enable-kvm", "-cpu", "host", "-smp", "4", "-m", "4096", "-machine", "q35", "-display", "none", "-daemonize",
         "-device", "virtio-vga,xres=1280,yres=800", "-device", "qemu-xhci", "-device", "usb-tablet", "-device", "virtio-serial", "-nic", "user,model=virtio-net-pci",
         "-chardev", f"socket,path={D}/ga,server=on,wait=off,id=ga", "-device", "virtserialport,chardev=ga,name=org.qemu.guest_agent.0",
         "-qmp", f"unix:{D}/qmp,server=on,wait=off", "-serial", f"file:{D}/serial.log", "-drive", f"file={disk},if=virtio,cache=unsafe,discard=unmap"]
    if fw == "uefi":
        v = D + "/vars.fd"
        if iso or not os.path.exists(v): subprocess.check_call(["cp", "/usr/share/OVMF/OVMF_VARS_4M.fd", v])
        c += ["-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd", "-drive", f"if=pflash,format=raw,file={v}"]
    if iso: c += ["-cdrom", iso, "-boot", "d"]
    subprocess.check_call(c); print("basladi", n, fw)
elif cmd == "shot":
    q()("screendump", filename=D + "/s.ppm"); time.sleep(.3); subprocess.check_call(["convert", D + "/s.ppm", "-quality", "88", a[0]])
elif cmd == "key": [keys(k) for k in a]
elif cmd == "type":
    for ch in a[0]: keys({" ": "spc", ".": "dot", "-": "minus", "/": "slash"}.get(ch, ("shift-" + ch.lower()) if ch.isupper() else ch))
elif cmd == "click":
    x, y = int(a[0]), int(a[1]); w, h = (int(v) for v in subprocess.check_output(["identify", "-format", "%w %h", D + "/s.ppm"]).split()); z = q()
    z("input-send-event", events=[{"type": "abs", "data": {"axis": "x", "value": x*32767//w}}, {"type": "abs", "data": {"axis": "y", "value": y*32767//h}}]); time.sleep(.15)
    for _ in range(2 if "double" in a else 1):
        for d in (True, False): z("input-send-event", events=[{"type": "btn", "data": {"down": d, "button": "left"}}]); time.sleep(.06)
elif cmd in ("ga", "wait"):
    end = time.time() + (float(a[0]) if cmd == "wait" else 10)
    while True:
        try: g = Q(D + "/ga", True, 3); g("guest-ping"); break
        except (OSError, SystemExit, ValueError):
            if time.time() > end: raise SystemExit("konuk ajani yanit vermiyor")
            time.sleep(1)
    if cmd == "wait": print("konuk hazir"); sys.exit()
    p = g("guest-exec", path="/bin/bash", arg=["-c", a[0]], **{"capture-output": True})["pid"]
    while True:
        r = g("guest-exec-status", pid=p)
        if r["exited"]: break
        time.sleep(.3)
    for k in ("out-data", "err-data"):
        if k in r: print(base64.b64decode(r[k]).decode(errors="replace"), end="")
    sys.exit(r.get("exitcode", 1))
elif cmd == "quit": q()("quit")
