r"""Premium EEVEE scene kit for Blender 3.6 LTS (Tripo models as-is + real lights, bloom, SSR, AO, DOF, volumetrics).

Used by the per-video shot scripts (storyboard stills and the full render):
  import sys; sys.path.append(r"<project>/tools"); import scene_kit as K
  K.MODELS = r".../Videos/<NN - Title>/models"; K.SCREENS = r".../visuals/screens"
  K.setup(res=(720, 1280), samples=32); K.world((0.02,0.03,0.08), (0.003,0.004,0.01))
  p = K.phone("android_home", loc=(0,0,0), height=1.0)      # Tripo smartphone + emissive screen
  K.put("podium", (0,0,0), height=0.4)                     # any Tripo GLB from MODELS, base at loc
  K.crowd([...]) / K.city(...) / K.text3d(...) / K.cam(...)

Conventions: Z up, the camera looks along +Y, so "front" = -Y. put()/phone() bases sit on loc.
Characters: heading in degrees, 0 = facing +X (Tripo rig default), -90 = facing the camera (-Y).
"""
import math, os, random
import bpy
import numpy as np
from mathutils import Vector, Matrix

MODELS = ""
SCREENS = ""
ANIM = False   # True for the full render: blur() becomes a no-op (real motion + motion blur instead)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
COG = os.path.join(ROOT, "assets", "mascot", "cog.glb")
FONT = "C:/Windows/Fonts/ariblk.ttf"
if not os.path.exists(FONT):   # cloud/Linux render (GitHub Actions): OFL Montserrat Black instead of Arial Black
    FONT = os.path.join(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")), "assets", "fonts", "Montserrat-Black.ttf")


def lin(hexs):
    """'#FFC000' -> linear RGB tuple."""
    h = hexs.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


YELLOW, CYAN, NAVY, RED, GREEN, WHITE = lin("#FFC000"), lin("#00B8FF"), lin("#0B1026"), lin("#FF3B30"), lin("#3DDC84"), (0.9, 0.9, 0.92)

_LIB = {}


# ---------------------------------------------------------------- scene / look
def setup(res=(720, 1280), samples=32, fps=30):
    _LIB.clear(); _POSED.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.fps = fps
    e = sc.eevee
    e.taa_render_samples = samples
    e.use_bloom = True; e.bloom_threshold = 1.0; e.bloom_intensity = 0.05; e.bloom_radius = 6.0
    e.use_ssr = True; e.ssr_quality = 0.5; e.ssr_thickness = 0.3
    e.use_gtao = True; e.gtao_distance = 0.5; e.gtao_factor = 1.2
    e.use_soft_shadows = True; e.shadow_cube_size = "1024"; e.shadow_cascade_size = "2048"
    e.use_volumetric_lights = True; e.volumetric_tile_size = "8"; e.volumetric_samples = 32
    sc.view_settings.view_transform = "Filmic"; sc.view_settings.look = "Medium High Contrast"
    sc.view_settings.exposure = 0.0
    sc.world = bpy.data.worlds.new("World"); sc.world.use_nodes = True
    return sc


def world(top=(0.02, 0.03, 0.08), bottom=(0.003, 0.004, 0.012), strength=1.0, haze=0.0, haze_col=(0.6, 0.7, 1.0)):
    """vertical gradient sky (also lights the scene a little). haze>0 adds a volumetric scatter for light shafts."""
    w = bpy.context.scene.world; nt = w.node_tree; N = nt.nodes; L = nt.links
    N.clear()
    out = N.new("ShaderNodeOutputWorld"); bg = N.new("ShaderNodeBackground"); bg.inputs[1].default_value = strength
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); ramp = N.new("ShaderNodeValToRGB")
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -0.3; mr.inputs["From Max"].default_value = 0.6
    ramp.color_ramp.elements[0].color = (*bottom, 1); ramp.color_ramp.elements[1].color = (*top, 1)
    L.new(tc.outputs["Generated"], sep.inputs[0]); L.new(sep.outputs[2], mr.inputs[0]); L.new(mr.outputs[0], ramp.inputs[0])
    L.new(ramp.outputs[0], bg.inputs[0]); L.new(bg.outputs[0], out.inputs["Surface"])
    if haze:
        v = N.new("ShaderNodeVolumeScatter"); v.inputs["Density"].default_value = haze; v.inputs["Color"].default_value = (*haze_col, 1)
        L.new(v.outputs[0], out.inputs["Volume"])


