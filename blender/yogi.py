# exec'd by seated.py. A modern person in Siddhasana: real skin, closed eyes, short hair, shirt with rolled sleeves, chinos, watch, mat, laptop and glasses.
# The owner asked for this on 22 Dec 2026: a working professional, never an ancient sage (no beard, matted hair, beads, tilak or dhoti).
# Needs: sk/me2 (posed body), REST (same vertices, standing), J (joints), tube/ball/join from body.py.
import numpy as np, bmesh
from mathutils.bvhtree import BVHTree
RR=random.Random(4); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
def lin(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in(1,3,5))
def lerp(a,b,t): return tuple(x+(y-x)*t for x,y in zip(a,b))
def paint(o,fn):
    me=o.data; c=me.color_attributes.new('paint','FLOAT_COLOR','POINT'); a=np.ones(len(me.vertices)*4,np.float32)
    for i,v in enumerate(me.vertices): a[i*4:i*4+3]=fn(v,i)
    c.data.foreach_set('color',a); return o
def flatpaint(o,h): c=lin(h) if isinstance(h,str) else h; return paint(o,lambda v,i:c)
dg=bpy.context.evaluated_depsgraph_get(); BV=BVHTree.FromPolygons([v.co for v in me2.vertices],[tuple(p.vertices) for p in me2.polygons])
hit=lambda o,d:BV.ray_cast(Vector(o),Vector(d))[0]
# ---- where hair grows ----
def hairline(y):
    P=[(-.14,1.652),(-.10,1.642),(-.065,1.606),(-.045,1.565),(-.01,1.560),(.02,1.525),(.09,1.480)]
    for (a,p),(b,q) in zip(P,P[1:]):
        if y<b: t=max(0,(y-a)/(b-a)); return p+(q-p)*t
    return 1.48
def scalp(c): return ss(c.z-hairline(c.y),-.004,.006)*(1 if abs(c.x)<.082 or c.z>1.61 else 0)
def lips(c): return ss(1-math.hypot(c.x/.031,(c.z-1.4905)/.0115),-.05,.25)*(c.y<-.11)
def beard(c):
    top=1.500+max(0,abs(c.x)-.030)*1.25; t=ss(top-c.z,-.004,.006)*(c.y<-.035)*ss(c.z,1.432,1.446)
    m=ss(.037-abs(c.x),0,.006)*ss(c.z,1.498,1.502)*(1-ss(c.z,1.514,1.519))*(c.y<-.12)
    return max(t,m)*(1-lips(c))
# ---- closed eyes: a lid over each opening and a lash line ----
lids=[];lash=[]
for s in(-1,1):
    ex,ez=s*.0385,1.5735; ring=[hit((ex+dx,-.4,ez+dz),(0,1,0)) for dx,dz in((-.0165,0),(.0165,0),(0,.0085),(0,-.0085))]; fy=min(q.y for q in ring if q)
    cen=Vector((ex,fy+.0137,ez)); LQ=Matrix.Rotation(s*.36,3,'Z'); lids.append(ball('lid',cen,(.0172,.0122,.0122),None,None,32,20,LQ))     # turned outward like the face; print('T eye',round(fy,3))
    pts=[]
    for k in range(9):
        u=-1+k/4; x=ex+u*.0150; z=ez-.0052*(1-u*u)-.0010; q=(u*.0150/.0172)**2+((z-ez)/.0122)**2; pts.append(cen+LQ@Vector((u*.0150,-.0122*math.sqrt(max(0,1-q))-.0001,z-ez)))
    lash.append(tube('lash',pts,lambda t,a:.0004+.0004*sin(pi*t),None,6,4))
