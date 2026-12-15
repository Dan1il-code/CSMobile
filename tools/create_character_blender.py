"""Generate the original CSMobile hero character in Blender.

Run:
  blender --background --python tools/create_character_blender.py

Outputs:
  assets/characters/csmobile_hero.blend
  assets/characters/csmobile_hero.glb

Character is an original, non-weaponized game-menu character.
Tested design target: Blender 4.x; GLB export uses Blender's glTF exporter.
"""
from pathlib import Path
import bpy
import math
import shutil
import subprocess
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "models" / "characters"
OUT.mkdir(parents=True, exist_ok=True)

# Reset scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.armatures, bpy.data.actions):
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

def material(name, color, metallic=0.0, roughness=0.72):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

MAT_CLOTH = material("DTGE | Olive fabric", (0.16, 0.21, 0.18))
MAT_DARK = material("DTGE | Graphite polymer", (0.055, 0.075, 0.078), 0.12)
MAT_TRIM = material("DTGE | Sand trim", (0.48, 0.39, 0.24), 0.18)
MAT_SKIN = material("DTGE | Skin", (0.48, 0.34, 0.25))
MAT_VISOR = material("DTGE | Visor glass", (0.055, 0.15, 0.16), 0.45, 0.28)

# Armature: upright character, front faces -Y, Z is up.
arm_data = bpy.data.armatures.new("CSMobile_Hero_Rig")
rig = bpy.data.objects.new("CSMobile_Hero_Rig", arm_data)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bones = {}
def bone(name, head, tail, parent=None, connected=False):
    b = arm_data.edit_bones.new(name)
    b.head = head
    b.tail = tail
    if parent:
        b.parent = bones[parent]
        b.use_connect = connected
    bones[name] = b

bone("root", (0, 0, 0), (0, 0, 0.9))
bone("pelvis", (0, 0, 0.9), (0, 0, 1.12), "root")
bone("spine", (0, 0, 1.12), (0, 0, 1.72), "pelvis")
bone("chest", (0, 0, 1.72), (0, 0, 2.02), "spine", True)
bone("neck", (0, 0, 2.02), (0, 0, 2.22), "chest")
bone("head", (0, 0, 2.22), (0, 0, 2.62), "neck", True)
for side, suffix in [(-1, "L"), (1, "R")]:
    bone("upper_arm." + suffix, (side*0.42, 0, 1.92), (side*0.62, 0, 1.48), "chest")
    bone("forearm." + suffix, (side*0.62, 0, 1.48), (side*0.66, 0, 1.13), "upper_arm." + suffix, True)
    bone("hand." + suffix, (side*0.66, 0, 1.13), (side*0.66, -0.02, 1.02), "forearm." + suffix, True)
    bone("thigh." + suffix, (side*0.19, 0, 1.02), (side*0.21, 0, 0.55), "pelvis")
    bone("shin." + suffix, (side*0.21, 0, 0.55), (side*0.21, 0, 0.16), "thigh." + suffix, True)
    bone("foot." + suffix, (side*0.21, 0, 0.16), (side*0.21, -0.25, 0.10), "shin." + suffix, True)
bpy.ops.object.mode_set(mode="OBJECT")
rig.show_in_front = True
arm_data.display_type = "OCTAHEDRAL"

def attach(obj, bone_name, mat):
    obj.name = obj.name.replace("Cube", "CSM")
    if mat:
        obj.data.materials.append(mat)
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = rig.matrix_world.inverted()
    return obj

