"""Sankalp pavilion. Run:
 blender -b -P blender/pavilion.py -- preview <evening|morning> <out.png> [cam]
 blender -b -P blender/pavilion.py -- export <outdir>            (writes pavilion.glb + scene.blend)
 blender -b <outdir>/scene.blend -P blender/bake.py -- ...
Z is up. The five pillars stand on a circle of radius PR.
"""
import bpy, math, random, sys
from math import sin, cos, pi, sqrt
from mathutils import Vector, Matrix
random.seed(4)
PR, TOP, PH = 3.0, .66, 4.0
ANG = [math.radians(a) for a in (-112, -40, 32, 104, 176)]   # sleep, food, movement, gut, mood
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene

# ---------- materials ----------
def mat(name, col, rough=.7, metal=0, col2=None, scale=3, bump=.0, bscale=30, joints=None, emit=0, stretch=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    rgb = lambda h: tuple(((int(h[i:i+2],16)/255)/12.92 if int(h[i:i+2],16)<11 else ((int(h[i:i+2],16)/255+.055)/1.055)**2.4) for i in (1,3,5))+(1,)
    geo = N.new('ShaderNodeNewGeometry'); src = geo.outputs['Position']
    if stretch:
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; L.new(src, mp.inputs[0]); src = mp.outputs[0]
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 8; L.new(src, n.inputs['Vector'])
    r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.32; r.color_ramp.elements[1].position=.68
    r.color_ramp.elements[0].color = rgb(col2 or col); r.color_ramp.elements[1].color = rgb(col)
    L.new(n.outputs['Fac'], r.inputs[0]); out = r.outputs[0]
    if metal < .5 and not emit:   # dirt settles in corners
        ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.22; ao.samples=6
        mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.25; mr.inputs[2].default_value=.9; mr.inputs[3].default_value=.5; mr.inputs[4].default_value=1
        L.new(ao.outputs['AO'], mr.inputs[0])
        mx = N.new('ShaderNodeVectorMath'); mx.operation='SCALE'; L.new(out, mx.inputs[0]); L.new(mr.outputs[0], mx.inputs['Scale']); out = mx.outputs[0]
    L.new(out, b.inputs['Base Color'])
    if bump:
        n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=bscale; n2.inputs['Detail'].default_value=6; L.new(src, n2.inputs['Vector'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.03
        L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    if emit:
        b.inputs['Emission Color'].default_value = rgb(col); b.inputs['Emission Strength'].default_value = emit
    return m
M = dict(
 stone = mat('stone','#efe7d8',.75,col2='#d8ccb8',scale=1.6,bump=.35,bscale=26),
 floor = mat('floor','#b9b7a8',.8,col2='#97998d',scale=1.1,bump=.4,bscale=14),
 inlay = mat('inlay','#1f7d5b',.4,col2='#17664a',scale=4),
 tile  = mat('tile','#dd7f74',.6,col2='#c4615a',scale=1.7,bump=.3,bscale=22),
 brass = mat('brass','#f0b040',.32,metal=0 if 'export' in sys.argv else 1,col2='#cf8a24',scale=3),
 wood  = mat('wood','#8a5228',.5,col2='#4d2a13',scale=2.2,bump=.3,bscale=16,stretch=(6,6,.8)),
 clay  = mat('clay','#c0673c',.85,col2='#9c4a28',scale=3,bump=.25,bscale=22),
 rope  = mat('rope','#e6d4a8',.9,col2='#bfa570',scale=20,bump=.4,bscale=60),
 quilt = mat('quilt','#2f4f9e',.9,col2='#25408a',scale=6,bump=.2,bscale=30),
 white = mat('white','#f7f3ea',.85,col2='#ece5d6',scale=6),
 dal   = mat('dal','#e8a91c',.3,col2='#d18c10',scale=14), sabzi = mat('sabzi','#4d8a2a',.5,col2='#2f6418',scale=18,bump=.6,bscale=30),
 beet  = mat('beet','#a8243f',.45,col2='#7d1630',scale=16,bump=.4,bscale=30),
 rice  = mat('rice','#fbf8ee',.8,col2='#e9e2cf',scale=40,bump=.8,bscale=55), roti = mat('roti','#dfb878',.85,col2='#a8713a',scale=9,bump=.2,bscale=18),
 mari  = mat('mari','#ff9a14',.8,col2='#f07005',scale=9,bump=.9,bscale=40), leaf = mat('leaf','#3f8a3c',.6,col2='#2a6a2c',scale=7),
 dark  = mat('dark','#1c1512',1), flame = mat('flame','#ffb648',1,emit=14),
)

# ---------- mesh helpers ----------
def obj(name, verts, faces, m, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o); me.materials.append(M[m])
    if smooth:
        me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.update()
        me.set_sharp_from_angle(angle=math.radians(38))
    return o
def lathe(name, prof, m, seg=48, mod=None, at=(0,0,0), cap=True):
    """prof = [(r,z)...] bottom to top. mod(angle,r,z,i) -> r"""
    v=[];f=[]
    for i,(r,z) in enumerate(prof):
        for j in range(seg):
            a=2*pi*j/seg; q=mod(a,r,z,i) if mod else r
            v.append((at[0]+q*cos(a),at[1]+q*sin(a),at[2]+z))
    for i in range(len(prof)-1):
        for j in range(seg):
            k=(j+1)%seg; f.append((i*seg+j,i*seg+k,(i+1)*seg+k,(i+1)*seg+j))
    if cap:
        if prof[0][0]>.001: f.append(tuple(range(seg))[::-1])
        if prof[-1][0]>.001: f.append(tuple((len(prof)-1)*seg+j for j in range(seg)))
    return obj(name,v,f,m)
def smoothprof(pts, n=6):
    """Catmull-Rom through points"""
    out=[]
    P=[pts[0]]+list(pts)+[pts[-1]]
    for i in range(1,len(P)-2):
        for k in range(n):
            t=k/n; q=[]
            for c in (0,1):
                a,b,cc,d=P[i-1][c],P[i][c],P[i+1][c],P[i+2][c]
                q.append(.5*(2*b+(cc-a)*t+(2*a-5*b+4*cc-d)*t*t+(3*b-a-3*cc+d)*t**3))
            out.append((max(q[0],0.0005),q[1]))
    out.append(pts[-1]); return out
def box(name, size, m, mtx=Matrix(), bevel=.02):
    import bmesh
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=size,verts=bm.verts)
    if bevel: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bevel,segments=2,affect='EDGES',profile=.6)
    bm.transform(mtx); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); S.collection.objects.link(o); me.materials.append(M[m])
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(40)); return o
def tube(name, a, b, r, m, seg=10):
    a,b=Vector(a),Vector(b); d=b-a; q=d.to_track_quat('Z','Y').to_matrix().to_4x4(); q.translation=a
    o=lathe(name,[(r,0),(r,d.length)],m,seg); o.data.transform(q); return o