# ---- skin colour ----
BASE,DEEP,RED,PALE,INK=lin('#a9744f'),lin('#7d4c31'),lin('#9c4f3f'),lin('#c08e68'),lin('#1d1613')
def skin(v,i):
    c=v.co; n=noise.noise(c*9)*.5+noise.noise(c*31)*.3; k=lerp(BASE,DEEP,min(1,max(0,.32+n*.55)))
    if c.z>1.44 and c.y<-.05:
        k=lerp(k,RED,.35*math.exp(-((abs(c.x)-.045)**2+(c.z-1.535)**2)/.0005)+.45*math.exp(-(c.x**2+(c.z-1.538)**2)/.00022))
        k=lerp(k,DEEP,.55*math.exp(-(((abs(c.x)-.0385)/.021)**2+((c.z-1.572)/.013)**2)))
    k=lerp(k,lin('#8a4a40'),.8*lips(c)); k=lerp(k,INK,.90*scalp(c)); k=lerp(k,lin('#4a3a33'),.13*beard(c))      # a clean shave
    if c.z<.95 and abs(c.x)>.3 and v.normal.z>.2: k=lerp(k,PALE,.45)                                          # palms
    return k
for o in lids: o.data.materials.clear()
# ---- clothes: taken from the posed body, lifted off the skin, smoothed, creased ----
def cloth(name,keep,lift,extra=(),vox=.0062,it=10):
    bm=bmesh.new(); bm.from_mesh(me2); bm.verts.ensure_lookup_table(); bm.normal_update()
    for v,q in zip(bm.verts,REST): v.co+=v.normal*lift(q)
    bmesh.ops.delete(bm,geom=[bm.verts[i] for i,q in enumerate(REST) if not keep(q)],context='VERTS'); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0); bmesh.ops.triangulate(bm,faces=bm.faces[:]); m=bpy.data.meshes.new(name); bm.to_mesh(m); bm.free(); o=bpy.data.objects.new(name,m); S.collection.objects.link(o)
    if extra: o=join(name,[o]+list(extra))
    for t,kw in(('REMESH',dict(mode='VOXEL',voxel_size=vox)),('SMOOTH',dict(factor=.6,iterations=it))):
        m=o.modifiers.new(t,t); [setattr(m,k,v) for k,v in kw.items()]; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=t)
    return o
def crease(o,fn,gap=.0055):
    N=[v.normal.copy() for v in o.data.vertices]; D=[]
    for v,n in zip(o.data.vertices,N): d=fn(v.co); D.append(d); v.co+=n*d
    m=o.modifiers.new('s','SMOOTH'); m.factor=.5; m.iterations=6; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='s')
    for v in o.data.vertices:       # never let skin come through
        q,n,_,dist=BV.find_nearest(v.co)
        if q and (v.co-q).dot(n)<gap and dist<.03: v.co=q+n*gap
    return D
rid=lambda c,o,k=2.2:max(0,1-abs(noise.noise(Vector(c)+Vector((o,0,0))))*k)
AX={k:(J['thigh'+k][0],J['shin'+k][0],J['foot'+k][0]) for k in('L','R')}
def leg(c):      # creases run along the thigh, bunch behind the knee and at the hip
    h,k,f=AX['L' if c.x>0 else 'R']; best=None
    for i,(a,b) in enumerate(((h,k),(k,f))):
        d=b-a; t=min(1.1,max(-.1,(c-a).dot(d)/d.length_squared)); o=c-a-d*t
        if best is None or o.length<best[0]: best=(o.length,t,o,i)
    _,t,o,i=best; g=math.atan2(o.z,o.y+.0001); q=rid((t*1.8+g*.5,g*1.9,2*i),1 if c.x>0 else 7); q2=rid((t*4.2,g*.8,2*i),11); bend=ss(t,.62,.95) if i==0 else 1-ss(t,.05,.30)
    return .0060*q**3+.0034*q2**2*bend*(1-ss(t,.35,.6) if i==1 else 1)-.0010
