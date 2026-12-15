"""Scripted, invisible RPCS3 runs (hidden desktop "dyrl_capture"; never takes focus).
The game's hard-disk install (dev_hdd0/game/BLJS93007_INSTALL) is deleted before each boot so the disc is used.
usage: python -X utf8 tools/run.py RUNNAME GAME STEP [STEP ...]
       python -X utf8 tools/run.py RUNNAME attach STEP ...   (steps on the copy left running by "keep" in RUNNAME)
  GAME  = a test folder (test_NAME) or an .iso
  steps: wait:S              wait S seconds
         key:K[:HOLD[:N]]    press key K (name below) for HOLD s (default 0.6; shorter presses are missed), N times (0.5 s apart)
         shot:LABEL          RPCS3 screenshot (F12) -> captures/RUNNAME/LABEL.png
         shots:LABEL:N:S     N screenshots S seconds apart
         keep                leave RPCS3 running at the end (pid in captures/RUNNAME/pid.txt)
         stop                (attach) stop that copy at the end
         until:REF[:KEY[:EVERY[:TIMEOUT]]]  take screenshots until the screen matches reference REF (work/refs/REF.png
                             at the box in work/refs/boxes.json), pressing KEY between tries (default: none, every 3 s,
                             timeout 300 s); fails with a screenshot captures/RUNNAME/fail_REF.png
Pad = RPCS3 default keyboard pad (DYRL: to be checked): Cross X, Circle C, Square Z, Triangle V, Start Enter, Select Space,
d-pad arrows, L1 Q, R1 E, L2 R, R2 T. Names: cross circle square triangle start select up down left right l1 r1 l2 r2."""
import ctypes, glob, os, shutil, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "capture"))
from hidden_desktop import HiddenProcess, on_desktop
import winshot
u = ctypes.windll.user32
EXE = os.path.join(ROOT, "captures", "rpcs3", "rpcs3.exe")
SHOTS = os.path.join(ROOT, "captures", "rpcs3", "screenshots", "BLJS93007")
VK = dict(cross=0x58, circle=0x43, square=0x5A, triangle=0x56, start=0x0D, select=0x20, up=0x26, down=0x28,
          left=0x25, right=0x27, l1=0x51, r1=0x45, l2=0x52, r2=0x54, f12=0x7B)
EXTENDED = {0x25, 0x26, 0x27, 0x28}

def lparam(vk, up):
    sc = u.MapVirtualKeyW(vk, 0)
    lp = 1 | (sc << 16) | ((1 << 24) if vk in EXTENDED else 0)
    return lp | ((3 << 30) if up else 0)

def stop_ours():
    """Stop RPCS3 copies started by earlier runs (pids in captures/*/pid.txt); never touches other programs."""
    import subprocess
    for f in glob.glob(os.path.join(ROOT, "captures", "*", "pid.txt")):
        pid = open(f).read().strip()
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True)
        if "rpcs3" in r.stdout.lower():
            subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True)
        os.remove(f)

class Attached:
    """The RPCS3 copy left running by an earlier run with "keep" (captures/RUNNAME/pid.txt)."""
    def __init__(self, run):
        self.out = os.path.join(ROOT, "captures", run)
        self.pid = int(open(os.path.join(self.out, "pid.txt")).read()); self.h = None
    def stop(self):
        import subprocess; subprocess.run(["taskkill", "/PID", str(self.pid), "/F"], capture_output=True)
        os.remove(os.path.join(self.out, "pid.txt"))

INSTALL = os.path.join(ROOT, "captures", "rpcs3", "dev_hdd0", "game", "BLJS93007_INSTALL")

