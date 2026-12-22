"""Glass body with organs and the two nerve systems.
 blender -b --disable-autoexec -P blender/body.py -- <human_base_meshes_bundle.blend> preview out.png
 blender -b --disable-autoexec -P blender/body.py -- <human_base_meshes_bundle.blend> export <dir> [samples]
Body and bones: Blender Studio Human Base Meshes (CC0). Brain, heart, airways, liver, stomach, bowel, kidneys and glands: real body scans from BodyParts3D
(c) The Database Center for Life Science, CC BY 4.0 (credit it on every page that shows them). Set BP3D=<folder of FJ*.obj files>,
unzipped from partof_BP3D_4.0_obj_99.zip at dbarchive.biosciencedbc.jp/en/bodyparts3d, plus FJ1793 1794 1837-1840 2428 from the isa_ zip. The other organs and the nerves are ours: simplified, not for diagnosis.
Metres, z up, the figure faces -y, its left side is +x."""
import bpy, sys, os, math, random
import numpy as np
from math import sin, cos, pi
from mathutils import Vector, Matrix, noise
A=sys.argv[sys.argv.index('--')+1:]; SRC,MODE,OUT=A[:3]
random.seed(2); bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
with bpy.data.libraries.load(SRC) as (a,b):
    b.objects=['GEO-body_male_realistic']; b.collections=['Skeleton - Realistic']
body=b.objects[0]; S.collection.objects.link(body); body.location=(0,0,0); S.collection.children.link(b.collections[0])
bones=[o for o in b.collections[0].all_objects if o.type=='MESH' and any(k in o.name for k in('spine_','ripcage','sacral','clavicle','skull','jaw','mandible','teeth'))]; print('PARTS',[o.name for o in b.collections[0].all_objects if o.type=='MESH'][:60])
for o in bones+[body]:
    for m in o.modifiers:
        if m.type=='MULTIRES': m.levels=1 if o is body else 0
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
def flat(o):
    e=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(e); me.transform(o.matrix_world); return me
def rgb(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in(1,3,5))+(1,)
def mat(n,c,c2,scale=30,rough=.35,bump=.2,veins=0,vc='#a8322f',ao_d=.02,vs=60):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links; p=N['Principled BSDF']; p.inputs['Roughness'].default_value=rough
    g=N.new('ShaderNodeNewGeometry'); t=N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=5; L.new(g.outputs['Position'],t.inputs['Vector'])
    r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.65; r.color_ramp.elements[0].color=rgb(c2); r.color_ramp.elements[1].color=rgb(c); L.new(t.outputs['Fac'],r.inputs[0])
    ao=N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=ao_d; ao.samples=6; mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.3; mr.inputs[2].default_value=.95; mr.inputs[3].default_value=.26; mr.inputs[4].default_value=1; L.new(ao.outputs['AO'],mr.inputs[0])
    x=N.new('ShaderNodeVectorMath'); x.operation='SCALE'; top=r.outputs[0]
    if veins:      # fine branching blood vessels: thin edges between warped cells, broken up so they do not look like a net
        w=N.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value=vs*.7; w.inputs['Detail'].default_value=3; L.new(g.outputs['Position'],w.inputs['Vector'])
        a=N.new('ShaderNodeVectorMath'); a.operation='SCALE'; a.inputs['Scale'].default_value=1.1/vs; L.new(w.outputs['Color'],a.inputs[0]); b2=N.new('ShaderNodeVectorMath'); L.new(g.outputs['Position'],b2.inputs[0]); L.new(a.outputs[0],b2.inputs[1])
        for sc,wd,am in((vs,.035,1),(vs*2.3,.05,.6)):
            v=N.new('ShaderNodeTexVoronoi'); v.feature='DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value=sc; L.new(b2.outputs[0],v.inputs['Vector'])
            e=N.new('ShaderNodeMapRange'); e.interpolation_type='SMOOTHSTEP'; e.inputs[1].default_value=0; e.inputs[2].default_value=wd; e.inputs[3].default_value=veins*am; e.inputs[4].default_value=0; L.new(v.outputs['Distance'],e.inputs[0])
            q=N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=sc*.55; L.new(g.outputs['Position'],q.inputs['Vector']); k=N.new('ShaderNodeMapRange'); k.inputs[1].default_value=.42; k.inputs[2].default_value=.62; L.new(q.outputs['Fac'],k.inputs[0])
            z=N.new('ShaderNodeMath'); z.operation='MULTIPLY'; L.new(e.outputs[0],z.inputs[0]); L.new(k.outputs[0],z.inputs[1])
            mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; L.new(z.outputs[0],mx.inputs[0]); L.new(top,mx.inputs[6]); mx.inputs[7].default_value=rgb(vc); top=mx.outputs[2]
    L.new(top,x.inputs[0]); L.new(mr.outputs[0],x.inputs['Scale']); L.new(x.outputs[0],p.inputs['Base Color'])
    b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=.002; L.new(t.outputs['Fac'],b.inputs['Height']); L.new(b.outputs[0],p.inputs['Normal']); return m
