"""Glass body with organs and the two nerve systems.
 blender -b --disable-autoexec -P blender/body.py -- <human_base_meshes_bundle.blend> preview out.png
 blender -b --disable-autoexec -P blender/body.py -- <human_base_meshes_bundle.blend> export <dir> [samples]
Body and bones: Blender Studio Human Base Meshes (CC0). Organs and nerves are ours: simplified, not for diagnosis.
Metres, z up, the figure faces -y, its left side is +x."""
import bpy, sys, math, random
import numpy as np
from math import sin, cos, pi
from mathutils import Vector, Matrix, noise
A=sys.argv[sys.argv.index('--')+1:]; SRC,MODE,OUT=A[:3]
random.seed(2); bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
with bpy.data.libraries.load(SRC) as (a,b):
    b.objects=['GEO-body_male_realistic']; b.collections=['Skeleton - Realistic']
body=b.objects[0]; S.collection.objects.link(body); body.location=(0,0,0); S.collection.children.link(b.collections[0])
bones=[o for o in b.collections[0].all_objects if o.type=='MESH' and any(k in o.name for k in('spine_','ripcage','sacral','clavicle'))]
for o in bones+[body]:
    for m in o.modifiers:
        if m.type=='MULTIRES': m.levels=1 if o is body else 0
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
def flat(o):
    e=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(e); me.transform(o.matrix_world); return me
def rgb(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in(1,3,5))+(1,)
def mat(n,c,c2,scale=30,rough=.35,bump=.2,sss=.0):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links; p=N['Principled BSDF']; p.inputs['Roughness'].default_value=rough
    g=N.new('ShaderNodeNewGeometry'); t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=5; L.new(g.outputs['Position'],t.inputs['Vector'])
    r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.65; r.color_ramp.elements[0].color=rgb(c2); r.color_ramp.elements[1].color=rgb(c); L.new(t.outputs['Fac'],r.inputs[0])
    ao=N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.02; ao.samples=6; mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.3; mr.inputs[2].default_value=.95; mr.inputs[3].default_value=.35; mr.inputs[4].default_value=1; L.new(ao.outputs['AO'],mr.inputs[0])
    x=N.new('ShaderNodeVectorMath'); x.operation='SCALE'; L.new(r.outputs[0],x.inputs[0]); L.new(mr.outputs[0],x.inputs['Scale']); L.new(x.outputs[0],p.inputs['Base Color'])
    b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=.002; L.new(t.outputs['Fac'],b.inputs['Height']); L.new(b.outputs[0],p.inputs['Normal']); return m
M=dict(brain=mat('brain','#f0b3a6','#dc8f86',40),heart=mat('heart','#d8453f','#a82730',28),vessel=mat('vessel','#d85a50','#b03a3c',30),lungs=mat('lungs','#f2a79c','#dd8580',45,.5,.4),liver=mat('liver','#a8483a','#86342c',22,.25),
 stomach=mat('stomach','#eb9a80','#d57a66',26),gut=mat('gut','#f0a68c','#dc8470',34),colon=mat('colon','#d98672','#bd6a5c',30),kidney=mat('kidney','#a5483f','#8a3833',30),adrenal=mat('adrenal','#f7b23c','#e8942a',40),bone=mat('bone','#f3ead9','#dccdb4',30,.6),eye=mat('eye','#ffffff','#f4eeee',10,.15,0))
def ob(name,v,f,m=None,uv=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(q) for q in v],[],f); me.update(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me); S.collection.objects.link(o)
    if m: me.materials.append(M[m])
    if uv:
        u=me.uv_layers.new(name='UVMap'); 
        for l in me.loops: u.data[l.index].uv=uv[l.vertex_index]
    return o
def ball(name,c,r,m,fn=None,nu=48,nv=32,rot=None):
    v=[Vector((0,0,-1))];f=[]
    for i in range(1,nv):
        ph=-pi/2+pi*i/nv
        for j in range(nu): a=2*pi*j/nu; v.append(Vector((cos(ph)*cos(a),cos(ph)*sin(a),sin(ph))))
    v.append(Vector((0,0,1))); T=len(v)-1
    for j in range(nu): f.append((0,1+(j+1)%nu,1+j)); f.append((T,1+(nv-2)*nu+j,1+(nv-2)*nu+(j+1)%nu))
    for i in range(nv-2):
        for j in range(nu): a=1+i*nu;k=(j+1)%nu; f.append((a+j,a+k,a+nu+k,a+nu+j))
    w=[]
    for p in v:
        q=Vector((p.x*r[0],p.y*r[1],p.z*r[2]))
        if fn: q=fn(p,q)
        if rot: q=rot@q
        w.append(q+Vector(c))
    return ob(name,w,f,m)
