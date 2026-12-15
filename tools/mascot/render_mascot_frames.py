import bpy
import sys
from mathutils import Vector

source = sys.argv[-2]
output_dir = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 640
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world = bpy.data.worlds.new('Preview World')
scene.world.color = (0.015, 0.015, 0.015)

def point_camera(camera, point):
    camera.rotation_euler = (Vector(point) - camera.location).to_track_quat('-Z', 'Y').to_euler()

bpy.ops.object.camera_add(location=(0.0, -2.3, 0.55))
camera = bpy.context.object
point_camera(camera, (0.0, 0.0, 0.49))
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 1.18
scene.camera = camera
bpy.ops.object.light_add(type='AREA', location=(0.0, -1.4, 1.35))
key = bpy.context.object
key.data.energy = 650
key.data.size = 2.0
point_camera(key, (0.0, 0.0, 0.45))
bpy.ops.object.light_add(type='AREA', location=(1.2, -0.8, 0.55))
fill = bpy.context.object
fill.data.energy = 240
fill.data.size = 1.2
point_camera(fill, (0.0, 0.0, 0.45))

armature = next(item for item in scene.objects if item.type == 'ARMATURE')
for action in bpy.data.actions:
    if action.name in {'AIvyn_Blink', 'AIvyn_Ears', 'AIvyn_Paws'}:
        armature.animation_data_create()
        armature.animation_data.action = action
        frame = {'AIvyn_Blink': 6, 'AIvyn_Ears': 12, 'AIvyn_Paws': 15}[action.name]
        scene.frame_set(frame)
        scene.render.filepath = f'{output_dir}/{action.name}.png'
        bpy.ops.render.render(write_still=True)
        armature.animation_data.action = None
