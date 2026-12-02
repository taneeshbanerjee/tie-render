"""Motion library for Tripo-rigged bipeds in Blender 3.6, on Tripo's own skeleton (Hip, Pelvis, L_Thigh, L_Calf,
L_Foot, Waist, Spine01/02, L_Clavicle, L_Upperarm, L_Forearm, L_Hand, NeckTwist01, Head, L_Eye ...).

Tripo applies its preset motions in the cloud (walk, cheer, play_mobile_game, frustrated were retargeted on
2026-11-28), but the MCP can't download those clips, so the same motions are keyframed here on Tripo's rig.
The model and skeleton stay exactly as Tripo made them.

  import rig_anim
  arm = rig_anim.import_rigged(path)                       # armature object (mesh is parented to it)
  rig_anim.walk(arm, 1, 96, cycle=24, travel=2.0)          # walk cycle + 2 m forward travel along the facing
  rig_anim.cheer / shrug / look_phone / carry / idle / put_back(arm, start, end)

The rig's axes are detected from its bones (eyes = forward, L_Thigh = left), so a pose is written by meaning:
  ("p", deg)  pitch about the character's RIGHT axis: + swings a hanging limb FORWARD; + tilts head/spine BACK
  ("r", deg)  roll about the FORWARD axis: + raises the LEFT arm / tilts toward the right; mirror with - for R_
  ("w", deg)  yaw about UP: + turns toward the character's left
Test sheet: blender -b --python tools/rig_anim_test.py -- <rigged.glb> <out_dir>
"""
import math
import bpy
from mathutils import Quaternion, Vector


def import_rigged(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    arm = next(o for o in bpy.data.objects if o not in before and o.type == "ARMATURE")
    _axes(arm)
    return arm


def _axes(arm):
    if "_fwd" in arm:
        return Vector(arm["_fwd"]), Vector(arm["_left"])
    b = arm.data.bones
    head = b["Head"].head_local
    eye = (b["L_Eye"].head_local + b["R_Eye"].head_local) / 2 if "L_Eye" in b else b["Head"].tail_local
    f = eye - head; f.z = 0; f.normalize()
    l = b["L_Thigh"].head_local - b["R_Thigh"].head_local; l.z = 0
    l = (l - f * l.dot(f)).normalized()
    arm["_fwd"], arm["_left"] = list(f), list(l)
    return f, l


def _droop(arm, bone):
    """degrees the upper arm already hangs below horizontal in the rest pose (0 for a T-pose)."""
    if bone not in ("L_Upperarm", "R_Upperarm"):
        return 0.0
    key = "_droop_" + bone
    if key not in arm:
        bb = arm.data.bones[bone]
        d = (bb.tail_local - bb.head_local).normalized()
        arm[key] = math.degrees(math.asin(max(-1.0, min(1.0, -d.z))))
    return arm[key]


def _q(arm, bone, rots):
    pb = arm.pose.bones.get(bone)
    if pb is None:
        return None, None
    f, l = _axes(arm)
    ax = {"p": -l, "r": f, "w": Vector((0, 0, 1))}
    rest = pb.bone.matrix_local.to_quaternion()
    droop = _droop(arm, bone)  # A-pose rigs: arm already angled down -> angles are measured from a T-pose
    qa = Quaternion()
    for a, deg in rots:
        if a == "r" and droop:
            deg = deg + droop if bone.startswith("L_") else deg - droop
        qa = Quaternion(ax[a], math.radians(deg)) @ qa
    return pb, rest.inverted() @ qa @ rest


def pose(arm, frame, spec, interp=None):
    for bone, rots in spec.items():
        pb, q = _q(arm, bone, rots)
        if pb is None:
            continue
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=frame)


def M(*ds):
    out = {}
    for d in ds:
        for k, v in d.items():
            out.setdefault(k, []).extend(v)
    return out


# Elbows: in the T-pose frame the forearm points sideways, so an elbow bend is a YAW: L_Forearm ("w", -deg) / R_Forearm ("w", +deg)
ARMS_DOWN = {"L_Upperarm": [("r", -72)], "R_Upperarm": [("r", 72)], "L_Forearm": [("w", -10)], "R_Forearm": [("w", 10)]}


def _travel(arm, start, end, dist):
    if not dist:
        return
    f, _ = _axes(arm)
    fw = arm.matrix_world.to_3x3() @ f
    p0 = arm.location.copy()
    arm.keyframe_insert("location", frame=start)
    arm.location = p0 + fw * dist
    arm.keyframe_insert("location", frame=end)
    for fc in arm.animation_data.action.fcurves:
        if fc.data_path == "location":
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"


