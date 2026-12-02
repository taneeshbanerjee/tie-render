r"""Storyboard stills for video #03: one Blender 3.6 EEVEE still per storybook shot (raw 3D, no 2D overlays).

  blender.exe -b --python production/blender/stills.py -- [s01a s03b ...]     (no ids = all shots)
Output: storyboard/stills/raw/<sid>.png (720x1280). 2D overlays + captions + grade: production/stills_overlay.py / post.py.
World: a giant laptop motherboard ("board city"). Hero = the Tripo cpu_chip; padlock, guards, door, library, court.
Orientation (probe 2026-11-30, camera on -Y): giant_padlock + vintage_pc_1981 face +X -> rot z -90; silver_laptop faces -Y.
"""
import math, os, random, sys
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
VID = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.path.join(VID, "..", ".."))
sys.path.append(os.path.join(ROOT, "tools"))
import scene_kit as K  # noqa: E402

K.MODELS = os.path.join(VID, "models"); K.SCREENS = os.path.join(VID, "visuals", "screens")
OUT = os.path.join(VID, "storyboard", "stills", "raw")
PERSON = os.path.join(VID, "models", "tiny_person_rigged.glb")
RES = (720, 1280)
SHOTS = {}
Y, C, R, G = K.YELLOW, K.CYAN, K.RED, K.GREEN
BLUE = (0.15, 0.45, 1.0)


def shot(sid):
    def deco(f):
        SHOTS[sid] = f; return f
    return deco


def scr(name):
    return os.path.join(K.SCREENS, name + ".png")


# ---------------------------------------------------------------- world + props
def board(sky=(0.02, 0.03, 0.06), haze=0.02, warm=1.0):
    K.world(sky, (0.004, 0.006, 0.01), 1.0, haze=haze)
    K.plane((9, 9), (0, 0, 0), (0, 0, 0), K.img_mat("pcb", scr("motherboard"), 0.12, rough=0.45), name="pcb")
    K.light("SUN", (3, -4, 6), (0, 0, 0), 2.2 * warm, (1.0, 0.92, 0.8), 2, name="sun")
    K.light("AREA", (-2.5, 2.5, 2.0), (0, 0, 0.3), 700, C, 3, name="rimC")


def chip(loc=(0, 0, 0), size=0.9, glow=True, label="chip", rot=0):
    e = K.put("cpu_chip", loc, size=size, rot=(0, 0, rot), label=label)
    if glow:
        K.light("POINT", (loc[0], loc[1] - size * 0.4, loc[2] + 0.5), energy=14 * size, color=(1.0, 0.85, 0.5), size=0.4, name=label + "_glow")
        ring = K.mat(label + "_ring", C, emit=4)
        K.box((size * 1.02, size * 1.02, 0.004), (loc[0], loc[1], loc[2] + 0.002), material=ring, name=label + "_halo")
    return e


def padlock(loc=(0, -0.2, 0), h=0.9, label="lock"):
    return K.put("giant_padlock", loc, height=h, rot=(0, 0, -90), label=label)


def key(loc, rot=(0, 0, 0), s=0.25, name="key"):
    gold = K.mat("gold", (1.0, 0.72, 0.25), metal=1.0, rough=0.25)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.18 * s / 0.25 * 0.5, minor_radius=0.03 * s / 0.25, location=loc, rotation=[math.radians(a) for a in rot])
    t = bpy.context.active_object; t.data.materials.append(gold); t.name = name + "_bow"
    d = Vector((0, 0, -1)); d.rotate(t.rotation_euler)
    K.cyl(0.025 * s / 0.25, 0.55 * s / 0.25, tuple(Vector(loc) + d * 0.36 * s / 0.25), rot, gold, name=name + "_shaft")
    return t


def posed(kind, tag="p"):
    motions = {"phone": (lambda RA, a: RA.look_phone(a, 1, 30), 10), "cheer": (lambda RA, a: RA.cheer(a, 1, 30), 9),
               "shrug": (lambda RA, a: RA.shrug(a, 1, 30), 14), "idle": (lambda RA, a: RA.idle(a, 1, 48), 1),
               "walk": (lambda RA, a: RA.walk(a, 1, 49), 7)}
    m, fr = motions[kind]
    return K.posed_mesh(PERSON, tag + kind, m, fr)


