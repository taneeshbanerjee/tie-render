r"""Full render of video #03: each storybook shot = its still scene (stills.py) + its motion (ANIM below).

  blender.exe -b --python production/blender/shots.py -- [--preview] [--res 1080] [s01a s06b ...]   (no ids = all)
Frames: production/renders/<sid>/f_0001.png ... (1080x1920, 30 fps, resumable). Frame counts come from the real
voice timing (voice/line_times.json + storybook shot weights). Driver: production/render_all.py (one process per shot).
"""
import json, os, sys, time, traceback
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stills as S  # noqa: E402
K = S.K
import anim_kit as A  # noqa: E402  (tools/)

VID = S.VID
FPS = 30
SAMPLES = int(os.environ.get("TIE_SAMPLES", "8"))
REN = os.path.join(VID, "production", "renders")


def windows():
    sb = json.load(open(os.path.join(VID, "storyboard", "storybook.json"), encoding="utf-8"))
    lt = json.load(open(os.path.join(VID, "voice", "line_times.json"), encoding="utf-8")); ls = lt["lines"]
    real = {x["id"]: (x["start"], ls[k + 1]["start"] if k + 1 < len(ls) else lt["total"]) for k, x in enumerate(ls)}
    out = {}
    for s in sb["scenes"]:
        t0, t1 = real[s["id"]]; tw = sum(sh.get("w", 1) for sh in s["shots"]); st = t0
        for i, sh in enumerate(s["shots"]):
            d = (t1 - t0) * sh.get("w", 1) / tw
            a, b = round(st * FPS), round((st + d) * FPS)
            out[f"{s['id']}{chr(97 + i)}"] = (a, b - a); st += d
    return out


def ob(prefix):
    return [o for o in bpy.data.objects if o.name.startswith(prefix)]


def one(prefix):
    return next(o for o in bpy.data.objects if o.name.startswith(prefix))


ANIM = {}


def anim(*sids):
    def deco(f):
        for s in sids:
            ANIM[s] = f
        return f
    return deco


def a_hold(n):
    c, t = A.cam_rig()
    A.move(c, 1, n, dloc=(0.06, 0.15, 0.02))


def slam_lock(n, c):
    lock = one("lock"); hit = 6
    A.move(lock, 1, hit, dloc=(0, 0, 0.55), ease="in", frm=True)        # frame 1: the lock is already falling (climax in motion)
    A.shake(c, hit, 7, 0.03)
    for s in ob("spark"):
        A.pop(s, hit, 5)
    A.energy(one("chip_glow"), [(1, 6), (hit, 60), (hit + 8, 18), (n, 13)])


# ---------------------------------------------------------------- s01 HOOK
@anim("s01a")
def a01a(n):
    c, t = A.cam_rig()
    A.move(c, 1, n, dloc=(-0.12, 0.55, -0.25), ease="cubic_out")       # slam-in, readable from frame 1
    slam_lock(n, c)


@anim("s01b")
def a01b(n):
    c, t = A.cam_rig()
    A.move(c, 1, n, dloc=(0.0, -0.5, 0.35), ease="inout")              # pull back + rise to reveal the guards
    for g in (one("intel_key_bow"), one("amd_key_bow")):
        A.move(g, 1, 14, drot=(0, 0, 0.6), ease="back", frm=True)


# ---------------------------------------------------------------- s02
@anim("s02a")
def a02a(n):
    c, t = A.cam_rig()
    p = one("third"); A.move(p, 1, int(n * 0.45), dloc=(0.35, 0, 0), ease="out", frm=True)
    mc = one("minichip"); A.move(mc, 1, int(n * 0.45), dloc=(0.35, 0, 0), ease="out", frm=True)
    g = one("gate"); hit = int(n * 0.45)
    A.move(g, 1, hit, dloc=(0, 0, 0.7), ease="in", frm=True)            # the barrier slams down in front of them
    A.shake(c, hit, 5, 0.015)
    A.move(c, 1, n, dloc=(-0.08, 0.12, 0))


@anim("s02b")
def a02b(n):
    c, t = A.cam_rig()
    ch = one("c2"); A.move(ch, 1, 10, dloc=(0, 0, 0.25), drot=(0.6, 0.3, 0), ease="back", frm=True)   # snaps together in a second
    cg = one("cog"); A.move(cg, 1, n, drot=(0, 0, 1.2), ease="inout")
    A.move(c, 1, n, dloc=(0.15, 0.2, 0))