def petals(name, n, r, z, w, h, out, m, phase=0, tilt=0, thick=.05):
    """ring of lotus petals standing up (h>0) or hanging down (h<0) around radius r"""
    v=[];f=[]; U,V=8,8
    for p in range(n):
        a0=2*pi*(p+phase)/n; s=len(v)
        for side in (0,1):
            for i in range(V+1):
                t=i/V; ww=w*(sin(pi*min(1,.18+.82*t))**.75 if t<1 else 0)*(1 if t<.55 else sqrt(max(0,1-((t-.55)/.45)**2)))
                for j in range(U+1):
                    s_=j/U*2-1
                    rr=r+out*(t**1.6)+.35*abs(out)*(1-s_*s_)*sin(pi*t)*.6+ (0 if side else thick*(1-t*.7))
                    a=a0+s_*ww/max(r,.01)
                    v.append((rr*cos(a),rr*sin(a),z+h*t+tilt*(t*t)))
        g=(U+1)*(V+1)
        for side in (0,1):
            for i in range(V):
                for j in range(U):
                    q=s+side*g+i*(U+1)+j; F=(q,q+1,q+U+2,q+U+1)
                    f.append(F if (side==0)==(h>0) else F[::-1])
        for i in range(V):
            for e in (0,U):
                q=s+i*(U+1)+e; F=(q,q+U+1,q+U+1+g,q+g); f.append(F if (e==0)==(h>0) else F[::-1])
    return obj(name,v,f,m)