def guard(x, y, team_col, heading=-90, h=0.32, kind="idle", with_key=True, name="g"):
    K.person(posed(kind), (x, y, 0), heading, h, name=name)
    K.cyl(0.09, 0.006, (x, y, 0.003), (0, 0, 0), K.mat(name + "_team", team_col, emit=5), name=name + "_disc")
    if with_key:
        key((x + 0.07, y - 0.03, h * 0.62), (0, 25, 0), 0.16, name=name + "_key")


def door_wall(x=0, y=1.6, w=3.2, h=1.6, open_=0.6, name="dw"):
    wall = K.mat("wall", K.lin("#1C2233"), rough=0.8)
    K.box((w, 0.25, h), (x, y, h / 2), material=wall, bevel=0.01, name=name + "_wall")
    K.plane((0.36, 0.72), (x, y - 0.13, 0.36), (90, 0, 0), K.img_mat("doorlight", scr("door_light"), 6.0), name=name + "_door")
    K.box((0.04, 0.32, 0.76), (x - 0.2 - 0.12 * open_, y - 0.25 - 0.1 * open_, 0.38), (0, 0, -40 * open_), material=K.mat("doorleaf", K.lin("#2A3248"), rough=0.6), name=name + "_leaf")
    K.light("SPOT", (x, y - 0.05, 0.45), (x, y - 2.0, 0.0), 120, (1.0, 0.8, 0.5), 0.3, spot=70, name=name + "_spill")


def papers(n=60, center=(0, 0), r=1.2, h=0.6, seed=3, name="pp"):
    rnd = random.Random(seed); m = K.img_mat("patent", scr("patent_paper"), 0.25, rough=0.7, clip=False)
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi); d = r * math.sqrt(rnd.random())
        z = max(0.01, h * (1 - d / r) * rnd.uniform(0.3, 1.0))
        K.plane((0.17, 0.22), (center[0] + d * math.cos(a), center[1] + d * math.sin(a), z),
                (rnd.uniform(-30, 30), rnd.uniform(-30, 30), rnd.uniform(0, 360)), m, name=f"{name}{i}")


def library(rows=2, depth=4, seed=4):
    rnd = random.Random(seed); wood = K.mat("shelf", K.lin("#5A3A22"), rough=0.6)
    spines = ["spine_games", "spine_browser", "spine_photo", "spine_office", "spine_music", "spine_chat"]
    for side in (-1, 1):
        x = side * 0.55
        for k in range(depth):
            y = k * 0.9
            K.box((0.32, 0.86, 1.9), (x + side * 0.1, y, 0.95), material=wood, name=f"shelf{side}{k}")
            for lvl in range(4):
                z = 0.12 + lvl * 0.46
                for b in range(6):
                    sp = rnd.choice(spines)
                    K.plane((0.07, 0.3), (x - side * 0.07, y - 0.36 + b * 0.14, z + 0.15), (90, 0, 90 if side < 0 else -90),
                            K.img_mat("sp_" + sp, scr(sp), 0.5, rough=0.6), name=f"sp{side}{k}{lvl}{b}")
    K.plane((1.0, 0.22), (0, 1.2, 1.95), (90, 0, 0), K.img_mat("banner", scr("banner_x86"), 2.2), name="banner")


def robot(face="robot_qqq", loc=(0, 0, 0), height=0.6, rot=0, emit=2.2, label="robot"):
    """#02 rule: baby_robot faces +X, visor front x~0.262, z~0.19 (model units)."""
    e = K.put("baby_robot", loc, height=height, rot=(0, 0, -90 + rot), label=label)
    col, d, mn, mx = K._LIB["baby_robot"]; off = Vector(col.instance_offset)
    if face:
        from mathutils import Matrix
        n = Vector((1, 0, 0)); v = Vector((0, 0, 1)); u = v.cross(n)
        p = K.plane((0.36, 0.27), (0, 0, 0), (0, 0, 0), K.img_mat("face_" + face + label, scr(face), emit), name=label + "_face")
        p.matrix_world = Matrix.Translation(Vector((0.262, 0, 0.19)) - off) @ Matrix((u, v, n)).transposed().to_4x4()
        p.scale = (0.36, 0.27, 1); p.parent = e
    return e