# ---------------------------------------------------------------- s03
@anim("s03a")
def a03a(n):
    c, t = A.cam_rig()
    A.move(c, 1, n, dloc=(-0.05, 0.4, -0.05), ease="inout")
    A.energy(one("lamp"), [(1, 60), (6, 220), (n, 220)])


@anim("s03b")
def a03b(n):
    c, t = A.cam_rig()
    leaf = one("dw_leaf"); A.move(leaf, 1, n, drot=(0, 0, 0.5), ease="out", frm=True)   # door cracks open
    A.energy(one("dw_spill"), [(1, 20), (n, 320)])
    A.move(c, 1, n, dloc=(0, 0.55, 0.0), ease="inout")


# ---------------------------------------------------------------- s04
@anim("s04a")
def a04a(n):
    c, t = A.cam_rig()
    for i, g in enumerate(ob("gly")):
        A.move(g, 1 + i * 3, 12 + i * 3, dloc=(0, 0, -0.25), dscale=(-0.9, -0.9, -0.9), ease="out", frm=True)   # words float up out of the chip
    A.orbit([c], (0, 0, 0.4), 1, n, 0.35)


@anim("s04b")
def a04b(n):
    c, t = A.cam_rig()
    A.move(c, 1, n, dloc=(0, 1.1, 0.05), ease="inout")
    A.emit("banner", [(1, 0.4), (12, 2.4)])


# ---------------------------------------------------------------- s05
@anim("s05a")
def a05a(n):
    c, t = A.cam_rig()
    r = one("robot"); A.move(r, 4, 16, drot=(0, 0.25, 0), ease="back")      # confused tilt
    A.move(c, 1, n, dloc=(0, 0.25, 0))


# ---------------------------------------------------------------- s06
@anim("s06a")
def a06a(n):
    c, t = A.cam_rig()
    pc = one("pchip"); A.move(pc, 1, 14, dloc=(0, 0, -0.3), ease="out", frm=True)   # rises onto the podium
    A.move(c, 1, n, dloc=(0, 0.3, 0.1))


@anim("s06b")
def a06b(n):
    c, t = A.cam_rig()
    for i, p in enumerate(ob("pp")):
        f0 = 1 + (i * 37) % max(2, int(n * 0.6))
        A.move(p, f0, f0 + 12, dloc=(0, 0, 1.4), drot=(1.2, 0.6, 0.8), ease="out", frm=True)   # papers rain into a pile
    st = one("I_rubber_stamp"); hit = int(n * 0.7)
    A.move(st, 1, hit, dloc=(0, 0, 0.6), ease="in", frm=True); A.shake(c, hit, 5, 0.02)
    A.move(c, 1, n, dloc=(0.2, -0.4, 0.3), ease="inout")


# ---------------------------------------------------------------- s07
@anim("s07a")
def a07a(n):
    c, t = A.cam_rig()
    A.emit("crt", [(1, 0.0), (5, 2.6), (8, 1.6), (12, 2.0)])           # CRT boots
    A.move(c, 1, n, dloc=(0, 0.3, -0.03), ease="inout")


@anim("s07b")
def a07b(n):
    c, t = A.cam_rig()
    for part in ob("handoff"):
        A.move(part, 1, int(n * 0.6), dloc=(-0.22, 0, 0.05), ease="inout", frm=True)   # key passes from Intel to AMD
    A.move(one("deal"), 1, 12, dscale=(-0.9, -0.9, -0.9), ease="back", frm=True)
    A.move(c, 1, n, dloc=(0, 0.15, 0))


# ---------------------------------------------------------------- s08
@anim("s08a")
def a08a(n):
    c, t = A.cam_rig()
    gv = one("I_judge_gavel"); hit = 10
    A.move(gv, 1, hit, dloc=(0, 0, 0.5), drot=(0, -0.5, 0), ease="in", frm=True)
    A.shake(c, hit, 7, 0.035)
    for ch in ob("cL") + ob("cR"):
        if ch.type == "EMPTY":
            A.move(ch, hit, hit + 5, dloc=(0, 0, 0.08), ease="out"); A.move(ch, hit + 5, hit + 10, dloc=(0, 0, -0.08), ease="in")
    for s in ob("spark"):
        A.pop(s, hit, 5)
    A.move(c, 1, n, dloc=(0, 0.2, -0.1))


