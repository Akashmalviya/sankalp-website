"""The glass body sitting cross-legged, for the Pranayama page.
 blender -b --disable-autoexec -P blender/seated.py -- <human_base_meshes_bundle.blend> <raw.glb from body.py export> preview out.png
 blender -b --disable-autoexec -P blender/seated.py -- <human_base_meshes_bundle.blend> <raw.glb from body.py export> export <dir>
Organs (and their baked texture) are the ones from body.py. The spine does not move, so they stay in place."""
PALM=-70      # turns the palms up
import bpy, sys, math, random
from math import sin, cos, pi, radians as R
from mathutils import Vector, Matrix, Quaternion
A=sys.argv[sys.argv.index('--')+1:]; SRC,RAW,MODE,OUT=A[:4]
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
with bpy.data.libraries.load(SRC) as (a,b): b.objects=['GEO-body_male_realistic']
body=b.objects[0]; S.collection.objects.link(body); body.location=(0,0,0)
for m in body.modifiers:
    if m.type=='MULTIRES': m.levels=1
bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(body.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(body.matrix_world); REST=[v.co.copy() for v in me.vertices]; bpy.data.objects.remove(body)
sk=bpy.data.objects.new('seated',me); S.collection.objects.link(sk); me.materials.clear()
# armature
ar=bpy.data.armatures.new('r'); ao=bpy.data.objects.new('r',ar); S.collection.objects.link(ao); bpy.context.view_layer.objects.active=ao; bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,p=None):
    e=ar.edit_bones.new(n); e.head=h; e.tail=t
    if p: e.parent=ar.edit_bones[p]
bone('spine',(0,.02,.90),(0,.03,1.20)); bone('chest',(0,.03,1.20),(0,.03,1.40),'spine'); bone('neck',(0,.02,1.40),(0,0,1.50),'chest'); bone('head',(0,0,1.50),(0,-.02,1.68),'neck')
def low(lo,hi,side):      # middle of the body between two heights on one side (x>0 is the left)
    v=[w.co for w in me.vertices if lo<w.co.z<hi and .03<w.co.x*side<.2]; return sum(v,Vector())/len(v)
def arm(lo,hi,side):
    v=[w.co for w in me.vertices if lo<w.co.x*side<hi and w.co.z>.7]; return sum(v,Vector())/len(v)
for s,n in((1,'L'),(-1,'R')):
    hip=Vector((s*.088,.0,.87)); knee=low(.455,.485,s); ank=low(.075,.095,s); toe=ank+Vector((s*.02,-.14,-.06))
    bone('thigh'+n,hip,knee,'spine'); bone('shin'+n,knee,ank,'thigh'+n); bone('foot'+n,ank,toe,'shin'+n)
    sh=Vector((s*.165,.02,1.345)); el=arm(.262,.282,s); wr=arm(.352,.366,s); hd=arm(.40,.42,s)
    bone('clav'+n,(s*.03,0,1.37),sh,'chest'); bone('up'+n,sh,el,'clav'+n); bone('fore'+n,el,wr,'up'+n); bone('hand'+n,wr,hd,'fore'+n)
    print('J',n,[tuple(round(c,3) for c in q) for q in (knee,ank,el,wr,hd)])
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT'); sk.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active=ao; bpy.ops.object.parent_set(type='ARMATURE_AUTO')
md=[m for m in sk.modifiers if m.type=='ARMATURE'][0]; md.use_deform_preserve_volume=True
def aim(n,d,roll=0):
    """point a bone along a world direction, then roll it about itself"""
    bpy.context.view_layer.update(); p=ao.pose.bones[n]; cur=(p.tail-p.head).normalized(); d=Vector(d).normalized()
    q=Quaternion(d,R(roll))@cur.rotation_difference(d); M=p.matrix.copy(); L=M.to_translation(); p.matrix=Matrix.Translation(L)@q.to_matrix().to_4x4()@Matrix.Translation(-L)@M