def glyphs(center, z0=0.3, seed=2):
    rnd = random.Random(seed)
    for i, w in enumerate(("MOV", "ADD", "JMP", "CMP", "PUSH", "CALL")):
        K.text3d(w, (center[0] + rnd.uniform(-0.2, 0.2), center[1] + rnd.uniform(-0.15, 0.15), z0 + i * 0.16), 0.09,
                 color=C, emit=6, extrude=0.01, rot=(80, 0, rnd.uniform(-15, 15)), name=f"gly{i}")


# ---------------------------------------------------------------- s01 HOOK
def hook_scene():
    board()
    chip((0, 0, 0), 0.9)
    padlock((0, -0.05, 0.12), 0.95)
    K.sparks((0, -0.1, 0.55), 50, 0.55, color=Y)


@shot("s01a")
def s01a():
    hook_scene()
    c = K.cam((0.55, -2.0, 1.35), (0, 0, 0.45), lens=34, dof=(0, -0.1, 0.5), fstop=3.5)
    K.blur(c, (-0.05, 0.12, -0.04), shutter=0.5)


@shot("s01b")
def s01b():
    board()
    chip((0, 0, 0), 0.9); padlock((0, -0.05, 0.12), 0.95)
    guard(-0.62, -0.35, BLUE, heading=-60, name="intel")
    guard(0.62, -0.35, R, heading=-120, name="amd")
    K.cam((0.0, -2.5, 1.15), (0, 0, 0.35), lens=30)


# ---------------------------------------------------------------- s02 CONTRARIAN
@shot("s02a")
def s02a():
    board()
    chip((0, 1.0, 0), 0.9); padlock((0, 0.95, 0.12), 0.95)
    K.put("gate_barrier", (-0.15, -0.2, 0), height=0.55, rot=(0, 0, 0), label="gate")
    K.person(posed("walk"), (0.75, -0.25, 0), 180, 0.32, name="third")
    chip((0.62, -0.25, 0.18), 0.16, glow=False, label="minichip", rot=20)
    K.cam((1.6, -1.9, 0.5), (0.2, -0.1, 0.3), lens=34, dof=(0.6, -0.25, 0.25), fstop=3.2)


@shot("s02b")
def s02b():
    K.world((0.015, 0.02, 0.045), (0.002, 0.003, 0.008), 1.0)
    K.floor((0.006, 0.007, 0.014), rough=0.2)
    chip((-0.15, 0, 0.0), 0.5, label="c2")
    K.cog((0.38, 0.05, 0), 0.42, rot=(0, -12, -20))
    K.studio((0, 0, 0.3), 0.8)
    K.cam((0.1, -1.6, 0.6), (0.05, 0, 0.22), lens=40)


# ---------------------------------------------------------------- s03 NAME IT + TEASE
@shot("s03a")
def s03a():
    K.world((0.03, 0.025, 0.02), (0.006, 0.005, 0.004), 1.0, haze=0.05, haze_col=(1.0, 0.85, 0.6))
    K.floor(K.lin("#3A2A20"), rough=0.4, name="desk")
    K.put("vintage_pc_1981", (0, 0.1, 0), size=0.9, rot=(0, 0, -90))
    K.put("typewriter", (-0.75, 0.25, 0), size=0.45, rot=(0, 0, 20))
    K.light("SPOT", (0.5, -0.6, 1.4), (0, 0.1, 0.3), 220, (1.0, 0.78, 0.5), 0.2, spot=45, name="lamp")
    K.cam((0.25, -1.9, 0.75), (0, 0.1, 0.42), lens=36, dof=(0, 0, 0.45), fstop=2.8)


@shot("s03b")
def s03b():
    board(sky=(0.01, 0.012, 0.025), haze=0.05)
    door_wall(0, 0.6, open_=0.5)
    K.cam((0.0, -2.2, 0.55), (0, 0.6, 0.4), lens=34)