tr=cloth('trousers',lambda q:.118<q.z<.985 and abs(q.x)<.215,lambda q:.0105+.005*ss(.55,q.z,.2),[ball('lap',(0,-.055,.822),(.170,.085,.042),None,None,40,24),ball('gusset',(.095,-.115,.768),(.055,.045,.022),None,None,40,24)],.0062,18)
dt=crease(tr,leg); T1,T2=lin('#b59c78'),lin('#8d7655')
paint(tr,lambda v,i:lerp(T1,T2,min(1,max(0,.45-dt[i]*70+noise.noise(v.co*20)*.18))))
def torso(c):    # soft pulls from the armpits, folds above the waist
    ax=abs(c.x)
    if ax>.185 and c.z<1.33: return .0062*rid((c.z*17+ax*6,c.y*9,1 if c.x>0 else 5),2)**3-.0012
    low=1-ss(c.z,.98,1.12); arm=math.exp(-(((ax-.155)/.05)**2+((c.z-1.27)/.07)**2)); q=rid((c.x*5,c.z*17+ax*9,c.y*4),3); q2=rid((c.x*9+c.z*7,c.z*10-ax*14,c.y*5),9)
    return .0085*low*q**3+.0065*arm*q2**3+.0022*q2**4+.0010*noise.noise(c*28)-.0014
def inshirt(q):
    if abs(q.x)>.2: return q.z>1.068 or (abs(q.x)<.215 and q.z>1.2)
    return .888<q.z<1.402 and not(q.z>1.366 and math.hypot(q.x,q.y-.004)<.074)
sh=cloth('shirt',inshirt,lambda q:.0095+.010*(1-ss(q.z,.90,1.06))+.004*ss(q.z,.95,1.2)*(1-ss(q.z,1.30,1.38)),(),.0058,9)
ds=crease(sh,torso); B1,B2=lin('#b4cbe2'),lin('#7f9dbd'); shp=lambda v,i,k=.35:lerp(B1,B2,min(1,max(0,k-ds[i]*75 if i<len(ds) else k)))
paint(sh,lambda v,i:shp(v,i))
SV=BVHTree.FromPolygons([v.co for v in sh.data.vertices],[tuple(p.vertices) for p in sh.data.polygons]); parts=[sh]
def sheet(rows,col,name='sht',th=.0016):    # a thin piece of cloth from rows of points
    n=len(rows[0]); v=[p for q in rows for p in q]; f=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(len(rows)-1) for i in range(n-1)]; o=ob(name,v,f); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=th; m.offset=0; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='s'); return flatpaint(o,col)
# collar: a stand around the neck that folds over, with two points in front
CA=Vector((0,.004,0)); rows=[[] for _ in range(13)]
for k in range(73):
    a=-pi/2+.20+(2*pi-.40)*k/72; d=Vector((cos(a),sin(a),0)); f=max(0,-sin(a)); fr=f**6; zb=1.392-.020*f+.018*max(0,sin(a)); h=BV.ray_cast(CA+Vector((0,0,zb+.012)),d)[0]; R0=min(.078,(h-CA-Vector((0,0,zb+.012))).length if h else .062)+.0065
    top=zb+.026+.006*max(0,sin(a)); drop=.031+.024*fr
    for j in range(13):
        t=j/12
        if t<.36: u=t/.36; p=CA+d*(R0+.001*u)+Vector((0,0,zb+(top-zb)*u))
        elif t<.52: u=(t-.36)/.16; p=CA+d*(R0+.001+.0075*u)+Vector((0,0,top+.0030*sin(pi*u)))
        else: u=(t-.52)/.48; p=CA+d*(R0+.0085+(.013+.007*fr)*u)+Vector((0,0,top-drop*u)); q,n,_,dd=SV.find_nearest(p); p=q+n*.0075 if q and (p-q).dot(n)<.0075 else p
        rows[j].append(p)
for _ in range(14):      # smooth the folded leaf so it never snags on the shirt
    old=[[p.copy() for p in q] for q in rows]
    for j in range(6,13):
        for k in range(73): nb=[old[j-1][k],old[min(12,j+1)][k],old[j][max(0,k-1)],old[j][min(72,k+1)]]; rows[j][k]=old[j][k]*.5+(nb[0]+nb[1]+nb[2]+nb[3])*.125
parts.append(sheet(rows,lerp(B1,lin('#ffffff'),.18),'collar',.0022))
# placket and buttons
front=lambda x,z:SV.ray_cast(Vector((x,-.6,z)),Vector((0,1,0)))[0]
zs=[1.372-(1.372-.905)*k/70 for k in range(71)]; pl=[]
for z in zs:
    c=[front(-.0135+.027*i/6,z) for i in range(7)]
    if all(c): pl.append([q+Vector((0,-.0024,0)) for q in c])