def spline(P,n=10):
    P=[Vector(p) for p in P]; Q=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; o=[]
    for i in range(1,len(Q)-2):
        for k in range(n):
            t=k/n;a,b,c,d=Q[i-1:i+3]; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o+[P[-1]]
def tube(name,P,rad,m,seg=10,n=10,uvs=None,smooth=True):
    """rad: number or function(t 0..1, angle). uv.x = metres from the start, uv.y = t"""
    C=spline(P,n) if smooth else [Vector(p) for p in P]; v=[];f=[];uv=[]; N=len(C); up=Vector((.13,.97,.2)).normalized(); L=0
    for i,c in enumerate(C):
        t=(C[min(i+1,N-1)]-C[max(i-1,0)]).normalized(); up=(up-t*up.dot(t)).normalized(); s=t.cross(up)
        if i: L+=(c-C[i-1]).length
        for j in range(seg):
            a=2*pi*j/seg; r=rad(i/(N-1),a) if callable(rad) else rad; v.append(c+(up*cos(a)+s*sin(a))*r); uv.append((L,i/(N-1)))
    for i in range(N-1):
        for j in range(seg): k=(j+1)%seg; f.append((i*seg+j,i*seg+k,(i+1)*seg+k,(i+1)*seg+j))
    f+=[tuple(range(seg))[::-1],tuple((N-1)*seg+j for j in range(seg))]
    return ob(name,v,f,m,uv if uvs else None)