# ---------------------------------------------------------------- s04 LANGUAGE
@shot("s04a")
def s04a():
    K.world((0.01, 0.015, 0.035), (0.002, 0.003, 0.006), 1.0, haze=0.02)
    K.plane((4, 4), (0, 0, 0), (0, 0, 0), K.img_mat("pcb", scr("motherboard"), 0.12, rough=0.45), name="pcb")
    chip((0, 0, 0), 0.7)
    glyphs((0, 0.05), 0.25)
    K.light("AREA", (0, -1, 1.5), (0, 0, 0.3), 200, (1, 0.9, 0.8), 1, name="key")
    K.cam((0.3, -1.4, 0.55), (0, 0, 0.45), lens=40, dof=(0, -0.05, 0.4), fstop=2.4)


@shot("s04b")
def s04b():
    K.world((0.02, 0.015, 0.01), (0.004, 0.003, 0.002), 1.0, haze=0.008, haze_col=(1.0, 0.85, 0.6))
    K.floor(K.lin("#2A1E16"), rough=0.5)
    library()
    K.light("AREA", (0, -1, 2.6), (0, 1.5, 0.8), 260, (1.0, 0.85, 0.65), 2, name="warm")
    K.light("AREA", (0, 4, 1.5), (0, 1, 1), 300, C, 1.5, name="back")
    K.cam((0.0, -1.6, 1.0), (0, 1.6, 1.2), lens=28)


# ---------------------------------------------------------------- s05 STAKES
@shot("s05a")
def s05a():
    K.world((0.03, 0.025, 0.02), (0.006, 0.005, 0.004), 1.0)
    K.floor(K.lin("#2A1E16"), rough=0.5)
    robot("robot_qqq", (0, 0, 0), 0.5, rot=10)
    K.put("book_stack", (0.32, -0.05, 0), height=0.22, rot=(0, 0, 30))
    K.studio((0, 0, 0.3), 0.8, key=(1.0, 0.85, 0.65))
    K.cam((0.15, -1.3, 0.45), (0.08, 0, 0.3), lens=40)


# ---------------------------------------------------------------- s06 OWNER
@shot("s06a")
def s06a():
    board(sky=(0.01, 0.012, 0.025), haze=0.04)
    K.put("podium", (0, 0, 0), height=0.45)
    chip((0, 0, 0.45), 0.42, label="pchip")
    K.light("SPOT", (0, -0.6, 2.4), (0, 0, 0.45), 900, (1, 0.95, 0.85), 0.3, spot=30, name="spot")
    K.cam((0.0, -1.8, 1.05), (0, 0, 0.55), lens=32)


@shot("s06b")
def s06b():
    board(sky=(0.01, 0.012, 0.025), haze=0.03)
    K.put("podium", (0, 0, 0), height=0.45)
    chip((0, 0, 0.45), 0.42, label="pchip")
    papers(140, (0, 0), 1.3, 0.55)
    K.put("rubber_stamp", (0.45, -0.35, 0.35), height=0.35, rot=(0, 0, 25))
    K.cam((0.6, -2.6, 1.6), (0, 0, 0.35), lens=30)


# ---------------------------------------------------------------- s07 WHY AMD
@shot("s07a")
def s07a():
    K.world((0.03, 0.025, 0.02), (0.006, 0.005, 0.004), 1.0, haze=0.03, haze_col=(1.0, 0.85, 0.6))
    K.floor(K.lin("#3A2A20"), rough=0.4, name="desk")
    pc = K.put("vintage_pc_1981", (0, 0.1, 0), size=0.9, rot=(0, 0, -90))
    K.plane((0.27, 0.2), (-0.035, -0.06, 0.66), (84, 0, 0), K.img_mat("crt", scr("pc_boot"), 2.0), name="crt")
    K.light("SPOT", (0.5, -0.6, 1.4), (0, 0.1, 0.3), 200, (1.0, 0.78, 0.5), 0.2, spot=45, name="lamp")
    K.light("POINT", (0, -0.4, 0.6), energy=8, color=G, size=0.2, name="crtglow")
    K.cam((0.12, -1.5, 0.72), (0, 0.05, 0.55), lens=40, dof=(0, -0.05, 0.6), fstop=2.8)