parts.append(sheet(pl,lerp(B1,lin('#ffffff'),.12),'placket',.0018))
for k in range(6):
    q=front(0,1.352-.079*k)
    if q: parts.append(flatpaint(ball('btn',q+Vector((0,-.0046,0)),(.0046,.0013,.0046),None,None,16,8),'#f3f1ea'))
# rolled cuffs
for n in('L','R'):
    a=(J['hand'+n][0]-J['fore'+n][0]).normalized(); u=a.orthogonal().normalized(); w=a.cross(u)
    for m,(off,rad) in enumerate(((.046,.0082),(.056,.0070))):
        c=J['fore'+n][0]+a*off; P=[]
        for k in range(33): d=u*cos(2*pi*k/32)+w*sin(2*pi*k/32); h=BV.ray_cast(c,d)[0]; q=h if h and (h-c).length<.07 else c+d*.045; P.append(q+d*(.0095+.0015*sin(k*1.7+m)))
        parts.append(flatpaint(tube('cuff',P,lambda t,g,rad=rad:rad*(1+.10*sin(g*3+t*40)),None,10,2),lerp(B1,B2,.10+.12*m)))
o=join('clothes',[tr]+parts)
# ---- short hair: close at the sides, longer and combed over on top ----
hair=[]; HC=Vector((0,-.018,1.585)); HA=['#17110e','#1f1713','#261b15','#30231b']
def strand(P,r0,cols):
    o=tube('st',P,lambda t,a:r0*(1-.75*t),None,3,1); 
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    return flatpaint(o,lin(RR.choice(cols)))
hf=[(p.center.copy(),p.normal.copy(),p.area) for p in me2.polygons if p.center.z>1.47 and scalp(p.center)>.5]
for c,n,ar in RR.choices(hf,weights=[f[2]*(1+1.2*ss(f[0].z,1.60,1.66)) for f in hf],k=5200):
    c=c+Vector((RR.uniform(-1,1),RR.uniform(-1,1),RR.uniform(-1,1)))*.0022; up=ss(c.z,1.612,1.655); back=ss(c.y,-.02,.06)
    comb=Vector((.45,.85,.05)) if c.y<.04 else Vector((.12,.45,-.9)); side=Vector((0,.40,-1)); d=(side*(1-up)+comb*up).normalized(); L=(.012+.030*up)*RR.uniform(.75,1.15); lift=(.0022+.0105*up)*RR.uniform(.55,1.1); d=(d+Vector((RR.uniform(-1,1),RR.uniform(-1,1),0))*.16).normalized()
    P=[c-n*.001]; q=c.copy()
    for k in range(1,4):      # each step slides along the scalp, so nothing sticks out
        m=BV.find_nearest(q)[1]; q=q+(d-m*d.dot(m)).normalized()*L/3; f,m,_,_=BV.find_nearest(q); q=f+m*(.0008+lift*(sin(pi*min(.62,k/3*.62)))); P.append(q.copy())
    hair.append(strand(P,.00072+.00022*up,HA))
for s in(-1,1):
    for j in range(95):
        u=RR.random(); x=s*(.017+.044*u); z=1.5925+.0080*sin(pi*min(1,u*1.12))-.004*u+RR.uniform(-.0021,.0021); h=hit((x,-.4,z),(0,1,0))
        if h: d=Vector((s*.9,-.05,.30-.8*u)).normalized(); sn=lambda p,e:(lambda f:f[0]+f[1]*e)(BV.find_nearest(p)); hair.append(strand([h,sn(h+d*.0035,.0007),sn(h+d*.0080,.0004)],.00032,HA))
# ---- watch, laptop, glasses ----
bead=[]
def torus(c,a,R,r,h,sq=1):
    u=a.orthogonal().normalized(); w=a.cross(u); return flatpaint(tube('to',[c+(u*cos(2*pi*k/32)+w*sin(2*pi*k/32))*R for k in range(33)],r,None,8,2),h)
