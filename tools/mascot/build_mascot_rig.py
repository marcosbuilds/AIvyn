import bpy
import sys

source = sys.argv[-2]
target = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
scene = bpy.context.scene
mesh = next(item for item in scene.objects if item.type == 'MESH')
mesh.name = 'AIvyn_Body'

bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
armature = bpy.context.object
armature.name = 'AIvyn_Rig'
armature.data.name = 'AIvyn_Rig'
edit = armature.data.edit_bones
edit.remove(edit[0])

def make_bone(name, head, tail, parent=None):
    item = edit.new(name)
    item.head = head
    item.tail = tail
    if parent:
        item.parent = edit[parent]
        item.use_connect = False
    return item

make_bone('root', (0, 0, 0.02), (0, 0, 0.18))
make_bone('body', (0, 0, 0.14), (0, 0, 0.47), 'root')
make_bone('head', (0, 0, 0.42), (0, 0, 0.76), 'body')
make_bone('ear.L', (-0.24, 0, 0.72), (-0.34, 0, 0.94), 'head')
make_bone('ear.R', (0.24, 0, 0.72), (0.35, 0, 0.94), 'head')
make_bone('front_paw.L', (-0.14, -0.04, 0.42), (-0.17, -0.10, 0.10), 'body')
make_bone('front_paw.R', (0.14, -0.04, 0.42), (0.17, -0.10, 0.10), 'body')
make_bone('hind_paw.L', (-0.25, 0.05, 0.25), (-0.30, 0.02, 0.07), 'body')
make_bone('hind_paw.R', (0.25, 0.05, 0.25), (0.30, 0.02, 0.07), 'body')
make_bone('eye.L', (-0.15, -0.228, 0.59), (-0.15, -0.228, 0.66), 'head')
make_bone('eye.R', (0.15, -0.228, 0.59), (0.15, -0.228, 0.66), 'head')
make_bone('lid.L', (-0.15, -0.228, 0.59), (-0.15, -0.228, 0.64), 'head')
make_bone('lid.R', (0.15, -0.228, 0.59), (0.15, -0.228, 0.64), 'head')
bpy.ops.object.mode_set(mode='OBJECT')
armature.show_in_front = True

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
    if indices:
        mesh.vertex_groups.new(name=bone_name).add(indices, 1.0, 'REPLACE')
mesh.parent = armature
modifier = mesh.modifiers.new(name='AIvyn Armature', type='ARMATURE')
modifier.object = armature

def material(name, color, roughness=0.45):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (*color, 1.0)
        bsdf.inputs['Roughness'].default_value = roughness
    return mat

iris_mat = material('AIvyn iris', (0.045, 0.010, 0.003), 0.30)
pupil_mat = material('AIvyn pupil', (0.012, 0.006, 0.004), 0.22)
skin_mat = material('AIvyn face patch', (0.96, 0.86, 0.72), 0.72)
lid_mat = material('AIvyn eyelid', (0.30, 0.10, 0.035), 0.42)