def light(kind="AREA", loc=(3, -3, 4), target=(0, 0, 0), energy=500, color=(1, 1, 1), size=2.0, spot=40, blend=0.3, shadow=True, name="L"):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if kind == "AREA":
        d.size = size
    elif kind == "SUN":
        d.angle = math.radians(size * 3)
    elif kind in ("POINT", "SPOT"):
        d.shadow_soft_size = size * 0.1
    if kind == "SPOT":
        d.spot_size = math.radians(spot); d.spot_blend = blend
    d.use_shadow = shadow
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if kind != "POINT":
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def studio(target=(0, 0, 0.5), scale=1.0, key=(1.0, 0.92, 0.82), rim=CYAN, key_e=600, rim_e=900, fill_e=120):
    """3-point premium light: warm key, cyan rim (brand), soft fill."""
    t = Vector(target)
    light("AREA", t + Vector((2.4, -3.0, 3.2)) * scale, t, key_e * scale * scale, key, 2.5 * scale, name="key")
    light("AREA", t + Vector((-2.6, 2.6, 2.4)) * scale, t, rim_e * scale * scale, rim, 1.5 * scale, name="rim")
    light("AREA", t + Vector((-3.0, -2.2, 0.8)) * scale, t, fill_e * scale * scale, (0.75, 0.82, 1.0), 4 * scale, shadow=False, name="fill")


def cam(loc, target, lens=35, dof=None, fstop=2.8, roll=0.0, name="cam"):
    c = bpy.data.cameras.new(name); c.lens = lens; c.clip_start = 0.01; c.clip_end = 500
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    o.rotation_euler = (q @ Matrix.Rotation(math.radians(roll), 4, "Z").to_quaternion()).to_euler()
    if dof is not None:
        c.dof.use_dof = True; c.dof.aperture_fstop = fstop
        c.dof.focus_distance = (Vector(dof) - Vector(loc)).length if not isinstance(dof, (int, float)) else dof
    o["target"] = list(target)
    if dof is not None and not isinstance(dof, (int, float)):
        o["dof_pt"] = list(dof)
    bpy.context.scene.camera = o
    return o


def blur(obj, delta_loc=(0, 0, 0), delta_rot=(0, 0, 0), shutter=0.8):
    """fake a fast move for a still: keyframe the object over one frame and enable motion blur."""
    if ANIM:
        return
    sc = bpy.context.scene; sc.frame_set(1)
    obj.keyframe_insert("location", frame=1); obj.keyframe_insert("rotation_euler", frame=1)
    obj.location = Vector(obj.location) + Vector(delta_loc)
    obj.rotation_euler = [a + math.radians(b) for a, b in zip(obj.rotation_euler, delta_rot)]
    obj.keyframe_insert("location", frame=2); obj.keyframe_insert("rotation_euler", frame=2)
    obj.location = Vector(obj.location) - Vector(delta_loc)
    obj.rotation_euler = [a - math.radians(b) for a, b in zip(obj.rotation_euler, delta_rot)]
    sc.eevee.use_motion_blur = True; sc.eevee.motion_blur_shutter = shutter; sc.eevee.motion_blur_steps = 4
    sc.eevee.motion_blur_position = "START"
    sc.frame_set(1)