M=dict(brain=mat('brain','#ecc3b4','#dda293',34,.32,.12,.75,'#a53a38',.007,46),cerebellum=mat('cerebellum','#dba491','#c98978',60,.4,.2,0,ao_d=.004),stem=mat('stem','#f0dcc4','#e2c4a8',40,.4,.1,0,ao_d=.006),gall=mat('gall','#6f8a4a','#557038',40),heart=mat('heart','#b8463c','#94322d',30,.26,.25,.16,'#e0b277',.016,34),vessel=mat('vessel','#d0604f','#b8463c',30),pulm=mat('pulm','#a58aa0','#8d7390',30),vein=mat('vein','#7286a4','#5f7393',30),coron=mat('coron','#c2453a','#a8332f',30),lungs=mat('lungs','#e6b0a6','#d3928a',38,.45,.2,.4,'#8a5654',.02,80),airway=mat('airway','#efd9cc','#dcbcae',40,.4,.2,0,ao_d=.01),liver=mat('liver','#9c4234','#7f3029',26,.2,.12,0,ao_d=.012),
 stomach=mat('stomach','#e9a38e','#d98873',24,.3,.12,.7,'#a83a34',.02,34),gut=mat('gut','#eeb09c','#e09684',40,.28,.1,.6,'#b04840',.010,70),colon=mat('colon','#d9927c','#c67b68',34,.32,.12,.6,'#9c3b34',.010,52),kidney=mat('kidney','#96402f','#7a3027',26,.25,.15,.35,'#5c1f1c',.015,60),adrenal=mat('adrenal','#f7b23c','#e8942a',40),bone=mat('bone','#f3ead9','#dccdb4',30,.6),eye=mat('eye','#ffffff','#f4eeee',10,.15,0))