def sphere(name, location, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return obj

def parent_to_bone(obj, bone_name):
    world_matrix = obj.matrix_world.copy()
    obj.parent = armature
    obj.parent_type = 'BONE'
    obj.parent_bone = bone_name
    obj.matrix_world = world_matrix

for side, x in [('L', -0.15), ('R', 0.15)]:
    patch = sphere(f'AIvyn_EyePatch_{side}', (x, -0.252, 0.59), (0.048, 0.005, 0.073), skin_mat)
    parent_to_bone(patch, f'eye.{side}')
    iris = sphere(f'AIvyn_Eye_{side}', (x, -0.253, 0.59), (0.047, 0.008, 0.072), iris_mat)
    parent_to_bone(iris, f'eye.{side}')
    pupil = sphere(f'AIvyn_Pupil_{side}', (x, -0.263, 0.59), (0.012, 0.004, 0.024), pupil_mat)
    parent_to_bone(pupil, f'eye.{side}')
    # The source mesh already contains a pale eye mark. During a blink we
    # cover that mark with the same skin tone, then draw a small lid line over
    # it. Both objects live on the lid bone and disappear between blinks.
    lid_cover = sphere(f'AIvyn_LidCover_{side}', (x, -0.280, 0.55), (0.072, 0.009, 0.120), skin_mat)
    parent_to_bone(lid_cover, f'lid.{side}')
    lid = sphere(f'AIvyn_Lid_{side}', (x, -0.291, 0.55), (0.053, 0.006, 0.010), lid_mat)
    parent_to_bone(lid, f'lid.{side}')

def clear_pose():
    for pose_bone in armature.pose.bones:
        pose_bone.rotation_mode = 'XYZ'
        pose_bone.location = (0, 0, 0)
        pose_bone.rotation_euler = (0, 0, 0)
        pose_bone.scale = (1, 1, 1)

def action(name, frame_end, keyframes):
    clear_pose()
    result = bpy.data.actions.new(name)
    armature.animation_data_create()
    armature.animation_data.action = result
    for frame, values in keyframes:
        scene.frame_set(frame)
        for bone_name, props in values.items():
            pose_bone = armature.pose.bones[bone_name]
            for prop, value in props.items():
                if prop == 'location_z':
                    pose_bone.location.z = value
                    pose_bone.keyframe_insert('location', index=2, frame=frame, group=bone_name)
                elif prop == 'scale_all':
                    pose_bone.scale = (value, value, value)
                    pose_bone.keyframe_insert('scale', frame=frame, group=bone_name)
                elif prop.startswith('rot_'):
                    index = int(prop[-1])
                    pose_bone.rotation_euler[index] = value
                    pose_bone.keyframe_insert('rotation_euler', index=index, frame=frame, group=bone_name)
    result.frame_start = 1
    result.frame_end = frame_end
    armature.animation_data.action = None
    return result

actions = [
    action('AIvyn_Idle', 48, [
        (1, {'body': {'rot_1': -0.008}, 'head': {'rot_1': 0.006}}),
        (24, {'body': {'rot_1': 0.008}, 'head': {'rot_1': -0.006}}),
        (48, {'body': {'rot_1': -0.008}, 'head': {'rot_1': 0.006}}),
    ]),
    action('AIvyn_Blink', 12, [
        (1, {'eye.L': {'scale_all': 1.0}, 'eye.R': {'scale_all': 1.0}, 'lid.L': {'scale_all': 0.001}, 'lid.R': {'scale_all': 0.001}}),
        (4, {'eye.L': {'scale_all': 0.001}, 'eye.R': {'scale_all': 0.001}, 'lid.L': {'scale_all': 1.0}, 'lid.R': {'scale_all': 1.0}}),
        (8, {'eye.L': {'scale_all': 0.001}, 'eye.R': {'scale_all': 0.001}, 'lid.L': {'scale_all': 1.0}, 'lid.R': {'scale_all': 1.0}}),
        (12, {'eye.L': {'scale_all': 1.0}, 'eye.R': {'scale_all': 1.0}, 'lid.L': {'scale_all': 0.001}, 'lid.R': {'scale_all': 0.001}}),
    ]),
    action('AIvyn_Ears', 24, [
        (1, {'ear.L': {'rot_1': 0.0}, 'ear.R': {'rot_1': 0.0}}),
        (8, {'ear.L': {'rot_2': -0.28}, 'ear.R': {'rot_2': 0.28}}),
        (16, {'ear.L': {'rot_2': -0.28}, 'ear.R': {'rot_2': 0.28}}),
        (24, {'ear.L': {'rot_1': 0.0}, 'ear.R': {'rot_1': 0.0}}),
    ]),
    action('AIvyn_Paws', 32, [
        (1, {'front_paw.L': {'rot_1': 0.0}, 'front_paw.R': {'rot_1': 0.0}}),
        (10, {'front_paw.L': {'rot_2': -0.18}, 'front_paw.R': {'rot_2': 0.12}}),
        (20, {'front_paw.L': {'rot_2': 0.12}, 'front_paw.R': {'rot_2': -0.18}}),
        (32, {'front_paw.L': {'rot_1': 0.0}, 'front_paw.R': {'rot_1': 0.0}}),
    ]),
]

scene.frame_start = 1
scene.frame_end = 48
scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
armature.select_set(True)
mesh.select_set(True)
bpy.context.view_layer.objects.active = armature
bpy.ops.export_scene.gltf(
    filepath=target,
    export_format='GLB',
    export_animations=True,
    export_animation_mode='ACTIONS',
    export_skins=True,
    export_apply=False,
    # Keep the web deliverable self-contained. The local model-viewer build is
    # intentionally offline, so an external Draco decoder would leave the
    # poster visible forever on localhost or behind a restrictive CSP.
    export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=6,
    export_draco_position_quantization=14,
    export_draco_normal_quantization=10,
    export_draco_texcoord_quantization=12,
    export_draco_generic_quantization=12,
)
print('EXPORTED', target)
print('ACTIONS', [item.name for item in actions])
print('WEIGHTS', {name: len(indices) for name, indices in groups.items()})