# ---------------------------------------------------------------- materials
def mat(name, color=(0.8, 0.8, 0.8), metal=0.0, rough=0.5, emit=0.0, emit_col=None, alpha=1.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Specular"].default_value = spec
    if emit:
        b.inputs["Emission"].default_value = (*(emit_col or color), 1); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha; m.blend_method = "BLEND"; m.shadow_method = "NONE"
    return m


def img_mat(name, path, emit=1.6, rough=0.08, clip=True):
    """glossy glass screen: emissive image + black glossy base (SSR reflections on top)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    b.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Specular"].default_value = 0.3
    nt.links.new(tex.outputs["Color"], b.inputs["Emission"]); b.inputs["Emission Strength"].default_value = emit
    if clip:
        nt.links.new(tex.outputs["Alpha"], b.inputs["Alpha"]); m.blend_method = "CLIP"; m.shadow_method = "CLIP"
    return m


def link(o):
    bpy.context.scene.collection.objects.link(o); return o


def plane(size=(1, 1), loc=(0, 0, 0), rot=(0, 0, 0), material=None, name="plane"):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=[math.radians(a) for a in rot])
    o = bpy.context.active_object; o.name = name; o.scale = (size[0], size[1], 1)
    if material:
        o.data.materials.append(material)
    return o


def box(size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), material=None, bevel=0.0, name="box"):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=[math.radians(a) for a in rot])
    o = bpy.context.active_object; o.name = name; o.scale = size
    if bevel:
        m = o.modifiers.new("bev", "BEVEL"); m.width = bevel; m.segments = 3; m.use_clamp_overlap = True
        bpy.ops.object.transform_apply(scale=True)
    if material:
        o.data.materials.append(material)
    return o


def cyl(r=0.5, h=1.0, loc=(0, 0, 0), rot=(0, 0, 0), material=None, verts=48, name="cyl"):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=loc, rotation=[math.radians(a) for a in rot])
    o = bpy.context.active_object; o.name = name
    bpy.ops.object.shade_smooth()
    if material:
        o.data.materials.append(material)
    return o


def floor(color=(0.02, 0.025, 0.05), size=60, rough=0.25, loc=(0, 0, 0), name="floor"):
    """glossy studio floor (SSR picks up reflections)."""
    return plane((size, size), loc, material=mat(name, color, rough=rough, spec=0.6), name=name)


# ---------------------------------------------------------------- Tripo model library
def _bounds(objs):
    """exact world bounds from the vertices (bound_box corners inflate once a model is rotated)."""
    bpy.context.view_layer.update()
    mins, maxs = [], []
    for o in objs:
        if o.type != "MESH" or not len(o.data.vertices):
            continue
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3); M = np.array(o.matrix_world)
        w = co @ M[:3, :3].T + M[:3, 3]
        mins.append(w.min(0)); maxs.append(w.max(0))
    return Vector(np.min(mins, 0)), Vector(np.max(maxs, 0))


def _pca_matrix(objs, sign_hint=Vector((1, 0, 0))):
    """rotation that maps the object's longest axis to Z and its thinnest axis (screen normal) to -Y."""
    vs = []
    for o in objs:
        if o.type == "MESH":
            M = o.matrix_world
            vs += [tuple(M @ v.co) for v in o.data.vertices]
    a = np.array(vs); a -= a.mean(0)
    w, v = np.linalg.eigh(np.cov(a.T))
    n, L = Vector(v[:, 0]), Vector(v[:, 2])
    if n.dot(sign_hint) < 0:
        n = -n
    if L.z < 0:
        L = -L
    W = L.cross(n)
    B = Matrix((W, n, L)).transposed()  # columns W, n, L
    A = Matrix(((1, 0, 0), (0, -1, 0), (0, 0, 1)))  # W->X, n->-Y, L->Z
    return (A @ B.transposed()).to_4x4()


def lib(name, path=None, fix=None, pca=False):
    """import a GLB once into a hidden collection; returns (collection, dims). Base centre = instance origin."""
    if name in _LIB:
        return _LIB[name]
    path = path or os.path.join(MODELS, name + ".glb")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    col = bpy.data.collections.new("LIB_" + name)
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    roots = [o for o in new if o.parent is None]
    R = Matrix.Identity(4)
    if pca:
        R = _pca_matrix(new)
    if fix:
        R = Matrix.Rotation(math.radians(fix[0]), 4, "X") @ Matrix.Rotation(math.radians(fix[1]), 4, "Y") @ Matrix.Rotation(math.radians(fix[2]), 4, "Z") @ R
    for r in roots:
        r.matrix_world = R @ r.matrix_world
    # temporarily link to measure
    bpy.context.scene.collection.children.link(col)
    mn, mx = _bounds(new)
    bpy.context.scene.collection.children.unlink(col)
    col.instance_offset = ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)
    _LIB[name] = (col, mx - mn, mn, mx)
    return _LIB[name]


