r"""Animation layer on top of scene_kit (Blender 3.6): eased keyframe moves, a tracked camera rig, orbits,
pop-ins, and Tripo-rig motion baked to mesh sequences that a frame handler swaps (crowds + hero characters).

  import anim_kit as A
  A.begin(n_frames)                 # frame range 1..n, motion blur, clears handlers
  cam, tgt = A.cam_rig()            # scene camera -> TRACK_TO a target empty (+ DOF focus empty)
  A.move(cam, 1, n, dloc=(0, 1, 0), ease="out")    # ease: inout | out | in | linear | back | const
  A.pop(obj, f, dur=6)              # scale 0 -> 1.1 -> 1
  seq = A.bake(rig_glb, "walk", lambda RA, a: RA.walk(a, 1, 25), range(1, 25))
  A.drive(obj, seq, start=1, loop=True, phase=7)  # swaps obj.data every frame
"""
import math, random
import bpy
from mathutils import Vector, Matrix

N = 1
_DRIVEN = []   # (obj, meshes, start, loop, phase)
_BAKED = {}


def begin(n, blur=0.5):
    global N
    N = n
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, n
    sc.eevee.use_motion_blur = blur > 0; sc.eevee.motion_blur_shutter = blur
    sc.eevee.motion_blur_steps = 1; sc.eevee.motion_blur_position = "CENTER"
    _DRIVEN.clear(); _BAKED.clear()
    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(_swap)


def _swap(scene, *a):
    f = scene.frame_current
    for o, ms, st, loop, ph in _DRIVEN:
        i = f - st + ph
        i = i % len(ms) if loop else max(0, min(len(ms) - 1, i))
        if o.data != ms[i]:
            o.data = ms[i]


# ---------------------------------------------------------------- keyframes
EASE = {"inout": ("BEZIER", None), "linear": ("LINEAR", None), "out": ("EXPO", "EASE_OUT"), "in": ("EXPO", "EASE_IN"),
        "sine": ("SINE", "EASE_IN_OUT"), "back": ("BACK", "EASE_OUT"), "const": ("CONSTANT", None), "cubic_out": ("CUBIC", "EASE_OUT")}


def _interp(obj, frame, ease, path=None):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    ip, es = EASE[ease]
    for fc in ad.action.fcurves:
        if path and fc.data_path != path:
            continue
        for k in fc.keyframe_points:
            if abs(k.co.x - frame) < 0.01:
                k.interpolation = ip
                if es:
                    k.easing = es


def key(obj, frame, ease="inout", loc=None, rot=None, scale=None):
    """set (absolute) values and key them at frame. rot in degrees."""
    if loc is not None:
        obj.location = loc; obj.keyframe_insert("location", frame=frame); _interp(obj, frame, ease, "location")
    if rot is not None:
        obj.rotation_euler = [math.radians(r) for r in rot]; obj.keyframe_insert("rotation_euler", frame=frame); _interp(obj, frame, ease, "rotation_euler")
    if scale is not None:
        obj.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
        obj.keyframe_insert("scale", frame=frame); _interp(obj, frame, ease, "scale")


def move(obj, f0, f1, dloc=None, drot=None, dscale=None, ease="inout", frm=False):
    """animate from the current state (f0) to current+delta (f1). frm=True: start at current+delta, end at current."""
    L0 = Vector(obj.location); R0 = Vector(obj.rotation_euler); S0 = Vector(obj.scale)
    L1 = L0 + Vector(dloc) if dloc else None
    R1 = R0 + Vector([math.radians(a) for a in drot]) if drot else None
    S1 = Vector([a * b for a, b in zip(S0, dscale)]) if dscale else None
    a, b = ((L1, R1, S1), (L0 if dloc else None, R0 if drot else None, S0 if dscale else None)) if frm else \
        ((L0 if dloc else None, R0 if drot else None, S0 if dscale else None), (L1, R1, S1))
    for (l, r, s), f, e in ((a, f0, ease), (b, f1, ease)):
        if l is not None:
            obj.location = l; obj.keyframe_insert("location", frame=f); _interp(obj, f, e, "location")
        if r is not None:
            obj.rotation_euler = r; obj.keyframe_insert("rotation_euler", frame=f); _interp(obj, f, e, "rotation_euler")
        if s is not None:
            obj.scale = s; obj.keyframe_insert("scale", frame=f); _interp(obj, f, e, "scale")


def pop(obj, f, dur=6, overshoot=1.12):
    S = Vector(obj.scale)
    obj.scale = S * 0.001; obj.keyframe_insert("scale", frame=max(1, f - 1)) if f > 1 else None
    obj.scale = S * 0.001; obj.keyframe_insert("scale", frame=f); _interp(obj, f, "cubic_out", "scale")
    obj.scale = S * overshoot; obj.keyframe_insert("scale", frame=f + int(dur * 0.6)); _interp(obj, f + int(dur * 0.6), "sine", "scale")
    obj.scale = S; obj.keyframe_insert("scale", frame=f + dur)


def drop(obj, f, dur=8, height=1.0, ease="in", bounce=True):
    """falls from +height onto its current location; small squash bounce on landing."""
    L = Vector(obj.location); S = Vector(obj.scale)
    if f > 1:
        obj.location = L + Vector((0, 0, height)); obj.keyframe_insert("location", frame=1)
    obj.location = L + Vector((0, 0, height)); obj.keyframe_insert("location", frame=f); _interp(obj, f, ease, "location")
    obj.location = L; obj.keyframe_insert("location", frame=f + dur)
    if bounce:
        obj.scale = S; obj.keyframe_insert("scale", frame=f + dur - 1)
        obj.scale = Vector((S.x * 1.12, S.y * 1.12, S.z * 0.8)); obj.keyframe_insert("scale", frame=f + dur + 1)
        obj.scale = S; obj.keyframe_insert("scale", frame=f + dur + 5)