nt=M['cerebellum'].node_tree; N=nt.nodes; L=nt.links; p=N['Principled BSDF']; old=p.inputs['Base Color'].links[0].from_socket       # its fine leaves are thinner than our skin, so paint them
g=N.new('ShaderNodeNewGeometry'); w=N.new('ShaderNodeTexWave'); w.bands_direction='Z'; w.inputs['Scale'].default_value=95; w.inputs['Distortion'].default_value=2.2; w.inputs['Detail'].default_value=1; w.inputs['Detail Scale'].default_value=.6; L.new(g.outputs['Position'],w.inputs['Vector'])
k=N.new('ShaderNodeMapRange'); k.inputs[1].default_value=0; k.inputs[2].default_value=.45; k.inputs[3].default_value=.52; k.inputs[4].default_value=1; L.new(w.outputs['Fac'],k.inputs[0]); x=N.new('ShaderNodeVectorMath'); x.operation='SCALE'; L.new(old,x.inputs[0]); L.new(k.outputs[0],x.inputs['Scale']); L.new(x.outputs[0],p.inputs['Base Color'])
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
skl=[q for q in bs if any(k in q.name for k in('skull','jaw','mandible','teeth'))]; bone=join('bones',[q for q in bs if q not in skl]); skull=join('skull',skl); print('SKULL',[np.round(x,3).tolist() for x in bb(skull)])
for c in list(S.collection.children): S.collection.children.unlink(c)
# ---- organs ----
SC=os.environ['BP3D']; HI={}
head=lambda v:(v[0]*.88,-.101+(v[1]+.152)*.88,1.571+(v[2]-1.518)*.88)          # their eye sits on our eye
chest=lambda v:(.022+(v[0]-.0215)*.8,-.055+(v[1]+.123)*.8,1.205+(v[2]-1.222)*.8)
belly=lambda v:(v[0]*.88,-.106+(v[1]+.202)*.80,1.150+(v[2]-1.183)*.82)
def scan(name,parts,fit,voxel,tris,smooth=4,clip=None):
    """parts: [(material, [file ids])]. One sealed skin per part; keeps a fine copy in HI for the bake, returns the light one."""
    hi=[];lo=[]; tot=0
    for k,(m,ids,*vx) in enumerate(parts):
        V=[];F=[]
        for i in ids:
            n=len(V)
            for l in open(f'{SC}/{i}.obj'):
                if l[:2]=='v ': V.append(fit([float(x)/1000 for x in l.split()[1:4]]))
                elif l[:2]=='f ': F.append([int(x.split('/')[0])-1+n for x in l.split()[1:]])
        if clip: V=[clip(q) for q in V]
        o=ob(f'{name}{k}',V,F,m); bpy.context.view_layer.objects.active=o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
        o.data.remesh_voxel_size=vx[0] if vx else voxel; bpy.ops.object.voxel_remesh()
        d=o.modifiers.new('s','SMOOTH'); d.factor=.5; d.iterations=1 if vx else smooth; bpy.ops.object.modifier_apply(modifier='s'); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); 
        if not o.data.materials: o.data.materials.append(M[m])
        if name in('liver','kidneys','adrenals'): crumbs(o)
        hi.append(o)
    tot=sum(len(p.vertices)-2 for o in hi for p in o.data.polygons)
    for o in hi:
        c=o.copy(); c.data=o.data.copy(); S.collection.objects.link(c); lo.append(c); light(c,min(1,2.4*tris/tot))
    peel(lo); left=sum(len(p.vertices)-2 for c in lo for p in c.data.polygons)
    for c in lo: light(c,min(1,tris/left))
    h=join(name+'_hi',hi); h.hide_render=True; HI[name]=h; print('SCAN',name,tot,'->',sum(len(o.data.polygons) for o in lo),[round(x,3) for x in bb(h)[0]],[round(x,3) for x in bb(h)[1]]); return lo
def crumbs(o):
    """drop loose bits smaller than a fifth of the biggest piece"""
    import bmesh; m=bmesh.new(); m.from_mesh(o.data); seen=set(); G=[]
    for v in m.verts:
        if v in seen: continue
        st=[v]; g=[]; seen.add(v)
        while st:
            a=st.pop(); g.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b not in seen: seen.add(b); st.append(b)
        G.append(g)
    big=max(len(g) for g in G); bad=[v for g in G if len(g)<big*.2 for v in g]; print('CRUMBS',o.name,[len(g) for g in G][:9],len(bad)); bmesh.ops.delete(m,geom=bad,context='VERTS'); m.to_mesh(o.data); m.free()
def light(c,k):
    bpy.context.view_layer.objects.active=c; d=c.modifiers.new('d','DECIMATE'); d.ratio=k; bpy.ops.object.modifier_apply(modifier='d')
def peel(obs):
    """drop the faces nobody can see (inside the brain and heart), so the triangles and the texture go to the outside"""
    from mathutils.bvhtree import BVHTree
    V=[];F=[]
    for o in obs: n=len(V); V+=[v.co.copy() for v in o.data.vertices]; F+=[tuple(i+n for i in p.vertices) for p in o.data.polygons]
    T=BVHTree.FromPolygons(V,F); D=[Vector((cos(i*2.39996)*math.sqrt(1-z*z),sin(i*2.39996)*math.sqrt(1-z*z),z)) for i in range(34) for z in[1-(2*i+1)/34]]
    for o in obs:
        bad=[]
        for p in o.data.polygons:
            c=p.center+p.normal*.0004
            if all(T.ray_cast(c,d,.3)[0] for d in D if d.dot(p.normal)>.12): bad.append(p.index)
        b=set(bad); import bmesh; m=bmesh.new(); m.from_mesh(o.data); m.faces.ensure_lookup_table(); bmesh.ops.delete(m,geom=[m.faces[i] for i in b],context='FACES'); m.to_mesh(o.data); m.free(); print('PEEL',o.name,len(bad),'of',len(bad)+len(o.data.polygons))