def put(name, loc=(0, 0, 0), height=None, size=None, rot=(0, 0, 0), path=None, fix=None, pca=False, label=None):
    """place an instance of a Tripo model. height = target Z size, size = target largest dimension."""
    col, dims, mn, mx = lib(name, path, fix, pca)
    e = bpy.data.objects.new(label or ("I_" + name), None)
    e.instance_type = "COLLECTION"; e.instance_collection = col
    s = (height / dims.z) if height else (size / max(dims)) if size else 1.0
    e.scale = (s, s, s); e.location = loc; e.rotation_euler = [math.radians(a) for a in rot]
    link(e)
    return e


def dims(name, height=None):
    col, d, mn, mx = _LIB[name]
    s = height / d.z if height else 1
    return d * s


def phone(screen=None, loc=(0, 0, 0), height=1.0, rot=(0, 0, 0), emit=1.6, model="smartphone", label="phone"):
    """the Tripo smartphone standing upright, screen facing -Y, with a glossy emissive screen image."""
    e = put(model, loc, height=height, rot=rot, pca=True, label=label)
    if screen:
        col, d, mn, mx = _LIB[model]
        off = col.instance_offset
        sw, sh = d.x * 0.84, d.z * 0.92
        p = plane((sw, sh), (0, mn.y - off.y - 0.004, d.z * 0.5), (90, 0, 0),
                  img_mat("scr_" + screen, os.path.join(SCREENS, screen + ".png"), emit), name=label + "_screen")
        p.parent = e
    return e


# ---------------------------------------------------------------- characters (Tripo rigs, posed with rig_anim)
_POSED = {}


def posed_mesh(rig_path, key, motion, frame):
    """import a Tripo rig, run a rig_anim motion, bake the evaluated mesh at `frame` -> normalised static mesh
    (feet at 0, height 1, facing +X). Cached by key."""
    if key in _POSED:
        return _POSED[key]
    import rig_anim as RA
    before = set(bpy.data.objects)
    arm = RA.import_rigged(rig_path)
    motion(RA, arm)
    sc = bpy.context.scene; sc.frame_set(frame); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    out = None
    for mo in meshes:
        ev = mo.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        me.transform(mo.matrix_world)
        if out is None:
            out = me
        else:  # merge multiple meshes
            import bmesh
            bm = bmesh.new(); bm.from_mesh(out); bm.from_mesh(me); bm.to_mesh(out); bm.free()
            for m in me.materials:
                if m.name not in out.materials:
                    out.materials.append(m)
    xs = [v.co for v in out.vertices]
    mn = Vector([min(v[i] for v in xs) for i in range(3)]); mx = Vector([max(v[i] for v in xs) for i in range(3)])
    h = mx.z - mn.z
    out.transform(Matrix.Scale(1 / h, 4) @ Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))))
    for o in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(o, do_unlink=True)
    sc.frame_set(1)
    out.name = "POSED_" + key
    _POSED[key] = out
    return out


def person(mesh, loc, heading=-90, height=0.4, name="p"):
    o = link(bpy.data.objects.new(name, mesh)); o.location = loc
    o.rotation_euler = (0, 0, math.radians(heading)); o.scale = (height,) * 3
    return o


def cog(loc=(0, 0, 0), size=1.0, rot=(0, 0, 0), label="cog"):
    """Cog mascot (faces -Y). size = diameter. The GLB export loses Cog's colour, so Signal Yellow is restored here."""
    e = put("cog", loc, size=size, rot=rot, path=COG, label=label)
    for name, col, em in (("cog_yellow", YELLOW, 0.35), ("cog_ring", lin("#D99A00"), 0.2)):
        m = bpy.data.materials.get(name)
        if m and not m.get("_fixed"):
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Emission"].default_value = (*col, 1)
            b.inputs["Emission Strength"].default_value = em; b.inputs["Roughness"].default_value = 0.35
            m["_fixed"] = True
    return e