# Siddhasana: left heel at the centre, right ankle stacked above it, knees low, spine straight
def to(n,target,roll=0): bpy.context.view_layer.update(); aim(n,Vector(target)-ao.pose.bones[n].head,roll)
KNEE=(.375,-.285,.728); ANK=dict(L=(.035,-.185,.712),R=(-.012,-.235,.775))
for s,n in((1,'L'),(-1,'R')):
    to('thigh'+n,(s*KNEE[0],KNEE[1],KNEE[2]),s*-78); to('shin'+n,ANK[n],s*-20); aim('foot'+n,(-s*.97,-.18 if n=='L' else .10,-.10),s*-30)
    to('up'+n,(s*.268,-.055,1.125)); to('fore'+n,(s*.335,-.235,.905),s*PALM*.45); aim('hand'+n,(s*.30,-.86,-.42),s*PALM)
bpy.context.view_layer.update()
me2=bpy.data.meshes.new_from_object(sk.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(sk); sk=bpy.data.objects.new('seated',me2); S.collection.objects.link(sk)

for v,r in zip(me2.vertices,REST):      # keep the waist: the lifted legs pull it thin
    k=lambda x,a,b:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
    t=k(r.z,.875,1.0)*(1-k(r.z,1.06,1.18))*(1-k(abs(r.x),.15,.21)); v.co=v.co.lerp(r,t)
J={n:(ao.pose.bones[n].head.copy(),ao.pose.bones[n].tail.copy()) for n in('upL','foreL','handL','thighL','shinL','footL','upR','foreR','handR','thighR','shinR','footR')}
f=[v.co for v in me2.vertices if abs(v.co.x)<.02 and 1.5<v.co.z<1.62]; nose=min(f,key=lambda c:c.y); print('NOSE',[round(x,3) for x in nose])
b=[v.co.x for v in me2.vertices if .93<v.co.z<.96 and abs(v.co.x)<.2 and v.co.y<.15]; print('WAIST',round(min(b),3),round(max(b),3))
bpy.data.objects.remove(ao)
# the tools and nerve paths of body.py
src=open(__file__.replace('seated.py','body.py')).read(); M={}
exec(src[src.index('def ob('):src.index('# ---- bones')]); exec(src[src.index('def nerves('):src.index("nerves('nerves_stress'")])
from mathutils import noise
arm=lambda p:len(p)>4 and abs(p[-1][0])>.3
st=[q for q in st if not(isinstance(q[0],list) and (arm(q[0]) or abs(q[0][-1][2]-.74)<.001))]
end=lambda q:q[0][-1]
st=[q for q in st if end(q)[2]<1.55]; re=[q for q in re if not(end(q)[2]>1.55 or abs(end(q)[0]+.06)<.001)]   # no eyes here, and nothing poking out of the liver
for s,n in((1,'L'),(-1,'R')):
    ch=lambda z:(s*.021,.030+.012*sin((z-.95)*7),z)
    st.append(([ch(1.36),(s*.08,.01,1.37),tuple(J['up'+n][0]),tuple(J['fore'+n][0]),tuple(J['hand'+n][0]),tuple(J['hand'+n][1])],1))
    st.append(([ch(.88),(s*.05,.02,.85),tuple(J['thigh'+n][0]),tuple(J['shin'+n][0]),tuple(J['foot'+n][0])],1))
bpy.ops.import_scene.gltf(filepath=RAW)
for n in('body','nerves_stress','nerves_rest','eyes'): bpy.data.objects.remove(bpy.data.objects[n])
nerves('nerves_stress',st,.0021); nerves('nerves_rest',re,.0021)
# diaphragm: a dome under the lungs. uv = angle, distance from the middle
v=[];f=[];uv=[];nr,na=14,72
for i in range(nr+1):
    r=i/nr
    for j in range(na+1):
        a=2*pi*j/na; x=cos(a);y=sin(a); lobes=.5+.5*abs(x)**.7
        v.append((x*r*.118,-.016+y*r*.082,1.078+.054*(1-r**2.6)*(lobes*min(1,r*3)+(1-min(1,r*3))*.62))); uv.append((j/na,r))
for i in range(nr):
    for j in range(na): k=i*(na+1)+j; f.append((k,k+1,k+na+2,k+na+1))
ob('diaphragm',v,f,None,uv)
# the mind: a web of links inside the brain, and one path that practice makes stronger
rr=random.Random(11); C=Vector((0,-.030,1.612)); P=[]
while len(P)<64:
    p=Vector((rr.uniform(-1,1),rr.uniform(-1,1),rr.uniform(-.75,1)))
    if .35<p.length<.93:
        q=C+Vector((p.x*.058,p.y*.070,p.z*.043)); 
        if abs(q.x)>.006 and all((q-o).length>.0135 for o in P): P.append(q)
def link(a,b,k,r,seg=5):
    m=(a+b)/2+Vector((rr.uniform(-1,1),rr.uniform(-1,1),rr.uniform(-1,1)))*(a-b).length*.18; o=tube('l',[a,m,b],r,None,seg,5,True); u=o.data.uv_layers[0].data; d=rr.random()
    for x in u: x.uv=(x.uv[0]+d,x.uv[1])
    return o
E=set()
for i,p in enumerate(P):
    for j in sorted(range(len(P)),key=lambda j:(P[j]-p).length)[1:4]: E.add((min(i,j),max(i,j)))
web=[link(P[i],P[j],1,.00042) for i,j in sorted(E)]
for p in P:
    n=ball('n',p,(.0013,)*3,None,None,8,6); u=n.data.uv_layers.new(name='UVMap'); d=rr.random()
    for x in u.data: x.uv=(d,.5)
    web.append(n)
join('mind_web',web)
path=[]
for s in(-1,1):
    path.append(tube('p',[(s*.012,-.094,1.612),(s*.026,-.080,1.636),(s*.036,-.045,1.651),(s*.038,-.005,1.645),(s*.030,.024,1.622),(s*.014,.010,1.606),(s*.008,-.030,1.604),(s*.009,-.068,1.600),(s*.012,-.094,1.612)],.0011,None,8,12,True))
path.append(tube('p',[(-.036,-.045,1.651),(-.016,-.05,1.633),(0,-.05,1.628),(.016,-.05,1.633),(.036,-.045,1.651)],.0009,None,8,10,True))
join('mind_path',path)
MATZ=min(v.co.z for v in me2.vertices)+.006
exec(open(__file__.replace('seated.py','yogi.py')).read())
print('OBJ',{o.name:len(o.data.polygons) for o in S.objects if o.type=='MESH'})
if MODE=='preview':
    studio(); keep=WEAR+['seated']
    for o in S.objects:
        if o.type=='MESH': o.hide_render=o.name not in keep
    S.cycles.samples=40; S.cycles.use_denoising=True; S.render.resolution_x=S.render.resolution_y=800; S.world.node_tree.nodes['Background'].inputs[1].default_value=.42
    c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); S.collection.objects.link(o); S.camera=o
    for i,(l,t,f) in enumerate((((.45,-2.6,1.45),(0,-.1,1.17),70),((.28,-.75,1.60),(0,-.05,1.56),70),((-1.2,-1.3,1.35),(0,-.1,1.12),70))):
        c.lens=f; o.location=l; o.rotation_euler=(Vector(l)-Vector(t)).to_track_quat('Z','Y').to_euler(); S.render.filepath=OUT.replace('.png',f'{i}.png'); bpy.ops.render.render(write_still=True)
else:
    import os; os.makedirs(OUT,exist_ok=True); studio(); bake_yogi(OUT,int(A[4]) if len(A)>4 else 96)
    for n in('seated','clothes','mat'): [bpy.data.objects[n].data.color_attributes.remove(c) for c in list(bpy.data.objects[n].data.color_attributes)]
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=OUT+'/raw.glb',use_selection=True,export_materials='NONE',export_normals=True,export_yup=True,export_vertex_color='ACTIVE',export_cameras=False,export_lights=False); print('DONE')