@anim("s08b")
def a08b(n):
    c, t = A.cam_rig()
    for i, b in enumerate(ob("bill")):
        A.move(b, 1 + i // 2, 14 + i // 2, dloc=(-1.0 - i * 0.03, 0, -0.2), drot=(2, 1, 3), ease="out", frm=True)   # bills blast out of the cannon
    A.shake(one("I_money_cannon"), 1, 6, 0.02)
    A.move(c, 1, n, dloc=(0.2, 0.15, 0))


@anim("s08c")
def a08c(n):
    c, t = A.cam_rig()
    A.move(c, 1, n, dloc=(0.0, 0.08, -0.12), ease="inout")
    A.energy(one("ember"), [(1, 0), (int(n * 0.5), 5), (n, 45)])


# ---------------------------------------------------------------- s09
@anim("s09a")
def a09a(n):
    c, t = A.cam_rig()
    A.move(c, 1, n, dloc=(0, 0.3, -0.15), ease="inout")
    A.energy(one("red"), [(1, 60), (10, 240), (n, 160)])


@anim("s09b")
def a09b(n):
    c, t = A.cam_rig()
    cf = one("I_handcuffs"); hit = 9
    A.move(cf, 1, hit, dloc=(0, 0, 0.5), dscale=(0.3, 0.3, 0.3), ease="in", frm=True)   # cuffs snap down
    A.shake(c, hit, 5, 0.02)
    for nm, d in (("intelchip", -1), ("amdchip", 1)):                                   # tug against each other
        o = [x for x in ob(nm) if x.type == "EMPTY"][0]
        A.move(o, hit + 4, hit + 14, dloc=(0.05 * d, 0, 0), ease="sine"); A.move(o, hit + 14, hit + 24, dloc=(-0.05 * d, 0, 0), ease="sine")
    A.orbit([c], (0, 0, 0.1), 1, n, -0.4)


# ---------------------------------------------------------------- s10
@anim("s10a")
def a10a(n):
    c, t = A.cam_rig()
    lp = one("I_silver_laptop"); A.move(lp, 1, n, dloc=(0.2, 0.9, 0), ease="in")       # glides through the secret door
    A.move(c, 1, n, dloc=(0.4, 0.4, 0), ease="inout")


@anim("s10b")
def a10b(n):
    c, t = A.cam_rig()
    for i, p in enumerate(ob("pg")):
        A.move(p, 1 + i, 12 + i, dloc=(-0.3, 0, -0.15), dscale=(-0.8, -0.8, -0.8), ease="out", frm=True)   # pages fly out translated
    A.move(c, 1, n, dloc=(0, 0.25, 0))


# ---------------------------------------------------------------- s11
@anim("s11a")
def a11a(n):
    c, t = A.cam_rig()
    lp = one("I_gaming_laptop"); A.move(lp, 1, n, dloc=(0, 0.85, 0), ease="in")
    A.energy(one("dw_spill"), [(1, 260), (n, 600)])


# ---------------------------------------------------------------- s12
@anim("s12a")
def a12a(n):
    c, t = A.cam_rig()
    A.move(c, 1, n, dloc=(0, -0.5, 0.6), ease="inout")


@anim("s12b")
def a12b(n):
    # ends exactly on s01a's frame-1 camera (seamless loop): ease out of a closer framing into the hook framing
    c, t = A.cam_rig()
    A.move(c, 1, n, dloc=(-0.12, 0.55, -0.25), ease="cubic_out", frm=True)


# ---------------------------------------------------------------- run
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    res = 360 if "--preview" in argv else 1080
    if "--res" in argv:
        res = int(argv[argv.index("--res") + 1])
    ids = [a for a in argv if a.startswith("s") and a[1:3].isdigit()]
    win = windows()
    ids = ids or list(win)
    K.ANIM = True
    for sid in ids:
        t0 = time.time()
        try:
            a, n = win[sid]
            K.setup((res, res * 16 // 9), SAMPLES)
            sc = bpy.context.scene
            sc.eevee.volumetric_samples = 8; sc.eevee.volumetric_tile_size = "16"; sc.eevee.use_volumetric_lights = False   # 2026-12-01: ~3x faster (s07a measured 30 s/frame with lit fog)   # 2026-11-30: ~2x faster fog on HD 4400
            sc.eevee.bokeh_max_size = 40.0   # DOF blur cap (HD 4400)
            S.SHOTS[sid]()
            A.begin(n)
            ANIM.get(sid, a_hold)(n)
            out = os.path.join(REN, sid)
            if "--preview" in argv:
                out = os.path.join(VID, "production", "renders_preview", sid)
                sc.frame_step = 3; sc.eevee.taa_render_samples = 4
                sc.eevee.use_volumetric_lights = False
            A.render(out)
            print(f"DONE {sid} {n}f {time.time() - t0:.0f}s", flush=True)
        except Exception:
            print(f"FAIL {sid} " + traceback.format_exc(), flush=True)


if __name__ == "__main__":
    main()