@shot("s07b")
def s07b():
    board()
    guard(-0.32, 0, BLUE, heading=0, name="intel")
    guard(0.32, 0, R, heading=180, with_key=False, name="amd")
    key((0.0, -0.02, 0.24), (0, 70, 0), 0.18, name="handoff")
    K.plane((0.2, 0.27), (0, 0.15, 0.42), (80, 0, 0), K.img_mat("deal", scr("contract_plain"), 0.9, clip=False), name="deal")
    K.cam((0.1, -1.75, 0.6), (0, 0, 0.25), lens=38)


# ---------------------------------------------------------------- s08 TRAP
@shot("s08a")
def s08a():
    board()
    K.put("judge_gavel", (0, 0, 0), size=0.9, rot=(0, 0, 20))
    chip((-0.8, -0.2, 0.05), 0.3, label="cL"); chip((0.85, -0.1, 0.05), 0.3, label="cR")
    guard(-0.9, -0.55, BLUE, heading=-60, name="intel"); guard(0.95, -0.5, R, heading=-120, name="amd")
    K.cam((0.15, -1.7, 0.85), (0, 0, 0.2), lens=32)
    K.sparks((0, 0, 0.25), 25, 0.4, color=(1, 0.8, 0.5))


@shot("s08b")
def s08b():
    board()
    K.put("money_cannon", (-0.6, 0, 0), size=0.8, rot=(0, 0, 0))
    rnd = random.Random(8)
    for i in range(26):
        K.put("money_bundle", (-0.1 + i * 0.05 + rnd.uniform(-0.1, 0.1), rnd.uniform(-0.2, 0.2), 0.3 + rnd.uniform(-0.15, 0.35)), size=0.12,
              rot=(rnd.uniform(0, 360), rnd.uniform(0, 360), rnd.uniform(0, 360)), label=f"bill{i}")
    guard(0.75, 0.05, R, heading=180, kind="cheer", with_key=False, name="amd")
    K.cam((0.3, -2.3, 0.7), (0.2, 0, 0.35), lens=30)


@shot("s08c")
def s08c():
    K.world((0.03, 0.025, 0.02), (0.006, 0.005, 0.004), 1.0)
    K.floor(K.lin("#2A1E16"), rough=0.5)
    K.plane((0.6, 0.8), (0, 0, 0.002), (0, 0, 8), K.img_mat("contract", scr("contract"), 0.35, rough=0.7, clip=False), name="contract")
    K.light("AREA", (0.3, -0.5, 1.2), (0, 0, 0), 120, (1.0, 0.85, 0.7), 0.8, name="key")
    K.light("POINT", (0.3, 0.38, 0.05), energy=15, color=(1.0, 0.4, 0.1), size=0.1, name="ember")
    K.cam((0.0, -0.45, 0.6), (0.0, 0.03, 0.0), lens=42, dof=(0, 0.0, 0), fstop=2.2)


# ---------------------------------------------------------------- s09 HANDCUFFS
@shot("s09a")
def s09a():
    board(haze=0.004)
    chip((-0.45, 0, 0), 0.6, label="intelchip"); chip((0.45, 0, 0), 0.6, label="amdchip")
    K.light("AREA", (-1.2, -0.6, 1.0), (-0.45, 0, 0.1), 110, BLUE, 1, name="blue")
    K.light("AREA", (1.2, -0.6, 1.0), (0.45, 0, 0.1), 110, R, 1, name="red")
    K.cam((0.0, -1.9, 1.2), (0, 0, 0.1), lens=36)