def names(*w):
    if not hasattr(names,'t'):
        names.t={}
        for l in open(os.path.join(SC,'..','partof_element_parts.txt')):
            q=l.rstrip('\n').split('\t')
            if len(q)>2: names.t.setdefault(q[1],set()).add(q[2])
    return set().union(*[names.t[x] for x in w])
def fold(p,q,s):
    w=noise.noise_vector(p*2.1+Vector((s*9,0,0)))*.62; n=noise.noise((p+w)*3.6+Vector((s,3,1))); g=abs(sin(n*8.5)); return q*(1+.075*(g**.6-.55))
def hemi(s):
    def fn(p,q):
        q=fold(p,q,s)
        if q.x*s<-.012: q.x=-.012*s+(q.x+.012*s)*.12
        q.z*=1-.18*(p.z<0); return q
    return fn
B=(0,-.030,1.607)
inner=names('ventricular system of brain','diencephalon')|{'FJ1750','FJ1751'}
br=scan('brain',[('brain',sorted(names('left cerebral hemisphere')-inner)+['FJ1837','FJ1839','FJ1793']),('brain',sorted(names('right cerebral hemisphere')-inner)+['FJ1838','FJ1840','FJ1794']),('cerebellum',['FJ1781','FJ1830'],.0006),('stem',['FJ1769','FJ1831','FJ1775','FJ1822','FJ1770','FJ1817'])],head,.00085,36000,3)
low=[v.co for v in HI['brain'].data.vertices]; z0=min(v.z for v in low); e=[v for v in low if v.z<z0+.004]; e=sum(e,Vector())/len(e); print('CORD',[round(x,3) for x in e])
br+=[tube('cord',[(e.x,e.y-.004,z0+.02),(e.x,e.y,z0+.003),(0,.014,1.49),(0,.026,1.40),(0,.040,1.28),(0,.050,1.16),(0,.036,1.04),(0,.026,.96)],lambda t,a:.0045+.0030*max(0,1-t*5),'stem',12)]
br+=[tube('optic',[(s*.0305,-.0905,1.5715),(s*.026,-.075,1.574),(s*.014,-.054,1.579),(s*.004,-.044,1.581)],.0021,'stem',10) for s in(-1,1)]
c=[o.copy() for o in br[-3:]]
for o in c: o.data=o.data.copy(); S.collection.objects.link(o)
HI['brain']=join('brain_hi',[HI['brain']]+c)
join('brain',br,B)
join('eyes',[ball('e',(s*.0315,-.101,1.571),(.0118,)*3,'eye',None,24,16) for s in(-1,1)],(0,-.101,1.571))
H=(.018,-.055,1.205)
cor=names('right coronary artery','left coronary artery')
DESC=[(.022,-.022,1.272),(.025,-.008,1.25),(.022,.008,1.20),(.012,.016,1.10),(.004,.018,.96)]
CAR=[[(.018,-.036,1.270),(.020,-.040,1.34),(.026,-.030,1.42),(.028,-.026,1.50),(.018,-.02,1.56)],[(.004,-.046,1.268),(-.014,-.040,1.32),(-.024,-.030,1.40),(-.028,-.026,1.50),(-.018,-.02,1.56)]]
he=scan('heart',[('heart',['FJ2428','FJ2438','FJ2439']),('vessel',['FJ3413','FJ3411']),('pulm',['FJ2966','FJ2924','FJ3019']),('vein',['FJ3645']),('coron',sorted(cor),.0005)],chest,.0008,20000,3)
more=[tube('vc',[(-.007,-.049,1.264),(-.011,-.047,1.30),(-.026,-.040,1.34),(-.034,-.030,1.42)],lambda t,a:.0085-.0045*t,'vein',12)]+[tube('ao',DESC,lambda t,a:.0098-.002*t,'vessel',14)]+[tube('ca',P,lambda t,a:.0052-.0024*t,'vessel',10) for P in CAR]
c=[o.copy() for o in more]
for o in c: o.data=o.data.copy(); S.collection.objects.link(o)
HI['heart']=join('heart_hi',[HI['heart']]+c); join('heart',he+more,H)
def lung(s):
    def fn(p,q):
        t=(p.z+1)/2; k=1.08-.62*t**2.4; q=Vector((q.x*k,q.y*k,q.z))
        if q.x*s<-.02: q.x=-.02*s+(q.x+.02*s)*.35     # hollow side, toward the heart
        q.z+=.022*(1-(p.x**2+p.y**2))*(p.z<-.3)          # dome where the diaphragm sits
        for z0 in((.12,) if s>0 else(.3,-.12)): q*=1-.05*math.exp(-((p.z-z0+.45*p.y)/.035)**2)
        return q
    return fn