a=(J['handL'][0]-J['foreL'][0]).normalized(); c=J['handL'][0]-a*.030; u=a.orthogonal().normalized(); w=a.cross(u); ring=[]
for k in range(33): d=u*cos(2*pi*k/32)+w*sin(2*pi*k/32); h=BV.ray_cast(c,d)[0]; ring.append((h if h and (h-c).length<.06 else c+d*.03)+d*.0014)
rows=[[q+a*(-.0095+.019*i/4) for q in ring] for i in range(5)]; bead.append(sheet(rows,lin('#1b2024'),'strap',.0030))
d=(Vector((0,-.55,.80))-a*Vector((0,-.55,.80)).dot(a)).normalized(); h=BV.ray_cast(c,d)[0]; h=(h if h and (h-c).length<.06 else c+d*.03)+d*.0030; R3=Matrix((a,d.cross(a),d)).transposed()
sq=lambda p,q:Vector([(1 if t>0 else -1)*abs(t)**.45*m for t,m in zip(p,(.0190,.0165,.0050))])
bead.append(flatpaint(ball('face',h,(1,1,1),None,sq,36,20,R3),'#2b3136')); bead.append(flatpaint(ball('glass',h+d*.0034,(1,1,1),None,lambda p,q:Vector([(1 if t>0 else -1)*abs(t)**.45*m for t,m in zip(p,(.0162,.0138,.0022))]),30,16,R3),'#0c1316'))
LR=Matrix.Rotation(-.42,3,'Z'); LC=Vector((.40,-.445,MATZ+.0095))
def slab(c,sx,sy,sz,h,nx=26,k=.16):
    return flatpaint(ball('slab',c,(1,1,1),None,lambda p,q:Vector([(1 if t>0 else -1)*abs(t)**k*m for t,m in zip(p,(sx,sy,sz))]),72,36,LR),h)
bead.append(slab(LC+Vector((0,0,-.0038)),.152,.106,.0042,'#8d9296')); bead.append(slab(LC+Vector((0,0,.0040)),.152,.106,.0036,'#a4a9ad'))
g0=LC+LR@Vector((-.012,-.006,.0098))
def gp(x,y,z): return g0+LR@Vector((x,y,z))
for s in(-1,1):
    bead.append(flatpaint(tube('rim',[gp(s*.034+.0245*cos(t)*(1+.10*cos(2*t)),-.010,.0205+.0195*sin(t)) for t in [2*pi*k/28 for k in range(29)]],.0016,None,8,2),'#1a1512'))
    bead.append(flatpaint(tube('arm',[gp(s*.060,-.010,.027),gp(s*.063,.02,.027),gp(s*.061,.075,.021),gp(s*.056,.105,.003)],.0016,None,8,6),'#1a1512'))
bead.append(flatpaint(tube('bridge',[gp(-.0095,-.010,.025),gp(0,-.0115,.0285),gp(.0095,-.010,.025)],.0016,None,8,6),'#1a1512'))
# ---- mat and cushion ----
v=[];f=[];nx,ny=56,42
for i in range(nx+1):
    for j in range(ny+1):
        x=-1+2*i/nx;y=-1+2*j/ny; k=1-.018*(abs(x)**14*abs(y)**14); v.append((x*.54*k,-.15+y*.39*k,MATZ-.007*ss(max(abs(x),abs(y)),.985,1)))
for i in range(nx):
    for j in range(ny): k=i*(ny+1)+j; f.append((k,k+ny+1,k+ny+2,k+1))
