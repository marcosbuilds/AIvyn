import bpy
import sys
from collections import Counter

source = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
obj = next(item for item in bpy.context.scene.objects if item.type == 'MESH')
world = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
print('WORLD_BBOX', tuple(round(min(v[i] for v in world), 5) for i in range(3)), tuple(round(max(v[i] for v in world), 5) for i in range(3)))
for z0, z1 in [(0.05,0.18),(0.18,0.32),(0.32,0.5),(0.5,0.7),(0.7,0.85),(0.85,1.0)]:
    values = [v for v in world if z0 <= v.z < z1]
    if not values:
        continue
    print('Z_BAND', z0, z1, 'count', len(values), 'bbox', tuple(round(min(v[i] for v in values), 4) for i in range(3)), tuple(round(max(v[i] for v in values), 4) for i in range(3)))
for x0, x1 in [(-0.3,-0.12),(-0.12,0.0),(0.0,0.12),(0.12,0.3)]:
    values = [v for v in world if x0 <= v.x < x1]
    if values:
        print('X_BAND', x0, x1, 'count', len(values), 'bbox', tuple(round(min(v[i] for v in values), 4) for i in range(3)), tuple(round(max(v[i] for v in values), 4) for i in range(3)))

for x0, x1 in [(-0.22, -0.12), (0.12, 0.22)]:
    values = [v for v in world if x0 <= v.x < x1 and 0.52 <= v.z <= 0.66]
    print('EYE_REGION', x0, x1, 'count', len(values), 'front_y', round(min(v.y for v in values), 5), 'back_y', round(max(v.y for v in values), 5), 'z', round(min(v.z for v in values), 5), round(max(v.z for v in values), 5))