def shake(obj, f, dur=6, amp=0.03, seed=1):
    rnd = random.Random(seed); L = Vector(obj.location)
    obj.keyframe_insert("location", frame=f)
    for i in range(1, dur):
        a = amp * (1 - i / dur)
        obj.location = L + Vector((rnd.uniform(-a, a), rnd.uniform(-a, a), rnd.uniform(-a, a)))
        obj.keyframe_insert("location", frame=f + i)
    obj.location = L; obj.keyframe_insert("location", frame=f + dur)


def emit(material_name, frames_values):
    """key a material's emission strength: [(frame, value), ...] (screen flicker-ons, lights off)."""
    m = bpy.data.materials.get(material_name)
    if not m:
        return
    inp = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f, v in frames_values:
        inp.default_value = v; inp.keyframe_insert("default_value", frame=f)


def energy(light_obj, frames_values):
    for f, v in frames_values:
        light_obj.data.energy = v; light_obj.data.keyframe_insert("energy", frame=f)


# ---------------------------------------------------------------- camera
def cam_rig():
    """turn the scene camera into a target-tracked rig (rotation follows the 'cam_tgt' empty)."""
    c = bpy.context.scene.camera
    t = bpy.data.objects.new("cam_tgt", None); bpy.context.scene.collection.objects.link(t)
    t.location = Vector(c.get("target", (0, 0, 0)))
    con = c.constraints.new("TRACK_TO"); con.target = t; con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"
    if "dof_pt" in c and c.data.dof.use_dof:
        fo = bpy.data.objects.new("cam_focus", None); bpy.context.scene.collection.objects.link(fo)
        fo.location = Vector(c["dof_pt"]); c.data.dof.focus_object = fo
    return c, t


def orbit(objs, center, f0, f1, angle, ease="inout"):
    """orbit objects (camera + target) around a vertical axis through center."""
    p = bpy.data.objects.new("pivot", None); bpy.context.scene.collection.objects.link(p); p.location = center
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = p; o.matrix_parent_inverse = p.matrix_world.inverted(); o.matrix_world = mw
    p.rotation_euler = (0, 0, 0); p.keyframe_insert("rotation_euler", frame=f0); _interp(p, f0, ease)
    p.rotation_euler = (0, 0, math.radians(angle)); p.keyframe_insert("rotation_euler", frame=f1)
    return p


# ---------------------------------------------------------------- baked character motion
def bake(rig_path, key_, motion, frames, norm_frame=None):
    """import a Tripo rig, apply a rig_anim motion, bake the deformed mesh at each frame.
    All frames share ONE normalisation (from norm_frame or the first frame): feet at 0, height 1, facing +X."""
    if key_ in _BAKED:
        return _BAKED[key_]
    import rig_anim as RA
    sc = bpy.context.scene
    before = set(bpy.data.objects)
    arm = RA.import_rigged(rig_path)
    motion(RA, arm)
    meshes = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    mo = max(meshes, key=lambda o: len(o.data.vertices))
    out, T = [], None
    frames = list(frames)
    for f in [norm_frame or frames[0]] + frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(mo.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(mo.matrix_world)
        if T is None:
            import numpy as np
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            mn, mx = co.min(0), co.max(0)
            T = Matrix.Scale(1 / (mx[2] - mn[2]), 4) @ Matrix.Translation(Vector((-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, -mn[2])))
            bpy.data.meshes.remove(me)
            continue
        me.transform(T); me.name = f"BAKE_{key_}_{f}"
        out.append(me)
    for o in [o for o in bpy.data.objects if o not in before]:
        bpy.data.objects.remove(o, do_unlink=True)
    sc.frame_set(1)
    _BAKED[key_] = out
    return out


def drive(obj, meshes, start=1, loop=True, phase=0):
    _DRIVEN.append((obj, meshes, start, loop, phase))
    obj.data = meshes[(phase if loop else 0) % len(meshes)]


def walk_seq(rig_path, tag="p", carry=False):
    """a seamless 24-frame walk (or carry) cycle."""
    if carry:
        return bake(rig_path, tag + "carrycyc", lambda RA, a: RA.carry(a, 1, 49), range(1, 25))
    return bake(rig_path, tag + "walkcyc", lambda RA, a: RA.walk(a, 1, 49), range(1, 25))


def walk_along(obj, f0, f1, speed):
    """translate a walking character along its facing (rotation z) at speed (units / second, scene fps)."""
    fps = bpy.context.scene.render.fps
    h = obj.rotation_euler[2]; d = Vector((math.cos(h), math.sin(h), 0)) * speed * (f1 - f0) / fps
    move(obj, f0, f1, dloc=tuple(d), ease="linear")


def render(out_dir, n=None):
    sc = bpy.context.scene
    import os
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):   # remove placeholders left by an interrupted run
        p = os.path.join(out_dir, f)
        if os.path.getsize(p) < 1000:
            os.remove(p)
    sc.render.filepath = os.path.join(out_dir, "f_")
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.compression = 15
    sc.render.use_overwrite = False; sc.render.use_placeholder = True   # resumable
    bpy.ops.render.render(animation=True)