# ---------------------------------------------------------------- city
BUILD = ("shop_building_a", "shop_building_b", "tall_building_c")


def city(cx, cy, grid=(4, 4), spacing=1.25, ground_col=(0.05, 0.06, 0.08), sign_cols=None, lit=1.0, seed=1,
         heights=(0.8, 0.85, 1.6), tall_every=3, label="city", signs=True, scale=1.0, lamps=0, glow=None):
    """a block city made of the Tripo buildings, with app-sign panels (emissive), roads and a ground plate."""
    rnd = random.Random(seed)
    nx, ny = grid
    W, D = nx * spacing * scale, ny * spacing * scale
    box((W + 0.6 * scale, D + 0.6 * scale, 0.08 * scale), (cx, cy, -0.04 * scale), material=mat(label + "_ground", ground_col, rough=0.35), bevel=0.03, name=label + "_ground")
    road = mat(label + "_road", (0.012, 0.012, 0.016), rough=0.4)
    for i in range(nx + 1):
        plane((0.18 * scale, D + 0.5 * scale), (cx - W / 2 + i * spacing * scale, cy, 0.002), material=road)
    objs = []
    for i in range(nx):
        for j in range(ny):
            x = cx - W / 2 + (i + 0.5) * spacing * scale; y = cy - D / 2 + (j + 0.5) * spacing * scale
            k = 2 if (i * ny + j) % tall_every == 0 else rnd.choice((0, 1))
            name = BUILD[k]
            o = put(name, (x, y, 0), height=heights[k] * scale * rnd.uniform(0.9, 1.1), rot=(0, 0, rnd.choice((0, 90, 180, 270))), label=f"{label}_b{i}{j}")
            objs.append(o)
            if signs and sign_cols and lit > 0:
                c = rnd.choice(sign_cols)
                s = plane((0.34 * scale, 0.34 * scale), (x, y - 0.5 * spacing * scale * 0.62, heights[k] * scale * 0.62), (90, 0, 0),
                          mat(f"{label}_sign{i}{j}", c, emit=4.0 * lit, rough=0.2), name=f"{label}_sign{i}{j}")
    if glow:
        light("POINT", (cx, cy, 1.6 * scale), energy=220 * lit * scale * scale, color=glow, size=8, shadow=False, name=label + "_glow")
    return objs


# ---------------------------------------------------------------- text
def text3d(s, loc=(0, 0, 0), size=0.4, color=YELLOW, emit=0.6, extrude=0.06, rot=(90, 0, 0), align="CENTER", metal=0.2, name="txt"):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = s
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size; cu.extrude = extrude; cu.bevel_depth = extrude * 0.25; cu.bevel_resolution = 3
    cu.align_x = align; cu.align_y = "CENTER"
    o = link(bpy.data.objects.new(name, cu)); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    o.data.materials.append(mat(name + "_m", color, metal=metal, rough=0.25, emit=emit))
    return o


# ---------------------------------------------------------------- procedural stand-ins (Tripo refused these tasks)
def tumbleweed(loc, r=0.15, name="tumbleweed"):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=loc)
    o = bpy.context.active_object; o.name = name
    d = o.modifiers.new("disp", "DISPLACE"); t = bpy.data.textures.new(name + "_t", "CLOUDS"); t.noise_scale = 0.06; d.texture = t; d.strength = r * 0.35
    w = o.modifiers.new("wire", "WIREFRAME"); w.thickness = r * 0.035
    o.data.materials.append(mat(name, lin("#A0784A"), rough=0.8))
    return o


def app_tile(kind, loc, size=0.5, rot=(90, 0, 0), name="tile"):
    """glossy 3D app tile: bevelled rounded slab (brand colour) + white glyph image on its face."""
    cols = {"chat": lin("#25D366"), "play": lin("#FF3030"), "bank": lin("#007A59")}
    o = box((size, size, size * 0.18), loc, rot, mat(name, cols.get(kind, CYAN), rough=0.12, spec=0.8), bevel=size * 0.06, name=name)
    tile_glyph(kind, o, size)
    return o