@shot("s09b")
def s09b():
    board(haze=0.004)
    chip((-0.45, 0, 0), 0.6, label="intelchip"); chip((0.45, 0, 0), 0.6, label="amdchip")
    K.put("handcuffs", (0, -0.05, 0.1), size=1.0, rot=(0, 0, 0))
    K.light("AREA", (-1.2, -0.6, 1.0), (-0.45, 0, 0.1), 110, BLUE, 1, name="blue")
    K.light("AREA", (1.2, -0.6, 1.0), (0.45, 0, 0.1), 110, R, 1, name="red")
    K.cam((0.7, -1.4, 0.8), (0, 0, 0.12), lens=36, dof=(0, -0.05, 0.12), fstop=3.0)


# ---------------------------------------------------------------- s10 EXIT
@shot("s10a")
def s10a():
    board(sky=(0.01, 0.012, 0.025), haze=0.006)
    door_wall(0.5, 1.2, open_=1.0)
    chip((-1.0, 0.3, 0), 0.7); padlock((-1.0, 0.25, 0.1), 0.75)
    K.put("silver_laptop", (0.3, 0.25, 0), size=0.7, rot=(0, 0, 20))
    K.light("AREA", (-0.3, -1.0, 1.0), (0.3, 0.25, 0.2), 45, (1, 0.95, 0.9), 1, name="lapkey")
    K.cam((-0.4, -1.9, 0.6), (0.3, 0.6, 0.35), lens=30)


@shot("s10b")
def s10b():
    K.world((0.05, 0.04, 0.03), (0.008, 0.006, 0.005), 1.0, haze=0.03, haze_col=(1, 0.85, 0.6))
    K.floor(K.lin("#2A2018"), rough=0.4)
    robot("robot_happy", (0, 0, 0), 0.55)
    K.put("book_stack", (-0.4, 0.05, 0), height=0.25, rot=(0, 0, -20))
    rnd = random.Random(5); pg = K.mat("glowpage", (1, 0.95, 0.8), emit=3)
    for i in range(18):
        K.plane((0.07, 0.09), (0.3 + i * 0.03 + rnd.uniform(-0.05, 0.05), rnd.uniform(-0.1, 0.1), 0.2 + i * 0.03), (rnd.uniform(0, 60), rnd.uniform(-40, 40), rnd.uniform(0, 360)), pg, name=f"pg{i}")
    K.studio((0, 0, 0.3), 0.8, key=(1.0, 0.85, 0.65))
    K.cam((0.0, -1.5, 0.5), (0, 0, 0.32), lens=38)


# ---------------------------------------------------------------- s11 COPYCATS
@shot("s11a")
def s11a():
    board(sky=(0.01, 0.012, 0.025), haze=0.006)
    door_wall(0.0, 1.2, open_=1.0)
    K.put("gaming_laptop", (0.0, 0.3, 0), size=0.6, rot=(0, 0, 90))
    K.light("AREA", (0.6, -1.0, 1.0), (0, 0.3, 0.2), 45, (1, 0.95, 0.9), 1, name="lapkey")
    K.cam((0.6, -1.8, 0.55), (0, 0.6, 0.35), lens=30)


# ---------------------------------------------------------------- s12 PAYOFF + LOOP
@shot("s12a")
def s12a():
    board(sky=(0.12, 0.09, 0.07), haze=0.02, warm=1.3)
    chip((-0.9, 0, 0), 0.8); padlock((-0.9, -0.05, 0.11), 0.85)
    guard(-1.6, -0.3, BLUE, heading=-60, name="intel"); guard(-0.2, -0.3, R, heading=-120, name="amd")
    door_wall(1.2, 0.8, open_=1.0)
    K.put("silver_laptop", (1.2, 0.55, 0), size=0.35, rot=(0, 0, 0))
    K.cam((0.2, -4.2, 3.0), (0.1, 0.2, 0.2), lens=28)


@shot("s12b")
def s12b():
    s01a()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ids = argv or list(SHOTS)
    os.makedirs(OUT, exist_ok=True)
    import time, traceback
    for sid in ids:
        t = time.time()
        try:
            K.setup(RES, 32)
            SHOTS[sid]()
            K.render(os.path.join(OUT, sid + ".png"))
            print(f"DONE {sid} {time.time() - t:.0f}s", flush=True)
        except Exception:
            print(f"FAIL {sid} " + traceback.format_exc(), flush=True)


if __name__ == "__main__":
    main()