class Game:
    def __init__(self, game, run):
        stop_ours()
        if os.path.isdir(INSTALL):  # the game copies its packs here on first boot and reads them from here after
            shutil.rmtree(INSTALL)  # (our private RPCS3 only): remove so every test disc is installed fresh
        self.out = os.path.join(ROOT, "captures", run); os.makedirs(self.out, exist_ok=True)
        self.p = HiddenProcess([EXE, "--no-gui", os.path.abspath(game)], cwd=os.path.dirname(EXE))
        open(os.path.join(self.out, "pid.txt"), "w").write(str(self.p.pid))
        self.h = None; self.pid = self.p.pid

    def window(self, timeout=600):
        t = time.time()
        while time.time() - t < timeout:
            for h, _, title, vis, _r in on_desktop(lambda: winshot.windows(self.pid)):
                if vis and title.startswith("FPS"): self.h = h; return h
            time.sleep(2)
        raise RuntimeError("no game window")

    def key(self, name, hold=0.6):
        vk = VK[name]; h = self.h or self.window()
        on_desktop(lambda: u.PostMessageW(h, 0x100, vk, lparam(vk, False)))
        time.sleep(hold)
        on_desktop(lambda: u.PostMessageW(h, 0x101, vk, lparam(vk, True)))

    def shot(self, label):
        before = set(glob.glob(os.path.join(SHOTS, "*.png")))
        self.key("f12", 0.05)
        for _ in range(50):
            time.sleep(0.2)
            new = set(glob.glob(os.path.join(SHOTS, "*.png"))) - before
            if new:
                time.sleep(0.3); dst = os.path.join(self.out, label + ".png")
                shutil.move(new.pop(), dst); return dst
        print("screenshot failed:", label)

    def fps(self):
        n = u.GetWindowTextLengthW(self.h); b = ctypes.create_unicode_buffer(n + 1)
        on_desktop(lambda: u.GetWindowTextW(self.h, b, n + 1)); return b.value

    def stop(self): self.p.kill()

REFS = os.path.join(ROOT, "work", "refs")

def matches(png, ref):
    import json
    from PIL import Image, ImageChops, ImageStat
    box = json.load(open(os.path.join(REFS, "boxes.json")))[ref]
    a = Image.open(png).convert("L").crop(box); b = Image.open(os.path.join(REFS, ref + ".png")).convert("L")
    # compare the bright (text) pixels only: backgrounds behind see-through boxes change
    a = a.point(lambda v: 255 if v > 150 else 0); b = b.point(lambda v: 255 if v > 150 else 0)
    return ImageStat.Stat(ImageChops.difference(a, b)).mean[0] / 255 < 0.06

def until(g, ref, key=None, every=3.0, timeout=300.0):
    t = time.time()
    while time.time() - t < timeout:
        p = g.shot("_until")
        if p and matches(p, ref): os.remove(p); return True
        if key: g.key(key)
        time.sleep(every)
    if p: shutil.move(p, os.path.join(g.out, f"fail_{ref}.png"))
    raise SystemExit(f"screen {ref} not reached")

def main():
    run, game, steps = sys.argv[1], sys.argv[2], sys.argv[3:]
    if game == "attach":
        g = Attached(run)
        for m in ("window", "key", "shot", "fps"): setattr(Attached, m, getattr(Game, m))
    else: g = Game(game, run)
    g.window(); keep = game == "attach" and "stop" not in steps
    for s in steps:
        a = s.split(":")
        if a[0] == "wait": time.sleep(float(a[1]))
        elif a[0] == "key":
            hold = float(a[2]) if len(a) > 2 else 0.6; n = int(a[3]) if len(a) > 3 else 1
            for i in range(n): g.key(a[1], hold); time.sleep(0.5)
        elif a[0] == "shot": print(g.shot(a[1]))
        elif a[0] == "shots":
            for i in range(int(a[2])): print(g.shot(f"{a[1]}_{i:02d}")); time.sleep(float(a[3]))
        elif a[0] == "until":
            until(g, a[1], a[2] if len(a) > 2 and a[2] else None, float(a[3]) if len(a) > 3 else 3.0,
                  float(a[4]) if len(a) > 4 else 300.0)
        elif a[0] == "keep": keep = True
        elif a[0] == "stop": keep = False
        print(time.strftime("%H:%M:%S"), s, flush=True)
    if not keep: g.stop()

if __name__ == "__main__":
    main()
