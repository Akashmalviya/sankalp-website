# exec'd by pavilion.py. Bakes both lights to textures and writes a light GLB (positions + uv only).
import time, os
out=A[1]; SMP=int(A[2]) if len(A)>2 else 200; only=A[3].split(',') if len(A)>3 else None
G={'ground':(['ground'],1024),'base':(['base'],2048),'pillars':([f'pillar_{k}' for k in range(5)],2048),'roof':(['roof'],2048),'props':(['props'],2048)}
os.makedirs(out,exist_ok=True)
def sel(names):
    bpy.ops.object.select_all(action='DESELECT')
    for n in names: bpy.data.objects[n].select_set(True)
    bpy.context.view_layer.objects.active=bpy.data.objects[names[0]]
for g,(names,size) in G.items():
    for n in names:
        o=bpy.data.objects[n]
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
    sel(names); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=.0015,area_weight=.3,margin_method='FRACTION')
    bpy.ops.object.mode_set(mode='OBJECT')
if not only or 'glb' in only:
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=out+'/raw.glb',use_selection=True,export_materials='NONE',export_normals=False,export_yup=True,export_cameras=False,export_lights=False)
# a pocket of glow objects should not be baked as solid light sources twice
S.cycles.samples=SMP; S.cycles.use_denoising=False; S.render.bake.margin=3; S.render.bake.use_clear=True
S.cycles.sample_clamp_indirect=4; S.cycles.max_bounces=6
S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGB'
bpy.data.objects['crack'].hide_render=True
import numpy as np
def fill(img,size):
    """Empty and fully hidden texels bake black. Fill them from their neighbours (push-pull), so moving parts and small mipmaps never show black."""
    a=np.empty(size*size*4,np.float32); img.pixels.foreach_get(a); a=a.reshape(size,size,4); c=a[...,:3]
    w=(c.max(2)>.012).astype(np.float32)[...,None]; lv=[(c*w,w)]
    while lv[-1][0].shape[0]>1:
        C,W=lv[-1]; n=C.shape[0]//2; lv.append((C.reshape(n,2,n,2,3).sum((1,3)),W.reshape(n,2,n,2,1).sum((1,3))))
    up=lv[-1][0]/np.maximum(lv[-1][1],1e-6)
    for C,W in lv[-2::-1]:
        u=up.repeat(2,0).repeat(2,1); up=np.where(W>0,C/np.maximum(W,1e-6),u)
    a[...,:3]=up; a[...,3]=1; img.pixels.foreach_set(a.ravel()); img.update()
for mode in ('evening','morning'):
    lighting(mode)
    for g,(names,size) in G.items():
        if only and g not in only: continue
        t=time.time(); img=bpy.data.images.new(f'{g}_{mode}',size,size,float_buffer=True)
        for m in {s.material for n in names for s in bpy.data.objects[n].material_slots}:
            nt=m.node_tree; nd=nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage'); nd.name='BAKE'; nd.image=img; nt.nodes.active=nd
        sel(names); bpy.ops.object.bake(type='COMBINED')
        fill(img,size); img.save_render(f'{out}/{g}_{mode}.png',scene=S); print('BAKED',g,mode,round(time.time()-t,1),flush=True)