def ico(at, r, m, sub=1, sq=1):
    import bmesh
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=r)
    for v in bm.verts: v.co*= 1+random.uniform(-.1,.1); v.co.z*=sq; v.co+=Vector(at)
    me=bpy.data.meshes.new('i'); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('i',me); S.collection.objects.link(o)
    me.materials.append(M[m]); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); return o
def join(name, obs, origin=(0,0,0)):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]; bpy.ops.object.join(); o=obs[0]; o.name=name; o.data.name=name
    o.data.transform(Matrix.Translation(-Vector(origin))); o.location=origin; return o
def pol(r,a,z=0): return Vector((r*cos(a),r*sin(a),z))

# ---------- base ----------
join('ground',[lathe('floor',[(5.9,0),(7,0),(9,0),(13,0),(20,0)],'floor',64,cap=False)]); base=[]
for i,(R,z) in enumerate(((6.3,0),(5.75,.22),(5.2,.44))):
    base.append(lathe('step',[(R,z),(R,z+.13),(R+.07,z+.15),(R+.08,z+.18),(R+.05,z+.215),(R-.0,z+.22),(R-1,z+.22)]if i<2 else
        [(R,z),(R,z+.13),(R+.07,z+.15),(R+.08,z+.18),(R+.05,z+.215),(R,z+.22),(4,z+.22),(2.2,z+.22),(.001,z+.22)],'stone',96,cap=False))
def ringflat(r0,r1,z,m,seg=96): return lathe('inlay',[(r0,z-.01),(r0,z),(r1,z),(r1,z-.01)][::-1],m,seg,cap=False)
base+=[ringflat(4.72,4.82,TOP+.006,'inlay'),ringflat(2.05,2.13,TOP+.006,'inlay')]
def star(n,r0,r1,w,z,m,ph=0):
    v=[];f=[]
    for p in range(n):
        a0=2*pi*(p+ph)/n; s=len(v); K=10
        for i in range(K+1):
            t=i/K; ww=w*sin(pi*t)**.8; r=r0+(r1-r0)*t
            c,sn=cos(a0),sin(a0)
            for e in (-1,1): v.append((r*c-e*ww*sn,r*sn+e*ww*c,z))
        for i in range(K): q=s+2*i; f.append((q,q+2,q+3,q+1))
    return obj('star',v,f,m)
base+=[star(10,.35,1.9,.26,TOP+.007,'inlay'),star(10,.35,1.45,.13,TOP+.010,'stone',.5)]
join('base',base)

# ---------- pillars ----------
def flute(n,depth,z0,z1):
    def g(a,r,z,i):
        if z0<z<z1: return r-depth*abs(sin(n*a/2))**.6*min(1,(z-z0)/.1,(z1-z)/.1)
        return r
    return g
for k,a in enumerate(ANG):
    c=pol(PR,a,TOP); rot=Matrix.Rotation(a,4,'Z'); parts=[]
    parts.append(box('b',(.98,.98,.9),'stone',Matrix.Translation((0,0,-.29)),.03))   # deep foot: stays planted when it sinks
    parts.append(box('b2',(.84,.84,.1),'stone',Matrix.Translation((0,0,.2)),.02))
    parts.append(lathe('v',smoothprof([(.36,.24),(.42,.3),(.44,.4),(.4,.52),(.3,.6)],4),'stone',40))
    parts.append(petals('p',10,.34,.27,.105,.34,.10,'stone'))
    zs=[.6,.64,.7]+[.7+.21*i for i in range(1,11)]+[2.86,2.9]
    parts.append(lathe('s',[(.31,z) if z in(.6,.64) else (.285-.018*(z-.7),z) for z in zs],'stone',96,flute(12,.045,.66,2.88)))
    parts.append(lathe('ring',[(.27,2.86),(.32,2.88),(.335,2.92),(.32,2.96),(.27,2.98)],'inlay',40))
    parts.append(lathe('cap',smoothprof([(.25,2.96),(.27,3.05),(.36,3.16),(.38,3.27),(.3,3.38),(.27,3.44)],4),'stone',40))
    parts.append(petals('p2',10,.27,3.42,.1,.3,.16,'stone'))
    parts.append(lathe('cap2',[(.27,3.42),(.3,3.6),(.4,3.72),(.42,3.76)],'stone',40))
    parts.append(box('ab',(.9,.9,.12),'stone',Matrix.Translation((0,0,3.8)),.02))
    parts.append(box('ab2',(.74,.74,.5),'stone',Matrix.Translation((0,0,4.08)),.02))   # hidden inside the beam
    for p in parts: p.data.transform(rot); p.data.transform(Matrix.Translation(c))
    join(f'pillar_{k}',parts,c)