mat_=ob('mat',v,f); TOP=.800; M1,M2=lin('#b8604a'),lin('#a5523f')
paint(mat_,lambda v,i:lerp(M1,M2,.5+.4*noise.noise(v.co*26)))
def pw(x,k): return (1 if x>0 else -1)*abs(x)**k
cu=ball('cushion',(0,.055,(MATZ+TOP)/2),(.205,.165,(TOP-MATZ)/2),None,lambda p,q:Vector((q.x*(1+.10*(1-p.z*p.z)),q.y*(1+.10*(1-p.z*p.z)),pw(p.z,.62)*(TOP-MATZ)/2+.003*noise.noise(p*5))),72,28)
paint(cu,lambda v,i:lerp(lin('#5c6b70'),lin('#475459'),min(1,max(0,.3+noise.noise(v.co*24)*.5))))
mat_=join('mat',[mat_,cu])
for o in lash: flatpaint(o,'#120c0a')
wear=join('hair',hair+lash); beadO=join('beads',bead); cl=bpy.data.objects['clothes']
# lids become part of the skin
me2.materials.clear(); n=sum(len(p.vertices)-2 for p in me2.polygons); d=sk.modifiers.new('d','DECIMATE'); d.ratio=min(1,46000/n); bpy.context.view_layer.objects.active=sk; bpy.ops.object.modifier_apply(modifier='d')
sk=join('seated',[sk]+lids); me2=sk.data; paint(sk,skin)
for o,k in((cl,34000),): n=sum(len(p.vertices)-2 for p in o.data.polygons); d=o.modifiers.new('d','DECIMATE'); d.ratio=min(1,k/n); bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='d')
WEAR=['hair','beads','clothes','mat']
for n in WEAR+['seated']: bpy.data.objects[n].data.polygons.foreach_set('use_smooth',[True]*len(bpy.data.objects[n].data.polygons))
# ---- materials and light ----
def ymat(n,rough,spec,sss=0,bump=(0,0),scale2=0):
    m=bpy.data.materials.new('y_'+n); m.use_nodes=True; nt=m.node_tree; L=nt.links; p=nt.nodes['Principled BSDF']; p.inputs['Roughness'].default_value=rough; p.inputs['Specular IOR Level'].default_value=spec
    a=nt.nodes.new('ShaderNodeVertexColor'); a.layer_name='paint'; g=nt.nodes.new('ShaderNodeNewGeometry'); t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=bump[0] or 50; t.inputs['Detail'].default_value=6; L.new(g.outputs['Position'],t.inputs['Vector'])
    x=nt.nodes.new('ShaderNodeVectorMath'); x.operation='SCALE'; mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.3; mr.inputs[2].default_value=.7; mr.inputs[3].default_value=1-scale2; mr.inputs[4].default_value=1+scale2; L.new(t.outputs['Fac'],mr.inputs[0]); L.new(a.outputs['Color'],x.inputs[0]); L.new(mr.outputs[0],x.inputs['Scale']); L.new(x.outputs[0],p.inputs['Base Color'])
    if sss: p.inputs['Subsurface Weight'].default_value=sss; p.inputs['Subsurface Radius'].default_value=(1,.36,.18); p.inputs['Subsurface Scale'].default_value=.006
    if bump[1]: b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump[1]; b.inputs['Distance'].default_value=.0012; L.new(t.outputs['Fac'],b.inputs['Height']); L.new(b.outputs[0],p.inputs['Normal'])
    return m
for n,m in dict(seated=ymat('skin',.60,.30,.22,(520,.28),.12),hair=ymat('hair',.50,.35,0,(900,.3),.25),beads=ymat('beads',.38,.45,0,(700,.0),.02),clothes=ymat('clothes',.85,.12,0,(1700,.25),.07),mat=ymat('mat',.95,.05,0,(700,.6),.25)).items():
    o=bpy.data.objects[n]; o.data.materials.clear(); o.data.materials.append(m)
def studio():
    S.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
    for d in p.devices: d.use=d.type=='METAL'
    import os; S.cycles.device='CPU' if os.environ.get('CPU') else 'GPU'; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
    w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.42,.66,.68,1); w.node_tree.nodes['Background'].inputs[1].default_value=.42; S.world=w
    def area(loc,e,sz,c,at=(0,-.1,1.2)):
        l=bpy.data.lights.new('a','AREA'); l.energy=e; l.size=sz; l.color=c; o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(Vector(loc)-Vector(at)).to_track_quat('Z','Y').to_euler(); S.collection.objects.link(o)
    area((-1.3,-1.7,2.5),62,.55,(1,.86,.68)); area((1.6,-1.2,1.5),13,1.0,(.62,.88,.95)); area((1.2,1.4,2.1),46,.5,(.45,.95,.90)); area((-1.3,1.3,1.8),26,.5,(1,.70,.40))