def cube(name, loc, scale, mat, bone_name, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = obj.modifiers.new("Soft manufactured edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return attach(obj, bone_name, mat)

def sphere(name, loc, scale, mat, bone_name):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return attach(obj, bone_name, mat)

# Torso and protective clothing
cube("Torso | field jacket", (0, 0, 1.58), (0.78, 0.42, 0.78), MAT_CLOTH, "spine", 0.09)
cube("Vest | front panel", (0, -0.235, 1.63), (0.58, 0.10, 0.58), MAT_DARK, "chest", 0.055)
cube("Vest | lower belt", (0, -0.01, 1.17), (0.72, 0.44, 0.13), MAT_TRIM, "pelvis", 0.025)
cube("Backpack", (0, 0.29, 1.66), (0.52, 0.25, 0.64), MAT_DARK, "chest", 0.08)
cube("Chest patch", (0.20, -0.295, 1.82), (0.15, 0.025, 0.10), MAT_TRIM, "chest", 0.012)

# Head and helmet
sphere("Neck", (0, 0, 2.13), (0.14, 0.14, 0.16), MAT_SKIN, "neck")
sphere("Head", (0, -0.015, 2.38), (0.235, 0.22, 0.30), MAT_SKIN, "head")
sphere("Helmet shell", (0, 0.015, 2.57), (0.275, 0.26, 0.17), MAT_DARK, "head")
cube("Helmet front rim", (0, -0.225, 2.55), (0.38, 0.035, 0.055), MAT_TRIM, "head", 0.018)
cube("Visor", (0, -0.224, 2.42), (0.31, 0.025, 0.075), MAT_VISOR, "head", 0.025)

# Arms, gloves and shoulder pads
for side, suffix in [(-1, "L"), (1, "R")]:
    sphere("Shoulder pad " + suffix, (side*0.46, 0, 1.91), (0.22, 0.24, 0.20), MAT_DARK, "upper_arm." + suffix)
    cube("Sleeve " + suffix, (side*0.56, 0, 1.69), (0.22, 0.25, 0.43), MAT_CLOTH, "upper_arm." + suffix, 0.07)
    cube("Forearm guard " + suffix, (side*0.64, -0.015, 1.34), (0.19, 0.23, 0.30), MAT_DARK, "forearm." + suffix, 0.05)
    sphere("Glove " + suffix, (side*0.66, -0.02, 1.08), (0.13, 0.14, 0.13), MAT_DARK, "hand." + suffix)

# Legs, knee pads and boots
for side, suffix in [(-1, "L"), (1, "R")]:
    cube("Trousers " + suffix, (side*0.20, 0.01, 0.78), (0.29, 0.34, 0.48), MAT_CLOTH, "thigh." + suffix, 0.06)
    sphere("Knee pad " + suffix, (side*0.20, -0.19, 0.56), (0.15, 0.08, 0.13), MAT_DARK, "shin." + suffix)
    cube("Boot " + suffix, (side*0.20, -0.10, 0.16), (0.27, 0.43, 0.20), MAT_DARK, "foot." + suffix, 0.045)
    cube("Boot sole " + suffix, (side*0.20, -0.11, 0.075), (0.28, 0.44, 0.055), MAT_TRIM, "foot." + suffix, 0.015)

# Simple idle action with subtle shoulder/arm motion. No combat animation.
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="POSE")
for frame, angle in [(1, 0.0), (20, 0.025), (40, 0.0)]:
    for name in ("upper_arm.L", "upper_arm.R"):
        pb = rig.pose.bones[name]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler[1] = angle if name.endswith(".L") else -angle
        pb.keyframe_insert(data_path="rotation_euler", frame=frame, group="Idle")
bpy.ops.object.mode_set(mode="OBJECT")
if rig.animation_data and rig.animation_data.action:
    rig.animation_data.action.name = "CSMobile_Hero_Idle"

# Set origin/world and export
bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = rig
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "csmobile_hero.blend"))
bpy.ops.export_scene.gltf(
    filepath=str(OUT / "csmobile_hero.glb"),
    export_format="GLB",
    use_selection=False,
    export_animations=True,
    export_skins=True,
)

# Convert to Panda3D BAM so the Android runtime does not need a Python glTF loader.
converter = shutil.which("gltf2bam")
if converter:
    subprocess.run(
        [converter, str(OUT / "csmobile_hero.glb"), str(OUT / "csmobile_hero.bam")],
        check=True,
    )
    print("Created Panda3D runtime model:", OUT / "csmobile_hero.bam")
else:
    print("GLB exported. Install panda3d-gltf to create the runtime BAM model.")

print("Created CSMobile hero character:", OUT)