# ---------- roof ----------
Z=TOP+PH; roof=[]
half=2*pi/10
for k in range(5):          # cusped arches
    a0=ANG[k]; n=108; v=[];f=[]; pad=.115
    for i in range(n+1):
        th=pi*i/n; u=(1-cos(th))/2; a=a0+pad+(2*half-2*pad)*u
        h=Z-1.02+.66*sin(th)**.8+.15*abs(sin(4.5*th))**.7
        for r in (PR-.17,PR+.17): v+= [pol(r,a,h),pol(r,a,Z+.12)]
        v+=[pol(PR+.205,a,h+.07 if 0<i<n else h),pol(PR+.205,a,h+.0)]
    for i in range(n):
        q=i*6;w=q+6
        f+=[(q,q+1,w+1,w),(q+2,w+2,w+3,q+3),(q,w,w+2,q+2)]
        f+=[(q+5,w+5,w+4,q+4),(q+2,w+2,w+5,q+5),(q+4,w+4,w+2,q+2)]
    f+=[(0,2,3,1),(n*6,n*6+1,n*6+3,n*6+2)]
    roof.append(obj('arch',v,f,'stone'))
    for sgn in (-1,1):      # green round in each arch shoulder
        am=a0+half+sgn*half*.67; R=PR+.172
        o=lathe('ros',[(.17,0),(.17,.03),(.13,.05),(.05,.035),(.001,.06)],'inlay',24); o.data.transform(Matrix.Translation(pol(R,am,Z-.17))@Matrix.Rotation(am,4,'Z')@Matrix.Rotation(pi/2,4,'Y')); roof.append(o)
roof.append(lathe('beam',[(2.6,Z+.05),(3.32,Z+.05),(3.32,Z+.16),(3.38,Z+.18),(3.38,Z+.28),(3.3,Z+.3),(3.3,Z+.42),(3.42,Z+.46),(4.42,Z+.2),(4.46,Z+.2),(4.46,Z+.27),(3.5,Z+.56),(3.34,Z+.58),(3.34,Z+.66),(3.42,Z+.7),(3.42,Z+.78),(3.2,Z+.82),(3.12,Z+.86),(3.12,Z+1.12),(3.2,Z+1.16),(3.2,Z+1.22),(2.9,Z+1.24)],'stone',100,cap=False))
roof.append(lathe('ceil',[(2.6,Z+.05),(2.55,Z+.3),(2.3,Z+.9),(1.7,Z+1.5),(.9,Z+1.9),(.001,Z+2)][::-1],'stone',60,cap=False))
for i in range(30):         # brackets under the eave
    a=2*pi*(i+.5)/30; m=Matrix.Rotation(a,4,'Z')@Matrix.Translation((3.62,0,Z+.29))@Matrix.Rotation(.26,4,'Y'); roof.append(box('br',(.62,.11,.14),'stone',m,.02))
