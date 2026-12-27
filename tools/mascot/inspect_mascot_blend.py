import bpy
import sys

source = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)

print('OBJECTS')
for obj in bpy.context.scene.objects:
    print({
        'name': obj.name,
        'type': obj.type,
        'location': tuple(round(value, 5) for value in obj.location),
        'dimensions': tuple(round(value, 5) for value in obj.dimensions),
        'vertices': len(obj.data.vertices) if obj.type == 'MESH' else None,
        'materials': [material.name for material in obj.data.materials] if obj.type == 'MESH' else [],
    })

print('SCENE_FRAME', bpy.context.scene.frame_start, bpy.context.scene.frame_end)
print('ACTIONS', [action.name for action in bpy.data.actions])
