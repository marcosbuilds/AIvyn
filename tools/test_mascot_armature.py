import bpy
import sys

source = sys.argv[-2]
target = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)

mesh = next(item for item in bpy.context.scene.objects if item.type == 'MESH')
mesh.name = 'AIvyn_Body'

bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
armature = bpy.context.object
armature.name = 'AIvyn_Rig'
armature.data.name = 'AIvyn_Rig'
armature.show_in_front = True
edit = armature.data.edit_bones
edit.remove(edit[0])

def bone(name, head, tail, parent=None):
    item = edit.new(name)
    item.head = head
    item.tail = tail
    if parent:
        item.parent = edit[parent]
        item.use_connect = False
    return item

bone('root', (0, 0, 0.02), (0, 0, 0.18))
bone('body', (0, 0, 0.14), (0, 0, 0.47), 'root')
bone('head', (0, 0, 0.42), (0, 0, 0.76), 'body')
bone('ear.L', (-0.24, 0, 0.72), (-0.34, 0, 0.94), 'head')
bone('ear.R', (0.24, 0, 0.72), (0.35, 0, 0.94), 'head')
bone('front_paw.L', (-0.14, -0.04, 0.42), (-0.17, -0.10, 0.10), 'body')
bone('front_paw.R', (0.14, -0.04, 0.42), (0.17, -0.10, 0.10), 'body')
bone('hind_paw.L', (-0.25, 0.05, 0.25), (-0.30, 0.02, 0.07), 'body')
bone('hind_paw.R', (0.25, 0.05, 0.25), (0.30, 0.02, 0.07), 'body')
bpy.ops.object.mode_set(mode='OBJECT')

groups = {bone_name: [] for bone_name in armature.data.bones.keys()}
for vertex in mesh.data.vertices:
    point = mesh.matrix_world @ vertex.co
    x, y, z = point
    if z > 0.69 and x < -0.19:
        target_bone = 'ear.L'
    elif z > 0.69 and x > 0.19:
        target_bone = 'ear.R'
    elif z < 0.19 and x < -0.17:
        target_bone = 'hind_paw.L'
    elif z < 0.19 and x > 0.17:
        target_bone = 'hind_paw.R'
    elif z < 0.44 and y < -0.10 and x < -0.04:
        target_bone = 'front_paw.L'
    elif z < 0.44 and y < -0.10 and x > 0.04:
        target_bone = 'front_paw.R'
    elif z < 0.48:
        target_bone = 'body'
    else:
        target_bone = 'head'
    groups[target_bone].append(vertex.index)

for bone_name, indices in groups.items():
    group = mesh.vertex_groups.new(name=bone_name)
    group.add(indices, 1.0, 'REPLACE')

mesh.parent = armature
modifier = mesh.modifiers.new(name='AIvyn Armature', type='ARMATURE')
modifier.object = armature
print('WEIGHTED', {name: len(indices) for name, indices in groups.items()})

bpy.ops.object.select_all(action='DESELECT')
armature.select_set(True)
bpy.context.view_layer.objects.active = armature
bpy.ops.wm.call_menu(name='TOPBAR_MT_file_export') if False else None
bpy.ops.export_scene.gltf(filepath=target, export_format='GLB', export_animations=False, export_skins=True, export_apply=False)
print('EXPORTED', target)