roof.append(petals('par',40,3.13,Z+.86,.2,.27,.03,'inlay',thick=.03))
D=Z+1.22
dome=smoothprof([(2.92,D),(2.93,D+.3),(2.84,D+.75),(2.58,D+1.25),(2.14,D+1.72),(1.55,D+2.12),(.85,D+2.42),(.42,D+2.54)],7)
rib=lambda a,r,z,i: r*(1-.045*(1-abs(sin(12*a))**.55))
roof.append(lathe('dome',dome,'tile',240,rib,cap=False))
roof.append(petals('collar',24,2.93,D-.02,.36,.62,.13,'stone',thick=.06))
roof.append(petals('crown',12,.95,D+2.5,.23,-.36,.42,'stone',thick=.05))
roof.append(lathe('crowntop',smoothprof([(1.0,D+2.4),(.95,D+2.52),(.6,D+2.6),(.3,D+2.68),(.26,D+2.74)],4),'stone',48,cap=False))
fin=[(.26,3.24),(.34,3.3),(.36,3.36),(.2,3.44),(.14,3.52),(.3,3.62),(.42,3.8),(.36,3.98),(.16,4.08),(.12,4.14),(.22,4.2),(.24,4.27),(.12,4.36),(.07,4.48),(.12,4.56),(.1,4.64),(.03,4.82),(.004,5.05)]
roof.append(lathe('fin',[(r,D-.52+z) for r,z in smoothprof(fin,4)],'brass',36,cap=False))
# hanging lamp
roof.append(tube('chain',(0,0,Z+1.95),(0,0,Z-.35),.018,'brass',8))
roof.append(lathe('hl',[(r,Z+z) for r,z in smoothprof([(.02,-1.0),(.06,-.94),(.05,-.88),(.2,-.8),(.34,-.7),(.36,-.64),(.3,-.64),(.05,-.7),(.05,-.5),(.12,-.44),(.03,-.36)],3)],'brass',32,cap=False))
# marigold garlands
G=3.36
def gz(u): return Z-.02-.42*(1-(2*u-1)**2)
for k in range(5):
    n=36
    for i in range(n):
        u=i/n; a=ANG[k]+2*half*u; r=.082 if i%6 else .1
        roof.append(ico(pol(G+(.17 if u<.1 or u>.9 else .0),a,gz(u)),r,'mari' if i%6 else 'white',2))
    for i in range(9):
        roof.append(ico(pol(G+.2,ANG[k],Z-.12-i*.135),.078 if i<8 else .11,'mari' if i%4!=3 else 'white',2))
    for s in (-1,1):
        v=[pol(G+.21,ANG[k]+s*.02,Z-1.22),pol(G+.23,ANG[k]+s*.045,Z-1.4),pol(G+.21,ANG[k]+s*.025,Z-1.62),pol(G+.21,ANG[k]+s*.005,Z-1.4)]
        roof.append(obj('lf',v,[(0,1,2,3) if s>0 else (3,2,1,0)],'leaf',False))
join('roof',roof,(0,0,Z))

# crack on the dome: ribbon with u along its length (front, toward the first view)
def dome_pt(a,t):
    x=t*(len(dome)-1); i=min(int(x),len(dome)-2); w=x-i
    r=dome[i][0]*(1-w)+dome[i+1][0]*w; z=dome[i][1]*(1-w)+dome[i+1][1]*w
    return pol(rib(a,r,z,0)+.012,a,z)
def crack(a0,t0,da,dt,n,w,seed):
    rr=random.Random(seed); v=[];f=[];uv=[]; a=a0;t=t0
    pts=[(a,t)]
    for i in range(n): a+=da/n+rr.uniform(-1,1)*.075; t+=dt/n; pts.append((a,t))
    fine=[]
    for i in range(n):
        for s in range(6): fine.append((pts[i][0]+(pts[i+1][0]-pts[i][0])*s/6,pts[i][1]+(pts[i+1][1]-pts[i][1])*s/6))
    fine.append(pts[-1])
    for i,(a,t) in enumerate(fine):
        q=i/(len(fine)-1); ww=w*(1-q)**.7*(1+rr.uniform(-.35,.35))+.003
        v+=[dome_pt(a-ww,t),dome_pt(a+ww,t)]; uv+=[q,q]
    for i in range(len(fine)-1): f.append((2*i,2*i+1,2*i+3,2*i+2))
    return v,f,uv
V=[];F=[];U=[]
A0=math.radians(-97)
for args in ((A0,.16,.12,.68,15,.030,3),(A0+.03,.38,-.42,.26,8,.016,8),(A0+.02,.5,.42,.2,8,.015,5),(A0-.02,.27,.3,-.02,6,.012,9)):
    v,f,u=crack(*args); s=len(V); V+=v; F+=[tuple(i+s for i in q) for q in f]
    off=max(0,(args[1]-.16)/.68)*.9; U+=[off+(1-off)*x if off else x for x in u]
cr=obj('crack',V,F,'dark',False); cr.data.uv_layers.new(name='UVMap')
for l in cr.data.loops: cr.data.uv_layers[0].data[l.index].uv=(U[l.vertex_index],0)
cr.data.transform(Matrix.Translation((0,0,-Z))); cr.location=(0,0,Z)

# ---------- props ----------
props=[]; flames=[]; lampspots=[]
def place(obs,k,dang,r=4.0,yaw=0,z=TOP):
    a=ANG[k]+dang; m=Matrix.Translation(pol(r,a,z))@Matrix.Rotation(a+yaw,4,'Z')
    for o in obs: o.data.transform(m)
    props.extend(obs); return m
