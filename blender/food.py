"""Two plates for the Pranayama page: 'sattvic' (fresh home food) and 'tamasic' (fried, processed, old food).
 CPU=1 blender -b -P blender/food.py -- preview out.png      |      ... -- export <dir> [samples]
Colour and light are baked into the vertices, so the plates need no textures. Metres, z up, plate centre at 0,0,0."""
import bpy, sys, math, random
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix, noise, Euler
A=sys.argv[sys.argv.index('--')+1:]; MODE,OUT=A[:2]
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; M={}
src=open(__file__.replace('food.py','body.py')).read(); exec(src[src.index('def ob('):src.index('# ---- bones')])
y=open(__file__.replace('food.py','yogi.py')).read(); exec(y[y.index('import numpy'):y.index('dg=bpy')]); exec(y[y.index('def ymat('):y.index("for n,m in dict(seated")]); exec(y[y.index('def studio('):y.index("print('T YOGI'")]); exec(y[y.index('def tone('):])
MT=dict(brass=ymat('brass',.30,.5,0,(60,.12),.05),steel=ymat('steel',.28,.5,0,(60,.05),.03),rice=ymat('rice',.45,.4,.25,(300,.1),.03),wet=ymat('wet',.16,.5,.12,(160,.35),.12),veg=ymat('veg',.34,.45,.12,(220,.25),.15),dry=ymat('dry',.78,.2,.08,(380,.8),.22),crumb=ymat('crumb',.62,.35,.05,(520,1),.35),oily=ymat('oily',.22,.6,.08,(240,.5),.22),nut=ymat('nut',.55,.3,0,(300,.7),.3),leaf=ymat('leaf',.42,.4,.1,(260,.5),.2),cola=ymat('cola',.06,.5,0,(1,0),0))
for k in('brass','steel'): MT[k].node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.55
P=[]
def add(o,mat,fn):
    o.data.materials.clear(); o.data.materials.append(MT[mat]); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); 
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    paint(o,(lambda v,i,c=lin(fn):c) if isinstance(fn,str) else fn); P.append(o); return o
def lathe(name,prof,n,c=(0,0,0)):
    pr=spline([(a,0,b) for a,b in prof],5); v=[];f=[]
    for q in pr:
        for j in range(n): a=2*pi*j/n; v.append((c[0]+q.x*cos(a),c[1]+q.x*sin(a),c[2]+q.z))
    for i in range(len(pr)-1):
        for j in range(n): k=(j+1)%n; f.append((i*n+j,(i+1)*n+j,(i+1)*n+k,i*n+k))      # faces look outward, or the metal bakes black
    return ob(name,v,f)
def disc(name,c,r,h,nr=26,na=80,tilt=(0,0,0)):     # a round surface with its own height function h(x,y,r)
    v=[];f=[];R=Euler(tilt).to_matrix()
    for i in range(nr+1):
        for j in range(na): a=2*pi*j/na;q=i/nr; x,y_=q*cos(a),q*sin(a); v.append(R@Vector((x*r,y_*r,h(x,y_,q)))+Vector(c))
    for i in range(nr):
        for j in range(na): k=(j+1)%na; f.append((i*na+j,(i+1)*na+j,(i+1)*na+k,i*na+k))
    return ob(name,v,f)
nz=lambda c,s,o=0:noise.noise(Vector(c)*s+Vector((o,o*2,o)))
def two(a,b,s,k=.5,o=0): a,b=lin(a),lin(b); return lambda v,i:lerp(a,b,min(1,max(0,k+nz(v.co,s,o))))
def thali(mat,c1,c2,R):
    t=lathe('t',[(.0005,.004),(R*.5,.004),(R*.86,.004),(R*.95,.007),(R*.985,.022),(R*1.03,.0255),(R*1.045,.0235),(R*1.0,.016),(R*.96,.0015),(R*.5,0),(.0005,0)],120); add(t,mat,two(c1,c2,30))
def bowl(c,r,h,mat,c1,c2): add(lathe('b',[(.0005,.003),(r*.62,.003),(r*.86,.012),(r*.97,h*.75),(r,h),(r*1.05,h+.0012),(r*1.045,h-.001),(r*1.02,h*.7),(r*.90,.008),(r*.62,0),(.0005,0)],64,c),mat,two(c1,c2,40))
def on(c,r,k): # random spots in a circle
    o=[]; t=0
    while len(o)<k and t<k*60:
        t+=1; a=RR.uniform(0,2*pi); q=r*math.sqrt(RR.random()); o.append((c[0]+q*cos(a),c[1]+q*sin(a)))
    return o