def walk(arm, start=1, end=96, cycle=24, travel=None, stride=26, swing=22, bob=0.012, arms=None):
    f = start
    while f <= end:
        for ph in (0, 0.25, 0.5, 0.75):
            fr = f + int(round(ph * cycle))
            if fr > end:
                break
            s = math.cos(ph * 2 * math.pi)  # +1: left leg forward, -1: right leg forward
            spec = M(ARMS_DOWN if arms is None else arms, {
                "L_Thigh": [("p", stride * s)], "R_Thigh": [("p", -stride * s)],
                "L_Calf": [("p", -(35 if ph == 0.75 else 6))], "R_Calf": [("p", -(35 if ph == 0.25 else 6))],
                "Spine01": [("w", -4 * s)], "Pelvis": [("w", 4 * s)], "Head": [("w", 2 * s)]})
            if arms is None:
                spec = M(spec, {"L_Upperarm": [("p", -swing * s)], "R_Upperarm": [("p", swing * s)]})
            pose(arm, fr, spec)
        f += cycle
    # body bob on the armature object (passing positions are higher)
    z0 = arm.location.z
    f = start
    while f <= end:
        for ph, dz in ((0, 0), (0.25, bob), (0.5, 0), (0.75, bob)):
            fr = f + int(round(ph * cycle))
            if fr <= end:
                arm.location.z = z0 + dz; arm.keyframe_insert("location", index=2, frame=fr)
        f += cycle
    arm.location.z = z0
    if travel:
        f0, _ = _axes(arm)
        fw = arm.matrix_world.to_3x3() @ f0
        for i in (0, 1):
            p0 = arm.location[i]
            arm.keyframe_insert("location", index=i, frame=start)
            arm.location[i] = p0 + fw[i] * travel
            arm.keyframe_insert("location", index=i, frame=end)
            arm.location[i] = p0
        for fc in arm.animation_data.action.fcurves:
            if fc.data_path == "location" and fc.array_index in (0, 1):
                for k in fc.keyframe_points:
                    k.interpolation = "LINEAR"


def idle(arm, start=1, end=96, cycle=48):
    f = start
    while f <= end:
        pose(arm, f, M(ARMS_DOWN, {"Spine02": [("p", 2)], "Head": [("w", 4)]}))
        if f + cycle // 2 <= end:
            pose(arm, f + cycle // 2, M(ARMS_DOWN, {"Spine02": [("p", -1)], "Head": [("w", -4)]}))
        f += cycle


UP = {"L_Upperarm": [("r", 55)], "R_Upperarm": [("r", -55)], "L_Forearm": [("r", 20)], "R_Forearm": [("r", -20)],
      "Head": [("p", 12)], "Spine02": [("p", 6)]}


def cheer(arm, start=1, end=48):
    pose(arm, start, ARMS_DOWN)
    t = start + 7
    pose(arm, t, UP)
    while t + 12 <= end:
        pose(arm, t + 6, M(UP, {"L_Upperarm": [("r", -18)], "R_Upperarm": [("r", 18)], "Head": [("p", -6)]}))
        pose(arm, t + 12, UP)
        t += 12


SHRUG = {"L_Upperarm": [("r", -62), ("p", 8)], "R_Upperarm": [("r", 62), ("p", 8)],
         "L_Forearm": [("w", -85)], "R_Forearm": [("w", 85)], "L_Hand": [("r", 30)], "R_Hand": [("r", -30)],
         "L_Clavicle": [("r", 10)], "R_Clavicle": [("r", -10)], "Head": [("r", 10)]}


def shrug(arm, start=1, end=30):
    pose(arm, start, ARMS_DOWN)
    pose(arm, start + 9, SHRUG)
    pose(arm, end - 8, SHRUG)
    pose(arm, end, ARMS_DOWN)


PHONE = {"L_Upperarm": [("r", -70), ("p", 18), ("w", -12)], "R_Upperarm": [("r", 70), ("p", 18), ("w", 12)],
         "L_Forearm": [("w", -105)], "R_Forearm": [("w", 105)], "Head": [("p", -9)]}


def look_phone(arm, start=1, end=60):
    pose(arm, start, PHONE)
    pose(arm, (start + end) // 2, M(PHONE, {"Head": [("w", 6)]}))
    pose(arm, end, PHONE)


def put_back(arm, start=1, end=30):
    """frustrated: looks at the phone, head shake, arm reaches forward to put it back."""
    pose(arm, start, PHONE)
    for i, d in enumerate((-15, 15, -15, 0)):
        pose(arm, start + 4 + i * 3, M(PHONE, {"Head": [("p", -9), ("w", d)]}))
    pose(arm, end - 6, M(ARMS_DOWN, {"R_Upperarm": [("p", 60)], "Spine02": [("p", -8)]}))
    pose(arm, end, ARMS_DOWN)


CARRY = {"L_Upperarm": [("r", -72), ("p", 55)], "R_Upperarm": [("r", 72), ("p", 55)],
         "L_Forearm": [("w", -45)], "R_Forearm": [("w", 45)]}


def carry(arm, start=1, end=96, cycle=24, travel=None):
    walk(arm, start, end, cycle, travel, stride=18, arms=CARRY)