SIDE=.31
# 0 sleep: charpai. local x = outward, y = along
o=[]; L_,W_=1.75,.95
for x in(-W_/2,W_/2):
    for y in(-L_/2,L_/2):
        o.append(lathe('leg',[(r,z) for r,z in smoothprof([(.03,0),(.05,.05),(.035,.14),(.065,.26),(.045,.36),(.06,.44),(.055,.56),(.02,.6)],3)],'wood',16,at=(x,y,0)))
    o.append(tube('rail',(x,-L_/2,.45),(x,L_/2,.45),.035,'wood'))
for y in(-L_/2,L_/2): o.append(tube('rail',(-W_/2,y,.45),(W_/2,y,.45),.035,'wood'))
for i in range(19):
    x=-W_/2+W_*(i+.5)/19; o.append(tube('rp',(x,-L_/2,.462),(x,L_/2,.462),.013,'rope',5))
for i in range(32):
    y=-L_/2+L_*(i+.5)/32; o.append(tube('rp',(-W_/2,y,.47),(W_/2,y,.47),.012,'rope',5))
def sheet(name,x0,x1,y0,y1,zf,m,nx=26,ny=26,th=.05):
    v=[];f=[]
    for s in(0,1):
        for i in range(nx+1):
            for j in range(ny+1):
                x=x0+(x1-x0)*i/nx;y=y0+(y1-y0)*j/ny; v.append((*zf(x,y)[:2],zf(x,y)[2]-(th if s else 0)))
    g=(nx+1)*(ny+1)
    for s in(0,1):
        for i in range(nx):
            for j in range(ny):
                q=s*g+i*(ny+1)+j; F=(q,q+ny+1,q+ny+2,q+1); f.append(F if s==0 else F[::-1])
    for i in range(nx):
        for j,fl in((0,0),(ny,1)): q=i*(ny+1)+j; F=(q,q+g,q+g+ny+1,q+ny+1); f.append(F if not fl else F[::-1])
    for j in range(ny):
        for i,fl in((0,1),(nx,0)): q=i*(ny+1)+j; F=(q,q+g,q+g+1,q+1); f.append(F if not fl else F[::-1])
    return obj(name,v,f,m)
def drape(x,y):
    e=W_/2+.045; lx=max(0,abs(x)-e); xx=(min(abs(x),e)+.02*(lx>0))*(1 if x>=0 else -1)
    return (xx,y,.535-lx+.018*sin(x*17)*sin(y*15)*(lx==0)+0)
o.append(sheet('quilt',-.78,.78,-.82,.32,drape,'quilt',40,30))
def drape2(x,y): p=drape(x,y); return (p[0]*1.012,p[1],p[2]+.014)
for y in(-.7,-.42,-.14,.14): o.append(sheet('band',-.785,.785,y-.03,y+.03,drape2,'white',40,2,.012))
def pillow(x,y):
    a=x/.34;b=(y-.6)/.2; h=max(0,(1-a**4)*(1-b**4))**.5
    return (x,y,.56+.1*h)
o.append(sheet('pillow',-.34,.34,.4,.8,pillow,'white',20,16,.06))
place(o,0,SIDE+.05,4.12)
# 1 food: thali on a low stool
o=[lathe('st',[(.62,0),(.62,.05),(.56,.07),(.5,.16),(.56,.24),(.66,.27),(.66,.33),(.6,.34)],'wood',40)]
z=.34
o.append(lathe('thali',[(.55,z),(.6,z+.02),(.64,z+.1),(.655,z+.1),(.62,z+.012),(.56,z+.03),(.001,z+.03)],'brass',56,cap=False))
for (ang,fill) in((40,'dal'),(95,'sabzi'),(150,'beet'),(205,'white')):
    p=pol(.4,math.radians(ang),z+.03)
    o.append(lathe('kat',smoothprof([(.09,0),(.13,.03),(.15,.12),(.158,.125),(.14,.09)],3),'brass',28,at=p)); o.append(lathe('fill',[(.143,.092),(.1,.1),(.001,.107)],fill,24,at=p,cap=False))