def join(name,obs,c=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    if len(obs)>1: bpy.ops.object.join()
    o=obs[0]; o.name=name; o.data.name=name
    if c: o.data.transform(Matrix.Translation(-Vector(c))); o.location=c
    return o
# ---- bones: fit the skeleton to the body ----
bm=[]
for o in bones: me=flat(o); q=bpy.data.objects.new('b_'+o.name,me); bm.append((o.name,q))
def bb(q): a=np.empty(len(q.data.vertices)*3); q.data.vertices.foreach_get('co',a); a=a.reshape(-1,3); return a.min(0),a.max(0)
for n,q in bm:
    if any(k in n for k in('skull','ripcage','sacral','l5','c1')): print('BONE',n,[np.round(x,3).tolist() for x in bb(q)])
lo=np.min([bb(q)[0] for n,q in bm],0); hi=np.max([bb(q)[1] for n,q in bm],0); print('BONES',lo.round(3),hi.round(3))
off=Vector((-(lo[0]+hi[0])/2,.012,-.088))   # the skeleton stands a little taller than the body
bs=[]
for n,q in bm:
    q.data.transform(Matrix.Translation(off)); q.data.materials.clear(); q.data.materials.append(M['bone']); q.data.polygons.foreach_set('use_smooth',[True]*len(q.data.polygons)); S.collection.objects.link(q); bs.append(q)
bone=join('bones',bs)
for c in list(S.collection.children): S.collection.children.unlink(c)
# ---- organs ----
def fold(p,q,s):
    w=noise.noise_vector(p*2.1+Vector((s*9,0,0)))*.62; n=noise.noise((p+w)*3.6+Vector((s,3,1))); g=abs(sin(n*8.5)); return q*(1+.075*(g**.6-.55))
def hemi(s):
    def fn(p,q):
        q=fold(p,q,s)
        if q.x*s<-.012: q.x=-.012*s+(q.x+.012*s)*.12
        q.z*=1-.18*(p.z<0); return q
    return fn
B=(0,-.030,1.607)
br=[ball('h',(s*.0265,B[1],B[2]),(.041,.076,.052),'brain',hemi(s),72,56) for s in(-1,1)]
br+=[ball('c',(0,.022,1.565),(.042,.027,.021),'brain',lambda p,q:q*(1+.05*sin(p.z*34)),48,40),tube('stem',[(0,-.012,1.585),(0,-.004,1.56),(0,.004,1.53),(0,.018,1.47),(0,.026,1.40),(0,.040,1.28),(0,.050,1.16),(0,.036,1.04),(0,.026,.96)],lambda t,a:.0045+.0085*max(0,1-t*4.5),'brain',12)]
join('brain',br,B)
join('eyes',[ball('e',(s*.0315,-.101,1.571),(.0118,)*3,'eye',None,24,16) for s in(-1,1)],(0,-.101,1.571))
H=(.018,-.055,1.205)
def hrt(p,q):
    t=(p.z+1)/2; q=Vector((q.x*(.42+.75*t**.8),q.y*(.5+.6*t**.8),q.z)); q.z+=-.010*math.exp(-(p.x/.35)**2)*(p.z>.4)*(p.z-.4)*2; q*=1-.05*math.exp(-((p.x*.8+p.z*.35-.05)/.12)**2); return q
R=Matrix.Rotation(-.62,3,'Y')@Matrix.Rotation(.25,3,'X')
he=[ball('h',H,(.041,.036,.052),'heart',hrt,48,36,R),
 tube('ao',[(.006,-.052,1.235),(.0,-.052,1.275),(.008,-.038,1.298),(.024,-.018,1.292),(.026,.0,1.26),(.022,.012,1.20),(.012,.016,1.10),(.004,.018,.96)],lambda t,a:.0125-.004*t,'vessel',14),
 tube('vc',[(-.022,-.045,1.31),(-.023,-.047,1.27),(-.02,-.05,1.225)],.0095,'vessel',12),tube('ca',[(.012,-.034,1.29),(.02,-.03,1.34),(.026,-.028,1.42),(.028,-.026,1.50),(.018,-.02,1.572)],lambda t,a:.0058-.003*t,'vessel',10),tube('ca',[(.0,-.045,1.29),(-.018,-.034,1.34),(-.026,-.028,1.42),(-.026,-.028,1.42),(-.028,-.026,1.50),(-.018,-.02,1.572)],lambda t,a:.0058-.003*t,'vessel',10)]
join('heart',he,H)
def lung(s):
    def fn(p,q):
        t=(p.z+1)/2; k=1.08-.62*t**2.4; q=Vector((q.x*k,q.y*k,q.z))
        if q.x*s<-.02: q.x=-.02*s+(q.x+.02*s)*.35     # hollow side, toward the heart
        q.z+=.022*(1-(p.x**2+p.y**2))*(p.z<-.3)          # dome where the diaphragm sits
        for z0 in((.12,) if s>0 else(.3,-.12)): q*=1-.05*math.exp(-((p.z-z0+.45*p.y)/.035)**2)
        return q
    return fn
Lc=(0,-.018,1.235)
join('lungs',[ball('l',(s*.082,-.018,1.232),(.056,.074,.118),'lungs',lung(s),64,56) for s in(-1,1)]+
 [tube('tr',[(0,-.05,1.455),(0,-.048,1.40),(0,-.036,1.33),(0,-.026,1.285)],lambda t,a:.0095+.0009*sin(t*110),'bone',16,16)]+[tube('bc',[(0,-.026,1.287),(s*.02,-.022,1.268),(s*.05,-.018,1.245)],lambda t,a:.0075-.003*t,'bone',12) for s in(-1,1)],Lc)
V=(-.04,-.045,1.095)
def liv(p,q):
    t=(p.x+1)/2; q=Vector((q.x,q.y*(1-.45*t),q.z*(1.12-.72*t))); q.z+=.012*t-.01; q.x*=1; return q*(1-.05*math.exp(-((p.x-.35)/.06)**2)*(p.y<0))
ball('liver',V,(.092,.058,.054),'liver',liv,56,40).location=(0,0,0); join('liver',[bpy.data.objects['liver']],V)
T=(.05,-.045,1.085)
def sr(t,a):
    pts=[(0,.007),(.24,.0085),(.36,.026),(.5,.037),(.66,.034),(.82,.024),(.94,.012),(1,.010)]
    for (a0,r0),(a1,r1) in zip(pts,pts[1:]):
        if t<=a1: u=(t-a0)/(a1-a0); u=u*u*(3-2*u); return r0+(r1-r0)*u
    return .01
join('stomach',[tube('s',[(.004,.0,1.32),(.006,.0,1.22),(.012,-.008,1.155),(.052,-.026,1.128),(.07,-.045,1.09),(.052,-.066,1.052),(.012,-.074,1.04),(-.018,-.062,1.045)],sr,'stomach',28,14)],T)
K=(0,.028,1.045)
def kd(s): 
    def fn(p,q): q.x-=s*.012*math.exp(-(p.z/.45)**2)*(-s*p.x>0)*-1*0; q.x+=s*.006*math.exp(-(p.z/.4)**2)*(1 if -s*p.x>.2 else 0); return q
    return fn
join('kidneys',[ball('k',(s*.058,.030,1.04-.008*(s<0)),(.024,.019,.044),'kidney',kd(s),32,28,Matrix.Rotation(-s*.2,3,'Y')) for s in(-1,1)],K)
join('adrenals',[ball('a',(s*.050,.024,1.09-.008*(s<0)),(.019,.009,.0135),'adrenal',lambda p,q:Vector((q.x*(1-.45*max(0,p.z)),q.y,q.z*(1+.5*max(0,p.z)*(1-abs(p.x))))),28,20) for s in(-1,1)],(0,.024,1.09))
G=(0,-.05,.935)
co=[(-.062,-.045,.852),(-.082,-.042,.885),(-.086,-.040,.935),(-.082,-.044,.99),(-.045,-.072,.998),(0,-.082,.982),(.045,-.072,1.0),(.084,-.040,1.012),(.088,-.034,.95),(.084,-.034,.89),(.058,-.036,.855),(.02,-.03,.862),(.0,-.004,.845),(0,.01,.80)]
join('colon',[tube('c',co,lambda t,a:(.0172-.004*t)*(1+.14*abs(sin(t*pi*27))**.6-.05*(cos(a*3)>.8)),'colon',20,22)],G)
P=[(-.018,-.06,1.02),(.01,-.05,1.0)]; rr=random.Random(5)
rows=[(.965,-.052,.052),(.947,-.078,.056),(.929,-.052,.058),(.911,-.08,.056),(.893,-.054,.052),(.875,-.076,.042),(.859,-.055,.03)]
for i,(z,y,w) in enumerate(rows):
    s=1 if i%2 else -1
    for u in(-1,-.5,0,.5,1): P.append((s*u*w+rr.uniform(-.003,.003),y+(.012 if abs(u)==.5 else -.004)+rr.uniform(-.004,.004),z+(.006*(-1)**int(u*2+2))+rr.uniform(-.003,.003)))
P.append((-.05,-.05,.858))
join('gut',[tube('g',P,lambda t,a:.0108*(1+.07*sin(t*260)),'gut',14,8)],G)
# ---- nerves: uv.x = distance travelled ----
def nerves(name,paths,r):
    o=[tube('n',p,lambda t,a,r=r,k=k:r*k*(1-.45*t),None,6,9,True) for p,k in paths]; return join(name,o)
st=[];re=[]
for s in(-1,1):
    ch=lambda z:(s*.021,.030+.012*sin((z-.95)*7),z)
    st.append(([(s*.006,.004,1.56),(s*.012,.012,1.50),ch(1.42),ch(1.33),ch(1.24),ch(1.15),ch(1.06),ch(.97),ch(.88)],1.5))
    st+=[([ch(1.42),(s*.036,-.0,1.48),(s*.045,-.04,1.535),(s*.034,-.088,1.568)],.8),([ch(1.30),(s*.03,-.006,1.27),(.018+s*.012,-.04,1.225)],1),([ch(1.30),(s*.05,.012,1.29),(s*.08,-.01,1.25),(s*.09,-.03,1.2)],.9),
     ([ch(1.15),(s*.04,.034,1.12),(s*.05,.026,1.095)],1.1),([ch(1.36),(s*.08,.01,1.37),(s*.15,0,1.33),(s*.20,.005,1.24),(s*.255,.005,1.12),(s*.31,-.02,.99)],1),([ch(.88),(s*.05,.03,.84),(s*.08,.01,.79),(s*.09,-.0,.74)],1)]
    re+=[([(s*.004,-.002,1.555),(s*.02,-.012,1.51),(s*.030,-.022,1.44),(s*.022,-.022,1.36),(s*.014,-.012,1.28),(s*.012,-.01,1.20),(s*.012,-.02,1.145)],1.5),
     ([(s*.030,-.022,1.44),(s*.026,-.036,1.34),(.018+s*.016,-.05,1.235)],1),([(s*.014,-.012,1.28),(s*.045,-.02,1.265),(s*.082,-.03,1.215)],.9),([(s*.004,-.006,1.575),(s*.016,-.045,1.578),(s*.031,-.088,1.571)],.8)]
st+=[([(-.021,.032,1.15),(-.03,.01,1.13),(-.05,-.02,1.11)],1),([(.021,.032,1.15),(.03,.006,1.12),(.055,-.02,1.09)],1),([(.021,.03,1.06),(.018,-.01,1.0),(.0,-.045,.95)],1),([(-.021,.03,1.06),(-.03,-.01,.99),(-.03,-.05,.92)],1)]
re+=[([(.012,-.02,1.145),(.04,-.05,1.12),(.062,-.075,1.085),(.035,-.092,1.05)],1),([(-.012,-.02,1.145),(-.03,-.06,1.13),(-.06,-.09,1.10)],1),([(.012,-.02,1.145),(.016,-.045,1.07),(.008,-.085,1.0),(.02,-.09,.95),(.0,-.092,.90)],1.1),([(.008,-.085,1.0),(-.03,-.09,.96),(-.04,-.088,.91)],.9),([(.008,-.085,1.0),(.045,-.088,.965),(.05,-.085,.915)],.9)]
nerves('nerves_stress',st,.0021); nerves('nerves_rest',re,.0021)
# ---- body shell: one smooth skin ----
me=flat(body); body.hide_render=True; bpy.data.objects.remove(body); sk=bpy.data.objects.new('body',me); S.collection.objects.link(sk); me.materials.clear(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
for o,k in((sk,26000),(bone,16000)):     # light enough for phones
    n=sum(len(p.vertices)-2 for p in o.data.polygons); d=o.modifiers.new('d','DECIMATE'); d.ratio=min(1,k/n); bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='d'); print('LIGHT',o.name,n,'->',len(o.data.polygons))
S.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
for d in p.devices: d.use=d.type=='METAL'
S.cycles.device='GPU'; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.9,.93,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.75; S.world=w
def area(loc,e,sz,c):
    l=bpy.data.lights.new('a','AREA'); l.energy=e; l.size=sz; l.color=c; o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(Vector(loc)-Vector((0,0,1.2))).to_track_quat('Z','Y').to_euler(); S.collection.objects.link(o)
area((-.9,-1.6,2.1),34,.7,(1,.95,.9)); area((1.4,-.6,1.4),9,.8,(.8,.9,1)); area((.3,1.3,1.6),12,.6,(1,.9,.85))
ORG=['brain','eyes','heart','lungs','liver','stomach','kidneys','adrenals','colon','gut','bones']
if MODE=='preview':
    sk.hide_render=True
    for n,c in(('nerves_stress',(1,.35,.05,1)),('nerves_rest',(.05,.8,.6,1))):
        m=bpy.data.materials.new(n); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=c; bpy.data.objects[n].data.materials.clear(); bpy.data.objects[n].data.materials.append(m)
    S.render.film_transparent=False; S.render.resolution_x=800; S.render.resolution_y=1000; S.cycles.samples=40; S.cycles.use_denoising=True
    cd=bpy.data.cameras.new('c'); cd.lens=70; cam=bpy.data.objects.new('c',cd); S.collection.objects.link(cam); S.camera=cam
    for i,loc in enumerate(((.0,-2.5,1.27),(1.9,-1.6,1.35))):
        cam.location=loc; cam.rotation_euler=(Vector(loc)-Vector((0,-.02,1.23))).to_track_quat('Z','Y').to_euler(); S.render.filepath=OUT.replace('.png',f'{i}.png'); bpy.ops.render.render(write_still=True)
else:
    import os,time; os.makedirs(OUT,exist_ok=True); SMP=int(A[3]) if len(A)>3 else 160
    def sel(n):
        bpy.ops.object.select_all(action='DESELECT')
        for x in n: bpy.data.objects[x].select_set(True)
        bpy.context.view_layer.objects.active=bpy.data.objects[n[0]]
    for n in ORG:
        d=bpy.data.objects[n].data
        while d.uv_layers: d.uv_layers.remove(d.uv_layers[0])
        d.uv_layers.new(name='UVMap')
    sel(ORG); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.002,margin_method='FRACTION'); bpy.ops.object.mode_set(mode='OBJECT')
    for n in ORG+['nerves_stress','nerves_rest','body']: assert bpy.data.objects.get(n),n
    # cut away what is never seen
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=OUT+'/raw.glb',use_selection=True,export_materials='NONE',export_normals=True,export_yup=True,export_cameras=False,export_lights=False)
    sk.hide_render=True; bpy.data.objects['nerves_stress'].hide_render=True; bpy.data.objects['nerves_rest'].hide_render=True
    z=2048; img=bpy.data.images.new('o',z,z,float_buffer=True)
    for m in M.values(): nd=m.node_tree.nodes.new('ShaderNodeTexImage'); nd.image=img; m.node_tree.nodes.active=nd
    S.cycles.samples=SMP; S.cycles.use_denoising=False; S.render.bake.margin=3; t=time.time()
    # each organ is baked alone, so it is not black where another one touches it
    for n in ORG:
        for x in ORG: bpy.data.objects[x].hide_render=(x!=n)
        S.render.bake.use_clear=(n==ORG[0]); sel([n]); bpy.ops.object.bake(type='COMBINED')
    exec(open(__file__.replace('body.py','bake.py')).read().split('import numpy as np')[1].split("for mode in")[0].replace('S.render','S.render')); fill(img,z)
    S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGB'; img.save_render(OUT+'/organs.png',scene=S); print('BAKED organs',round(time.time()-t,1))
print('TRIS',{o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type=='MESH'})