Lc=(0,-.018,1.235)
join('lungs',[ball('l',(s*.082,-.018,1.232),(.056,.074,.118),'lungs',lung(s),64,56) for s in(-1,1)],Lc)
air=scan('airway',[('airway',sorted(names('tracheobronchial tree')))],chest,.0006,15000,2)+[tube('tr',[(.004,-.033,1.33),(.002,-.042,1.37),(0,-.049,1.42),(0,-.05,1.455)],lambda t,a:.0088+.0008*sin(t*75),'airway',18,16)]
c=air[-1].copy(); c.data=c.data.copy(); S.collection.objects.link(c); HI['airway']=join('airway_hi',[HI['airway'],c]); join('airway',air,Lc)
V=(-.04,-.045,1.095)
join('liver',scan('liver',[('liver',['FJ2816']+['FJ%d'%i for i in range(2818,2825)]),('gall',['FJ2817'])],belly,.0019,5000,16),V)
T=(.05,-.045,1.085)
join('stomach',scan('stomach',[('stomach',['FJ2564','FJ2563'])],belly,.0011,5000,5,lambda q:(q[0],q[1],min(q[2],1.33))),T)
K=(0,.028,1.045)
back=lambda v:(lambda q:(q[0],q[1]+.040,q[2]+.010))(belly(v))
ren=[tube('ra',P,r,m,10) for s,z in((1,1.040),(-1,1.022)) for P,r,m in(([(s*.004,.018,z+.012),(s*.022,.016,z+.010),(s*.040,.024,z+.004),(s*.052,.027,z)],.0030,'vessel'),([(s*-.006,.010,z+.006),(s*.018,.010,z+.004),(s*.038,.018,z-.003),(s*.052,.025,z-.006)],.0040,'vein'))]
rc=[o.copy() for o in ren]
for o in rc: o.data=o.data.copy(); S.collection.objects.link(o)
join('kidneys',scan('kidneys',[('kidney',sorted(names('left kidney','right kidney')))],back,.0009,4500,4)+ren,K)
HI['kidneys']=join('kidneys_hi2',[HI['kidneys']]+rc)
join('adrenals',scan('adrenals',[('adrenal',sorted(names('left adrenal gland','right adrenal gland')))],back,.0006,2600,3),(0,.024,1.09))
G=(0,-.05,.935)
join('colon',scan('colon',[('colon',['FJ2566','FJ2567','FJ2568','FJ2569','FJ2570','FJ2571','FJ2572','FJ2599'])],belly,.0009,15000,2),G)
join('gut',scan('gut',[('gut',sorted(names('small intestine')-{'FJ2599'}-names('mesentery of small intestine')))],belly,.0009,24000,4),G)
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
for o,k in((sk,26000),(bone,16000),(skull,9000)):     # light enough for phones
    n=sum(len(p.vertices)-2 for p in o.data.polygons); d=o.modifiers.new('d','DECIMATE'); d.ratio=min(1,k/n); bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='d'); print('LIGHT',o.name,n,'->',len(o.data.polygons))
S.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
for d in p.devices: d.use=d.type=='METAL'
S.cycles.device='GPU'; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.9,.93,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.75; S.world=w
def area(loc,e,sz,c):
    l=bpy.data.lights.new('a','AREA'); l.energy=e; l.size=sz; l.color=c; o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(Vector(loc)-Vector((0,0,1.2))).to_track_quat('Z','Y').to_euler(); S.collection.objects.link(o)