o.append(lathe('rice',smoothprof([(.21,0),(.19,.06),(.12,.13),(.05,.165),(.001,.17)],3),'rice',28,lambda a,r,z,i:r*(1+.05*sin(5*a)),at=(.09,-.12,z+.03),cap=False))
for i in range(3): o.append(lathe('roti',[(.19,0),(.2,.008),(.19,.018),(.001,.022)],'roti',30,lambda a,r,z,j:r*(1+.02*sin(3*a+i)),at=(-.17+.015*i,-.33+.02*i,z+.035+.021*i),cap=False))
o.append(lathe('glass',[(.085,0),(.11,.26),(.118,.27),(.1,.22),(.001,.22)],'brass',24,at=(.72,.42,0),cap=False))
place(o,1,SIDE,4.12)
# 2 movement: mugdar clubs, a mat roll
club=[(.02,0),(.15,.01),(.19,.08),(.2,.25),(.185,.5),(.13,.78),(.065,.98),(.045,1.12),(.04,1.24),(.06,1.29),(.055,1.34),(.004,1.37)]
o=[]
for (x,y,tl,ax) in((.1,-.32,0,0),(-.1,.12,.0,0)):
    c=lathe('club',smoothprof(club,5),'wood',36,cap=False); g=[c]
    for zz in(.2,.34): g.append(lathe('band',[(.196,zz-.02),(.21,zz-.015),(.21,zz+.015),(.196,zz+.02)],'brass',36,cap=False))
    for q in g: q.data.transform(Matrix.Translation((x,y,0)))
    o+=g
mt=Matrix.Translation((.32,.5,.17))@Matrix.Rotation(.5,4,'Z')@Matrix.Rotation(pi/2,4,'X')
v=[];f=[];n=150
for i in range(n+1):
    t=i/n; a=t*2*pi*4.5; r=.035+.13*t
    for h in(-.45,.45): v+=[(r*cos(a),r*sin(a),h),((r+.018)*cos(a),(r+.018)*sin(a),h)]
for i in range(n):
    q=4*i;w=q+4; f+=[(q,q+2,w+2,w)[::-1],(q+1,q+3,w+3,w+1)[::1][::-1],(q,w,w+1,q+1)[::-1],(q+2,q+3,w+3,w+2)[::-1]]
f.append((4*n,4*n+1,4*n+3,4*n+2)); mm=obj('mat',v,f,'inlay'); mm.data.transform(mt); o.append(mm)
place(o,2,SIDE,4.1)
# 3 gut: matka with a brass lota and a bowl of curd
o=[lathe('ringst',[(.24,0),(.34,.02),(.34,.12),(.26,.14)],'wood',36)]
o.append(lathe('matka',smoothprof([(.12,.08),(.3,.14),(.46,.34),(.5,.56),(.42,.78),(.25,.9),(.2,.96),(.23,1.03),(.27,1.05),(.25,1.06),(.17,.98)],5),'clay',56,cap=False))
for zz,rr in((.62,.497),(.7,.47)): o.append(lathe('ln',[(rr-.01,zz-.02),(rr+.006,zz-.012),(rr,zz+.012),(rr-.02,zz+.02)],'white',56,cap=False))
o.append(lathe('lid',smoothprof([(.28,1.06),(.27,1.09),(.12,1.13),(.04,1.15),(.06,1.2),(.004,1.23)],3),'clay',36,cap=False))
o.append(lathe('lota',smoothprof([(.08,0),(.16,.05),(.2,.15),(.16,.26),(.1,.31),(.11,.36),(.16,.39),(.13,.37)],4),'brass',36,at=(.32,.62,0),cap=False))
o.append(lathe('bowl',smoothprof([(.09,0),(.17,.05),(.21,.14),(.22,.145),(.19,.11)],3),'clay',32,at=(.52,-.42,0),cap=False)); o.append(lathe('curd',[(.195,.115),(.1,.122),(.001,.125)],'white',28,at=(.52,-.42,0),cap=False))
place(o,3,SIDE,4.0)
# 4 mood: tall brass lamp and small diyas
o=[lathe('samai',smoothprof([(.34,0),(.36,.03),(.3,.08),(.12,.14),(.07,.22),(.12,.32),(.06,.42),(.05,.62),(.1,.7),(.05,.78),(.05,.98),(.09,1.04),(.06,1.1),(.2,1.16),(.33,1.22),(.35,1.27),(.31,1.25),(.1,1.2),(.05,1.24),(.045,1.36),(.09,1.42),(.03,1.52),(.004,1.62)],4),'brass',44,cap=False)]
def flame(p,s=1): f=lathe('fl',[(r*s,z*s) for r,z in smoothprof([(.001,0),(.024,.03),(.028,.06),(.014,.12),(.001,.17)],4)],'flame',12,at=p,cap=False); return f
fl=[flame((.31*cos(2*pi*i/5),.31*sin(2*pi*i/5),1.27)) for i in range(5)]
for x,y in((.55,-.3),(.62,.18),(.4,.55)):
    o.append(lathe('diya',smoothprof([(.05,0),(.12,.03),(.15,.075),(.13,.07),(.02,.045)],3),'clay',26,lambda a,r,z,i:r*(1+.25*max(0,cos(a))**8),at=(x,y,0),cap=False)); fl.append(flame((x+.13,y,.075),.8))