rot=lambda a=pi:Euler((RR.uniform(-a,a),RR.uniform(-a,a),RR.uniform(-pi,pi))).to_matrix()
def lump(c,r,mat,fn,amp=.12,fr=1.6,R=None,nu=20,nv=14):
    s=RR.uniform(0,99); return add(ball('l',c,r,None,lambda p,q:q*(1+amp*noise.noise(p*fr+Vector((s,0,0)))),nu,nv,R or rot()),mat,fn)
def leaf(c,L,w,R,col=('#2f6b2a','#5d9a3f')):
    v=[];f=[];n,m=10,6
    for i in range(n+1):
        t=i/n; W=w*sin(pi*t**.8)*(1+.10*sin(t*40))
        for j in range(m+1): u=-1+2*j/m; v.append(R@Vector((u*W,t*L,.18*L*sin(t*2.4)+abs(u)*W*.45+.02*L*sin(t*28)*abs(u)))+Vector(c))
    for i in range(n):
        for j in range(m): k=i*(m+1)+j; f.append((k,k+1,k+m+2,k+m+1))
    a,b=lin(col[0]),lin(col[1]); add(ob('lf',v,f),'leaf',lambda q,i:lerp(a,b,1 if i%(m+1)==m//2 else .25+nz(q.co,200)*.4))
def seal(name):
    global P
    kinds={}
    for o in P: kinds.setdefault(o.data.materials[0].name,[]).append(o)
    o=join(name,[join('k',v) for v in kinds.values()]); P=[]; print('T',name,sum(len(p.vertices)-2 for p in o.data.polygons)); return o
# ================= sattvic =================
thali('brass','#d9a646','#b98330',.150)
c=(-.052,.040)
def md(x,y_,q): return .006+.040*(1-q**2.2)+.0025*nz((x,y_,0),5)
add(disc('m',(c[0],c[1],0),.050,md),'rice','#e9e2d0')
for x,y_ in on(c,.0515,900):
    q=math.hypot(x-c[0],y_-c[1])/.050; z=.006+.040*(1-min(1,q)**2.2)+.0008; R=Euler((RR.uniform(-.5,.5),RR.uniform(-.5,.5),RR.uniform(0,6.3))).to_matrix()
    add(ball('g',(x,y_,z),(.0042,.00115,.00105),None,None,6,4,R),'rice',RR.choice(['#f7f2e6','#efe8d8','#fbf8f0','#e6dcc6']))
b1=(.046,.066,.004); bowl(b1,.036,.030,'brass','#e0ad4e','#bd8733')
add(disc('dal',(b1[0],b1[1],.029),.0345,lambda x,y_,q:.0016*nz((x,y_,0),6)+.0014*(q>.93),30,72),'wet',two('#e0a021','#c97f12',90,.35))
for x,y_ in on(b1,.028,26): lump((x,y_,.0300),(.0030,.0024,.0013),'wet',two('#eab540','#d18f1d',200),.2)
for x,y_ in on(b1,.026,16): leaf((x,y_,.0312),RR.uniform(.005,.008),.0022,rot(.5),('#2c6a24','#4f9437'))
for x,y_ in on(b1,.024,10): add(ball('j',(x,y_,.0310),(.0028,.0007,.0007),None,None,6,4,rot(.3)),'nut','#4a2a14')
b2=(.092,-.012,.004); bowl(b2,.033,.028,'brass','#e0ad4e','#bd8733'); add(ball('cc',(b2[0]+.002,b2[1],.0262),(.0062,.0062,.0011),None,None,16,8),'rice','#fbf8f1'); add(disc('curd',(b2[0],b2[1],.0262),.0317,lambda x,y_,q:.0022*nz((x,y_,0),2.4)+.0012*(q>.94)+.0012*sin(q*13+math.atan2(y_,x)*2)*(1-q)*min(1,q*2)**2,30,72),'rice',two('#fbf8f1','#efe9dc',60))
add(ball('r',(b2[0]+.004,b2[1]-.002,.0275),(.0007,)*3,None,None,5,4),'nut','#5a3418')
b3=(.050,-.082,.004); bowl(b3,.036,.028,'brass','#e0ad4e','#bd8733'); add(disc('sb',(b3[0],b3[1],.022),.0345,lambda x,y_,q:.004*(1-q*q)),'wet',two('#6d7d24','#4f5a18',120))
for k,(x,y_) in enumerate(on(b3,.029,74)):
    z=.0265+.0085*(1-((x-b3[0])**2+(y_-b3[1])**2)/.029**2)+RR.uniform(-.001,.002); w=k%5
    if w<2: d=rot(.35)@Vector((1,0,0)); L=RR.uniform(.007,.011); add(tube('bn',[Vector((x,y_,z))-d*L,Vector((x,y_,z+.001)),Vector((x,y_,z))+d*L],lambda t,a:.0027*(1-.25*abs(2*t-1)**6),None,8,3),'veg',two('#4c8c2c','#79b04a',160))
    elif w==2: lump((x,y_,z),(.0040,)*3,'veg',two('#6fae3a','#94c95a',200),.05)
    elif w==3: lump((x,y_,z),(.0048,.0044,.0036),'veg',two('#e8772a','#cf5a17',150),.18,2.2)
    else: lump((x,y_,z),(.0062,.0055,.0045),'veg',two('#e8cf7a','#cfa945',140),.22,2)
def roti(cx,cy,cz,tilt,s):
    def h(x,y_,q): return .0022+.0030*max(0,nz((x*2.1,y_*2.1,s),1.5))+.0009*nz((x,y_,s),9)-.0012*q**6
    a,b,d=lin('#e3c08a'),lin('#cf9d5c'),lin('#5b341a')
    def col(v,i): n=nz(v.co,95,s); m=nz(v.co,260,s+3); return lerp(lerp(a,b,min(1,max(0,.35+n*.8))),d,min(1,max(0,(n+.45*m-.22)*4.2))*.85)
    add(disc('ro',(cx,cy,cz),.058,h,32,90,tilt),'dry',col); add(disc('ro',(cx,cy,cz-.0008),.0575,lambda x,y_,q:0,6,60,tilt),'dry','#c99a5e')
roti(-.048,-.060,.0065,(0,0,0),1); roti(-.043,-.063,.0112,(.03,-.03,1),5); roti(-.050,-.058,.0160,(-.03,.04,2),9)
for k in range(4):   # cucumber
    x,y_=-.004+.013*k,.118-.004*k; T=(.42,.12,0); add(disc('cu',(x,y_,.013+.002*k),.0155,lambda x,y_,q:.0005*nz((x,y_,k),9),14,48,T),'veg',lambda v,i:lerp(lin('#d9e8b0'),lin('#2f6a2a'),1 if i//48>=13 else (.45 if i//48<4 and i%8<3 else .10))); add(disc('cu',(x,y_,.0105+.002*k),.0155,lambda x,y_,q:0,3,48,T),'veg','#356f2d')
for k in range(3):
    x,y_=-.108+.008*k,-.004+.020*k-.012; add(disc('to',(x,y_,.0125+.0015*k),.0165,lambda x,y_,q:.0008*sin(math.atan2(y_,x)*5)*q*(1-q)*4,14,60,(.10,.38,0)),'wet',lambda v,i:lerp(lin('#d8352a'),lin('#f0a06a'),(1 if (i%12<2) else .1)*(.2 if i//60>11 else .8)))
    add(disc('to',(x,y_,.0105+.0015*k),.0165,lambda x,y_,q:0,3,60,(.10,.38,0)),'wet','#b3241c')
for x,y_ in on((.008,-.002),.017,9): lump((x,y_,.0088+RR.uniform(0,.004)),(.0098,.0056,.0036),'nut',two('#8a5128','#6b3a1a',420,.4),.07,1.4,Euler((RR.uniform(-.25,.25),RR.uniform(-.25,.25),RR.uniform(0,6))).to_matrix())
for x,y_ in on((.012,.030),.012,20): lump((x,y_,.0075+RR.uniform(0,.004)),(.0033,.0028,.0027),'wet',two('#a5122a','#d43a4a',300),.16,2.2,None,10,8)
for k in range(5): leaf((-.118+.005*k,.062,.012),.026,.0085,Euler((.35,.2*(k-2),-1.1+.55*k)).to_matrix())
seal('sattvic')
# ================= tamasic =================
thali('steel','#b9bcc0','#8f9398',.150)
def chop(c,L,w,R,n=7):   # a fry
    v=[];f=[];s=RR.uniform(0,99)
    for i in range(n):
        t=-1+2*i/(n-1); e=1-.30*max(0,abs(t)-.8)/.2
        for a,b in((-1,-1),(-.6,-1.12),(.6,-1.12),(1,-1),(1.12,0),(1,1),(.6,1.12),(-.6,1.12),(-1,1),(-1.12,0)): q=Vector((t*L,a*w*e,b*w*e+.0022*t*t)); v.append(R@(q*(1+.05*noise.noise(q*300+Vector((s,0,0)))))+Vector(c))
    for i in range(n-1):
        for j in range(10): k=(j+1)%10; f.append((i*10+j,i*10+k,(i+1)*10+k,(i+1)*10+j))
    f+=[tuple(range(10))[::-1],tuple((n-1)*10+j for j in range(10))]; a,b=lin(RR.choice(['#e9b54a','#e0a238','#edc164'])),lin('#9a5a1a'); m=10*n
    return add(ob('fr',v,f),'oily',lambda q,i:lerp(a,b,min(1,max(0,(.75 if i<10 or i>=m-10 else .06)+nz(q.co,240,s)*.5))))
for k in range(46):
    x,y_=on((-.060,.052),.043,1)[0]; z=.010+.034*RR.random()*(1-((x+.060)**2+(y_-.052)**2)/.05**2); chop((x,y_,z),RR.uniform(.020,.034),RR.uniform(.0031,.0038),Euler((RR.uniform(-.3,.3),RR.uniform(-.42,.42),RR.uniform(0,6.3))).to_matrix())
for k in range(4):       # sausages
    y0=-.030-.0205*k; pts=[(.018+.010*sin(k*2),y0,.0135),(.045,y0+.004,.0150),(.075,y0+.003,.0150),(.104-.006*k,y0-.003,.0135)]; s=k*7
    a,b=lin('#a83f26'),lin('#c96a40'); 
    def sc(v,i,s=s): t=(i//22)/40; g=1 if abs(((v.co.x*1.0+v.co.y*.55)*62+s*.13)%1-.5)<.13 and v.co.z>.0165 else 0; return lerp(lerp(a,b,min(1,max(0,.35+nz(v.co,110,s)))),lin('#2a120a'),.85*g)
    add(tube('sg',pts,lambda t,a:.0098*max(.12,(1-abs(2*t-1)**9))*(1+.02*sin(t*60)),None,22,14),'oily',sc)
for k,(x,y_) in enumerate([(-.012,.112),(.018,.104),(.006,.086),(-.004,.100),(.040,.094)]): lump((x,y_,.0155+(.012 if k==3 else 0)),(.0175,.0135,.0098),'crumb',two('#c4812f','#8a4d17',330,.4),.16,2.4,Euler((RR.uniform(-.2,.2),RR.uniform(-.2,.2),RR.uniform(0,6))).to_matrix(),44,30)
def samosa(c,s,rz):
    R=Euler((0,0,rz)).to_matrix(); k0=RR.uniform(0,99)
    def fn(p,q):
        a=math.atan2(p.y,p.x); t=(p.z+1)/2; tri=1/max(.5,max(cos(a),cos(a-2*pi/3),cos(a+2*pi/3))); w=(1-t**2.3)*min(1.62,tri)**.85*.78+.05*(1-t); return Vector((cos(a)*w*s,sin(a)*w*s,(t*.98)*s))*(1+.05*noise.noise(p*2.2+Vector((k0,0,0)))+.012*noise.noise(p*9))
    add(ball('sm',c,(1,1,1),None,fn,54,40,R),'crumb',lambda v,i:lerp(lerp(lin('#dba04a'),lin('#bd7a2c'),min(1,max(0,.4+nz(v.co,120)))),lin('#5b2f10'),min(1,max(0,nz(v.co,260,4)*.75))))
samosa((-.075,-.040,.004),.036,.4); samosa((-.030,-.075,.004),.035,2.1)
b4=(.093,.036,.004); bowl(b4,.036,.028,'steel','#b9bcc0','#8f9398')     # old curry with a skin of oil
add(disc('cy',(b4[0],b4[1],.0265),.0345,lambda x,y_,q:.0018*nz((x,y_,0),5)+.001*(q>.93),40,90),'wet',lambda v,i:lerp(lerp(lin('#6a2a10'),lin('#3d170a'),min(1,max(0,.5+nz(v.co,80)))),lin('#d0641a'),min(1,max(0,(nz(v.co,130,8)-.12)*6))))
for x,y_ in on(b4,.024,9): lump((x,y_,.0275),(.0085,.0070,.0050),'wet',two('#5a2812','#3a170a',160),.2,2)
for k in range(13):      # chips
    x,y_=on((-.103,-.012),.026,1)[0]; s=k*3.1; add(disc('ch',(x,y_,.011+.0022*k*.7),.0185,lambda x,y_,q:.0050*(x*x-y_*y_*.6)+.0010*nz((x,y_,s),4),12,40,(RR.uniform(-.5,.5),RR.uniform(-.5,.5),RR.uniform(0,6))),'oily',two('#edc256','#c98a2a',170,.35,k))
def glass(c):
    add(lathe('gl',[(.0325,.092),(.0285,.03),(.026,.004),(.0005,.004)],64,c),'cola',lambda v,i:lerp(lin('#4a1b0c'),lin('#8a3c18'),min(1,max(0,(v.co.z-.02)*13+.35*max(0,-v.normal.x)))))
    add(disc('ct',(c[0],c[1],.0905),.0322,lambda x,y_,q:.0012*(q>.9)+.0006*nz((x,y_,0),7),20,64),'cola',lambda v,i:lerp(lin('#2a0d06'),lin('#a8764a'),min(1,max(0,(math.hypot(v.co.x-c[0],v.co.y-c[1])/.0322-.80)*5))))
    add(lathe('rim',[(.0325,.090),(.0330,.0975),(.0336,.0982),(.0336,.090)],64,c),'steel','#a9b6b6')
    for x,y_ in on(c,.020,5): v=[Vector(q)*.0088 for q in((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]; R=rot(.5); o=ob('ic',[R@q+Vector((x,y_,.0925)) for q in v],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]); add(o,'cola','#9a8578')
    for k in range(60): a=RR.uniform(0,2*pi); r=RR.uniform(.024,.031); add(ball('bb',(c[0]+r*cos(a),c[1]+r*sin(a),.0915),(RR.uniform(.0008,.0017),)*3,None,None,6,5),'cola','#b98a60')
glass((.150,.128,-.001))
seal('tamasic')
# ================= light, look, bake =================
studio(); 
for l in [o for o in S.objects if o.type=='LIGHT']: bpy.data.objects.remove(l)
def area(loc,e,sz,c):
    l=bpy.data.lights.new('a','AREA'); l.energy=e; l.size=sz; l.color=c; o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(Vector(loc)-Vector((0,0,0))).to_track_quat('Z','Y').to_euler(); S.collection.objects.link(o)
area((-.55,.45,.65),9.5,.22,(1,.88,.72)); area((.7,-.4,.55),2.0,.5,(.75,.92,1)); area((.2,.8,.35),2.6,.3,(1,.93,.85)); S.world.node_tree.nodes['Background'].inputs[1].default_value=.55
def lift(o):      # points buried inside the rice bake black: give them soft light instead
    d=o.data; c=d.color_attributes['lit']; F={MT[k].name:v for k,v in dict(rice=(.27,.25,.21),steel=(.13,.15,.16),brass=(.16,.10,.03)).items()}; seen=set()
    for p in d.polygons:
        f=F.get(d.materials[p.material_index].name)
        if f:
            for i in p.vertices:
                if i not in seen: seen.add(i); q=c.data[i].color; c.data[i].color=(max(q[0],f[0]),max(q[1],f[1]),max(q[2],f[2]),1)
    print('T LIFT',len(seen))
objs={n:bpy.data.objects[n] for n in('sattvic','tamasic')}
if MODE=='preview':
    S.cycles.samples=60; S.cycles.use_denoising=True; S.render.resolution_x=900; S.render.resolution_y=800; cd=bpy.data.cameras.new('c'); cd.lens=70; c=bpy.data.objects.new('c',cd); S.collection.objects.link(c); S.camera=c; l=(0,-.55,.50); c.location=l; c.rotation_euler=(Vector(l)-Vector((.01,.005,.012))).to_track_quat('Z','Y').to_euler()
    for i,n in enumerate(objs):
        for k,o in objs.items(): o.hide_render=k!=n
        S.render.filepath=OUT.replace('.png',f'{i}.png'); bpy.ops.render.render(write_still=True)
else:
    import os; os.makedirs(OUT,exist_ok=True); S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGB'; S.cycles.samples=int(A[2]) if len(A)>2 else 128; S.cycles.use_denoising=False; S.cycles.sample_clamp_indirect=3
    for n,o in objs.items():
        for k,q in objs.items(): q.hide_render=k!=n
        c=o.data.color_attributes.new('lit','FLOAT_COLOR','POINT'); o.data.color_attributes.active_color=c; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; S.render.bake.target='VERTEX_COLORS'; bpy.ops.object.bake(type='COMBINED'); lift(o); tone(o.data,OUT)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs.values()]
    bpy.ops.export_scene.gltf(filepath=OUT+'/raw.glb',use_selection=True,export_materials='NONE',export_normals=True,export_yup=True,export_vertex_color='ACTIVE',export_cameras=False,export_lights=False); print('T DONE')