def tile_glyph(kind, tile, size):
    g = {"chat": "\u2026", "play": "\u25B6", "bank": "$"}[kind]
    t = text3d(g, (0, 0, 0), size * 0.55, (1, 1, 1), emit=0.4, extrude=size * 0.02, rot=(0, 0, 0), name=tile.name + "_g")
    t.parent = tile; t.location = (0, 0, size * 0.1)
    return t


def conveyor(loc, length=4.0, width=0.6, name="conveyor"):
    m_belt = mat(name + "_belt", (0.02, 0.02, 0.025), rough=0.6)
    m_frame = mat(name + "_frame", lin("#3A4252"), metal=0.8, rough=0.3)
    x, y, z = loc
    box((length, width, 0.06), (x, y, z + 0.32), material=m_belt, bevel=0.02, name=name + "_belt")
    for s in (-1, 1):
        box((length, 0.06, 0.12), (x, y + s * (width / 2 + 0.03), z + 0.32), material=m_frame, bevel=0.01, name=name + "_rail")
    for i in range(int(length / 0.5) + 1):
        cyl(0.05, width, (x - length / 2 + i * 0.5, y, z + 0.27), (90, 0, 0), m_frame, 16, name=name + "_roll")
    for i in (-1, 1):
        for s in (-1, 1):
            box((0.06, 0.06, 0.3), (x + i * (length / 2 - 0.2), y + s * width / 2, z + 0.13), material=m_frame, name=name + "_leg")


def coin_stack(loc, n=30, r=0.18, name="coins"):
    m = mat(name, lin("#FFB400"), metal=1.0, rough=0.22)
    rnd = random.Random(4)
    for i in range(n):
        cyl(r, r * 0.16, (loc[0] + rnd.uniform(-0.01, 0.01) * r * 4, loc[1] + rnd.uniform(-0.01, 0.01) * r * 4, loc[2] + i * r * 0.165 + r * 0.08), (0, 0, 0), m, 40, name=f"{name}{i}")


def cage(center, w=3.0, d=3.0, h=2.0, n=14, name="cage"):
    m = mat(name, lin("#2B2F38"), metal=1.0, rough=0.25)
    cx, cy, cz = center
    for side in range(4):
        for i in range(n):
            t = -0.5 + i / (n - 1)
            if side < 2:
                x, y = cx + t * w, cy + (-0.5 if side == 0 else 0.5) * d
            else:
                x, y = cx + (-0.5 if side == 2 else 0.5) * w, cy + t * d
            cyl(0.025, h, (x, y, cz + h / 2), material=m, verts=12, name=f"{name}_bar")
    for zz in (0.06, h - 0.06):
        for side in range(4):
            if side < 2:
                box((w, 0.06, 0.06), (cx, cy + (-0.5 if side == 0 else 0.5) * d, cz + zz), material=m)
            else:
                box((0.06, d, 0.06), (cx + (-0.5 if side == 2 else 0.5) * w, cy, cz + zz), material=m)


def cable(p0, p1, r=0.03, color=CYAN, emit=6.0, name="cable"):
    a, b = Vector(p0), Vector(p1); mid = (a + b) / 2; v = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=v.length, location=mid, vertices=24)
    o = bpy.context.active_object; o.name = name
    o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(mat(name, color, emit=emit))
    return o


def sparks(center, n=40, r=0.4, color=YELLOW, seed=2, name="spark"):
    rnd = random.Random(seed); m = mat(name, color, emit=25)
    for i in range(n):
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.3, 1))).normalized()
        a = Vector(center) + d * rnd.uniform(0.05, r * 0.4)
        cable(a, a + d * rnd.uniform(0.04, r * 0.35), 0.004, color, 25, name=f"{name}{i}").data.materials[0] = m


def render(path):
    sc = bpy.context.scene
    sc.render.filepath = path; sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("STILL", path)