print('T YOGI',{n:sum(len(p.vertices)-2 for p in bpy.data.objects[n].data.polygons) for n in WEAR+['seated']},'low',round(min(v.co.z for v in me2.vertices if abs(v.co.x)<.12 and v.co.y>.0),3))

def bake_yogi(out,smp):
    import os
    def only(n): 
        bpy.ops.object.select_all(action='DESELECT'); bpy.data.objects[n].select_set(True); bpy.context.view_layer.objects.active=bpy.data.objects[n]
    for n in('seated','clothes','mat','hair','beads'):
        d=bpy.data.objects[n].data
        while d.uv_layers: d.uv_layers.remove(d.uv_layers[0])
        if n in('hair','beads'): continue
        d.uv_layers.new(name='UVMap'); only(n); bpy.context.tool_settings.mesh_select_mode=(False,False,True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
        parts=[(lambda c:c.z>1.435,(0,0,.40,1)),(lambda c:c.z<=1.435,(.405,0,.595,1))] if n=='seated' else [(lambda c:1,(0,0,.78,1) if n=='clothes' else (.785,0,.215,1))]
        for fn,(x0,y0,w,h) in parts:
            for p in d.polygons: p.select=bool(fn(p.center))
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.003,margin_method='FRACTION'); bpy.ops.object.mode_set(mode='OBJECT'); u=d.uv_layers[0].data
            for p in d.polygons:
                if p.select:
                    for l in p.loop_indices: q=u[l].uv; u[l].uv=(x0+w*q[0],y0+h*q[1])
    for o in S.objects:
        if o.type=='MESH': o.hide_render=o.name not in WEAR+['seated']
    S.cycles.samples=smp; S.cycles.use_denoising=False; S.render.bake.margin=5; S.cycles.max_bounces=5; S.cycles.sample_clamp_indirect=3
    S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGB'
    src=open(__file__.replace('seated.py','bake.py')).read(); g=dict(np=np); exec(src[src.index('def fill('):src.index('for mode in')],g)
    for img_n,size,ob_n in(('yogi',2048,['seated']),('cloth',2048,['clothes','mat'])):
        img=bpy.data.images.new(img_n,size,size,float_buffer=True)
        for k,n in enumerate(ob_n):
            nt=bpy.data.objects[n].data.materials[0].node_tree; nd=nt.nodes.new('ShaderNodeTexImage'); nd.image=img; nt.nodes.active=nd; S.render.bake.use_clear=k==0; S.render.bake.target='IMAGE_TEXTURES'; only(n); bpy.ops.object.bake(type='COMBINED')
        g['fill'](img,size); img.save_render(f'{out}/{img_n}.png',scene=S); print('T BAKED',img_n,flush=True)
    for n in('hair','beads'):
        o=bpy.data.objects[n]; d=o.data; c=d.color_attributes.new('lit','FLOAT_COLOR','POINT'); d.color_attributes.active_color=c; S.render.bake.target='VERTEX_COLORS'; only(n); bpy.ops.object.bake(type='COMBINED'); tone(d,out)
def tone(d,out):    # the same film look as the textures, stored ready to show
    c=d.color_attributes['lit']; N=len(d.vertices); w=1024; h=N//w+1; a=np.zeros(N*4,np.float32); c.data.foreach_get('color',a); b=np.zeros(w*h*4,np.float32); b[:N*4]=a; b[3::4]=1
    i=bpy.data.images.new('t',w,h,float_buffer=True); i.pixels.foreach_set(b); i.save_render(out+'/t.png',scene=S); j=bpy.data.images.load(out+'/t.png'); j.colorspace_settings.name='Non-Color'; q=np.empty(w*h*4,np.float32); j.pixels.foreach_get(q); q=q[:N*4]; q[3::4]=1; c.data.foreach_set('color',q)
    for x in [x.name for x in d.color_attributes if x.name!='lit']: d.color_attributes.remove(d.color_attributes[x])
    d.color_attributes.active_color=d.color_attributes['lit']; bpy.data.images.remove(j); print('T TONED',d.name,flush=True)