m=place(o,4,SIDE,4.0)
for q in fl: q.data.transform(m)
lampspots.append(m@Vector((0,0,1.5)))
fl+= [flame((.3*cos(2*pi*i/5),.3*sin(2*pi*i/5),Z-.66),.9) for i in range(5)]
join('flames',fl); join('props',props)
for o in bpy.data.objects: assert o.type=='MESH'

# ---------- light ----------
def world(col,st):
    w=bpy.data.worlds.new('w'); w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(*col,1); b.inputs[1].default_value=st; S.world=w
def light(t,loc,col,e,size=.3,rot=None):
    l=bpy.data.lights.new('l',t); l.color=col; l.energy=e
    if t=='SUN': l.angle=size
    elif t=='POINT': l.shadow_soft_size=size
    o=bpy.data.objects.new('lamp',l); o.location=loc; S.collection.objects.link(o)
    if rot: o.rotation_euler=Vector(rot).to_track_quat('Z','Y').to_euler()
def lighting(mode):
    for o in [o for o in bpy.data.objects if o.type=='LIGHT']: bpy.data.objects.remove(o)
    if mode=='evening':
        world((.10,.27,.36),.62)
        light('SUN',(0,0,0),(.5,.72,1),1.1,.25,(-.7,-.8,.9))
        light('SUN',(0,0,0),(1,.5,.36),2.3,.2,(-.95,-.55,.33))   # last of the sunset
        light('POINT',(0,0,Z-.75),(1,.55,.2),560,.22); light('POINT',(0,0,Z+.5),(1,.5,.18),90,.3)
        light('POINT',lampspots[0],(1,.52,.18),75,.15)
        for k in range(4): light('POINT',pol(4.75,ANG[k]+.12,TOP+1.5),(1,.62,.3),26,.3)
    else:
        world((.55,.74,.9),.95)
        light('SUN',(0,0,0),(1,.83,.6),4.6,.03,(-.62,-.75,.62)); light('SUN',(0,0,0),(1,.9,.8),.8,.6,(.8,.5,.5))
S.render.engine='CYCLES'; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
def gpu():
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
    for d in p.devices: d.use=(d.type=='METAL')
    S.cycles.device='GPU'
gpu()
def camera(loc,to,lens=50):
    c=bpy.data.cameras.new('c'); c.lens=lens; o=bpy.data.objects.new('cam',c); o.location=loc; o.rotation_euler=(Vector(loc)-Vector(to)).to_track_quat('Z','Y').to_euler(); S.collection.objects.link(o); S.camera=o
A=sys.argv[sys.argv.index('--')+1:]
if A[0]=='preview':
    lighting(A[1]); cam=A[3] if len(A)>3 else 'hero'
    if cam=='hero': camera((-3.5,-19,3.2),(0,0,4.6),45)
    else: k=int(cam); a=ANG[k]+.2; camera(pol(9.2,a+.12,2.9),pol(3.4,a,2.0),42)
    S.render.resolution_x,S.render.resolution_y=(760,760); S.cycles.samples=48; S.cycles.use_denoising=True; S.render.filepath=A[2]; bpy.ops.render.render(write_still=True)
elif A[0]=='export':
    import json; json.dump([list(p) for p in lampspots],open(A[1]+'/spots.json','w'))
    exec(open(__file__.replace('pavilion.py','bake.py')).read())
print('TRIS',{o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type=='MESH'})