area((-.9,-1.6,2.1),34,.7,(1,.95,.9)); area((1.4,-.6,1.4),9,.8,(.8,.9,1)); area((.3,1.3,1.6),12,.6,(1,.9,.85))
ORG=['brain','eyes','heart','lungs','airway','liver','stomach','kidneys','adrenals','colon','gut','bones','skull']
if MODE=='preview':
    sk.hide_render=True; bpy.data.objects['skull'].hide_render=True
    for n in HI: HI[n].hide_render=False; bpy.data.objects[n].hide_render=True
    for n,c in(('nerves_stress',(1,.35,.05,1)),('nerves_rest',(.05,.8,.6,1))):
        m=bpy.data.materials.new(n); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=c; bpy.data.objects[n].data.materials.clear(); bpy.data.objects[n].data.materials.append(m)
    S.render.film_transparent=False; S.render.resolution_x=800; S.render.resolution_y=1000; S.cycles.samples=40; S.cycles.use_denoising=True
    cd=bpy.data.cameras.new('c'); cd.lens=70; cam=bpy.data.objects.new('c',cd); S.collection.objects.link(cam); S.camera=cam
    for i,(loc,to,cd.lens) in enumerate((((.0,-2.5,1.27),(0,-.02,1.23),70),((-.8,.05,1.60),(0,-.03,1.60),110),((0,-1.3,1.0),(0,-.05,.98),85),((.0,-1.1,1.25),(.0,-.05,1.215),100))):
        cam.location=loc; cam.rotation_euler=(Vector(loc)-Vector(to)).to_track_quat('Z','Y').to_euler(); bpy.data.objects['bones'].hide_render=bpy.data.objects['lungs'].hide_render=(i in(2,3)); S.render.filepath=OUT.replace('.png',f'{i}.png'); bpy.ops.render.render(write_still=True)
else:
    import time; os.makedirs(OUT,exist_ok=True); SMP=int(A[3]) if len(A)>3 else 160
    def sel(n):
        bpy.ops.object.select_all(action='DESELECT')
        for x in n: bpy.data.objects[x].select_set(True)
        bpy.context.view_layer.objects.active=bpy.data.objects[n[0]]
    for n in ORG:
        d=bpy.data.objects[n].data
        while d.uv_layers: d.uv_layers.remove(d.uv_layers[0])
        d.uv_layers.new(name='UVMap')
    ORG=[n for n in ORG if n not in('bones','skull')]      # drawn as pale glass, they need no texture
    sel(ORG); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(80),island_margin=.0016,margin_method='FRACTION'); bpy.ops.object.mode_set(mode='OBJECT')
    for n in ORG+['bones','skull','nerves_stress','nerves_rest','body']: assert bpy.data.objects.get(n),n
    # cut away what is never seen
    bpy.ops.object.select_all(action='SELECT')
    for h in HI.values(): h.select_set(False)
    bpy.ops.export_scene.gltf(filepath=OUT+'/raw.glb',use_selection=True,export_materials='NONE',export_normals=True,export_yup=True,export_cameras=False,export_lights=False)
    sk.hide_render=True; bpy.data.objects['bones'].hide_render=bpy.data.objects['skull'].hide_render=True; bpy.data.objects['nerves_stress'].hide_render=True; bpy.data.objects['nerves_rest'].hide_render=True
    z=2048; img=bpy.data.images.new('o',z,z,float_buffer=True)
    for m in M.values(): nd=m.node_tree.nodes.new('ShaderNodeTexImage'); nd.image=img; m.node_tree.nodes.active=nd
    S.cycles.samples=SMP; S.cycles.use_denoising=False; S.render.bake.margin=3; t=time.time()
    # each organ is baked alone, so it is not black where another one touches it
    for n in ORG:
        for x in ORG: bpy.data.objects[x].hide_render=(x!=n)
        S.render.bake.use_clear=(n==ORG[0]); h=HI.get(n)
        if h: h.hide_render=False; sel([n,h.name]); bpy.ops.object.bake(type='COMBINED',use_selected_to_active=True,cage_extrusion=.0022,max_ray_distance=.006); h.hide_render=True; print('BAKE',n,flush=True)
        else: sel([n]); bpy.ops.object.bake(type='COMBINED')
    exec(open(__file__.replace('body.py','bake.py')).read().split('import numpy as np')[1].split("for mode in")[0].replace('S.render','S.render')); fill(img,z)
    S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGB'; img.save_render(OUT+'/organs.png',scene=S); print('BAKED organs',round(time.time()-t,1))
print('TRIS',{o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type=='MESH'})
