// Pranayama page: the glass body, seated. One breath (ph, br) drives everything: lungs, diaphragm, air, heartbeat and nerves.
// Model: blender/seated.py. Calm starts at the heart (band C) and spreads up and down through 12 bands. 1 = tense, 0 = calm.
import { WebGLRenderer, Scene, PerspectiveCamera, ShaderMaterial, TextureLoader, Mesh, PlaneGeometry, Group, Vector3, Vector2, Points, BufferGeometry, BufferAttribute, CatmullRomCurve3, AdditiveBlending, BackSide, NoColorSpace, LinearMipmapLinearFilter, LinearSRGBColorSpace } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { quality } from './quality.js';

const rad = Math.PI / 180, N = 12, C = 6;
const B = (x, y, z) => new Vector3(x, z, -y);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, t) => a + (b - a) * t, ease = (t) => t * t * (3 - 2 * t);
const depth = (z) => clamp((1.68 - z) / 0.86);

// centre (Blender), 1 = busy when tense, 0 = busy when calm
const ORGANS = { brain: [[0, -0.03, 1.607], 1], heart: [[0.018, -0.055, 1.205], 1], lungs: [[0, -0.018, 1.235], 1], liver: [[-0.04, -0.045, 1.095], 1], adrenals: [[0, 0.024, 1.09], 1], kidneys: [[0, 0.028, 1.045], 1], stomach: [[0.05, -0.045, 1.085], 0], colon: [[0, -0.05, 0.935], 0], gut: [[0, -0.05, 0.935], 0] };
// one entry per [data-step], same order. f: organs in focus, air: air stream, vag: calming nerve, mind: glass brain, dia: diaphragm
const KEYS = [
  { a: -76, el: 5, t: [0, -0.1, 1.165], hw: 0.5, hh: 0.56, air: 0.55, ring: 1, real: 1 },
  { a: -116, el: 4, t: [0, -0.07, 1.315], hw: 0.19, hh: 0.27, f: ['lungs'], air: 1, dia: 1 },
  { a: -74, el: 2, t: [0.005, -0.04, 1.36], hw: 0.17, hh: 0.27, f: ['heart', 'brain'], vag: 1 },
  { a: -90, el: 5, t: [0, -0.1, 1.165], hw: 0.5, hh: 0.56, tags: 1, vag: 0.6 },
  { a: -100, el: 3, t: [0, -0.05, 1.0], hw: 0.19, hh: 0.19, f: ['stomach', 'gut', 'colon'], vag: 0.6 },
  { a: -140, el: 10, t: [0, -0.032, 1.6], hw: 0.115, hh: 0.105, f: ['brain'], mind: 1 },
  { a: -52, el: 16, t: [0, -0.032, 1.6], hw: 0.115, hh: 0.105, f: ['brain'], mind: 1 },
  { a: -128, el: 3, t: [0, -0.1, 1.45], hw: 0.2, hh: 0.24, f: ['lungs'], air: 1 },
  { a: -84, el: 6, t: [0, -0.1, 1.165], hw: 0.5, hh: 0.56, air: 0.55, ring: 1, real: 1 },
  { a: -82, el: 44, t: [0.012, -0.72, 0.68], hw: 0.185, hh: 0.16, f: [], real: 1, plate: 1 },
  { a: -98, el: 3, t: [0, -0.05, 1.03], hw: 0.19, hh: 0.2, f: ['stomach', 'gut', 'colon'], vag: 0.8, eat: 1 },
  { a: -140, el: 10, t: [0, -0.032, 1.6], hw: 0.115, hh: 0.105, f: ['brain'], mind: 1 },
  { a: -78, el: 54, t: [0.006, -0.735, 0.68], hw: 0.172, hh: 0.14, f: [], real: 1, plate: 1 },
];
const PLATE = [0, -0.72, 0.664];
// the front of the chest and the belly move with the breath; skin, hair and beads move together
const CHEST = 'uniform float uBr; vec3 chest(vec3 p){ float a=exp(-dot(p-vec3(0.,1.25,.10),p-vec3(0.,1.25,.10))/.022), b=exp(-dot(p-vec3(0.,1.06,.10),p-vec3(0.,1.06,.10))/.014); return p+uBr*(a*vec3(p.x*.05,.0035,.0085)+b*vec3(0.,0.,.0095)); }\n';
// skin turns to glass from the chest outward: 1 = skin, 0 = glass
const SKIN = 'uniform float uSkin; float skinAt(vec3 p){ float d=length(p-vec3(0.,1.23,.05))/.62+.05*sin(p.x*41.+p.y*23.)*sin(p.y*37.-p.z*29.); float r=(1.-uSkin)*1.75-.07; return smoothstep(r-.07,r+.07,d); }\n';
const BAND = `uniform float uS[${N}]; float band(float d){ float x=clamp(d,0.,1.)*${N - 1}.; int i=int(floor(x)); int j=min(i+1,${N - 1}); return mix(uS[i],uS[j],fract(x)); }\nfloat dep(float y){ return (1.68-y)/.86; }\n`;
const LIT = 'const vec3 HOT=vec3(1.,.46,.16), COOL=vec3(.42,.95,.80), GOLD=vec3(1.,.78,.36);\n';

export async function start(root) {
  const canvas = root.querySelector('.stage canvas'), steps = [...root.querySelectorAll('[data-step]')], tags = [...root.querySelectorAll('.tag')], svg = root.querySelector('.leaders');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches, small = Math.min(innerWidth, innerHeight) < 700;
  const gl = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  gl.outputColorSpace = LinearSRGBColorSpace; const ratio = Math.min(devicePixelRatio, small ? 1.6 : 1.75); gl.setPixelRatio(ratio);
  const scene = new Scene(), cam = new PerspectiveCamera(24, 1, 0.05, 20), u = (v) => ({ value: v });
  const uS = u(new Array(N).fill(0)), uT = u(0), uRes = u(new Vector2(1, 1)), uBr = u(0), uPS = u(0), uPR = u(0), uClose = u(0), uPx = u(1), uMind = u(0), uBusy = u(1), uGrow = u(0), uVag = u(0), uAir = u(0), uOut = u(0), uDia = u(0), uHum = u(0), uRing = u(1), uHeart = u(new Vector3()), uSkin = u(1), uGutT = u(0), uDull = u(0), uEat = u(0), uGlu = u(1);

  const bg = new Mesh(new PlaneGeometry(2, 2), new ShaderMaterial({ uniforms: { uS, uRes, uBr, uT, uRing, uHeart }, depthWrite: false, depthTest: false, vertexShader: 'void main(){gl_Position=vec4(position.xy,1.,1.);}',
    fragmentShader: BAND + `uniform vec2 uRes; uniform vec3 uHeart; uniform float uBr,uT,uRing; void main(){ vec2 q=gl_FragCoord.xy/uRes; float s=band(1.05-q.y*1.1); bool w=uRes.x>uRes.y; vec2 c=w?vec2(.69,.5):vec2(.5,.7);
      float g=1.-smoothstep(0.,(w?.60:.52)+.05*uBr,length((q-c)*vec2(w?uRes.x/uRes.y*.62:.8,1.)));
      vec3 h=mix(vec3(.20,.055,.085),vec3(.66,.235,.17),g*.85), r=mix(vec3(.030,.145,.19),vec3(.17,.50,.49),g*.85);
      float d=length((gl_FragCoord.xy-uHeart.xy)/uRes.y)/uHeart.z, k=fract(d*1.9-uT*.10); float ring=(1.-smoothstep(0.,.05,abs(k-.5)-.004))*exp(-d*1.7)*uRing;
      r+=vec3(.95,.80,.48)*exp(-d*d*9.)*(.05+.20*uBr)*uRing+vec3(.75,.9,.7)*ring*.10; gl_FragColor=vec4(mix(r,h,s),1.); }` }));
  bg.frustumCulled = false; bg.renderOrder = -10; scene.add(bg);

  const tex = (n) => new TextureLoader().loadAsync(`/3d/${n}${small ? '-m' : ''}.webp`);
  const [gltf, map, yogi, cloth] = await Promise.all([new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/3d/seated.glb'), tex('organs'), tex('yogi'), tex('cloth')]);
  [map, yogi, cloth].forEach((m) => { m.flipY = false; m.colorSpace = NoColorSpace; m.minFilter = LinearMipmapLinearFilter; m.anisotropy = 4; }); gltf.scene.updateMatrixWorld(true);
  const pick = (n) => gltf.scene.getObjectByName(n), put = (n, m, order = 0) => { const o = typeof n === 'string' ? pick(n) : n; o.traverse((c) => { if (c.isMesh) { c.material = m; c.renderOrder = order; c.frustumCulled = false; } }); return o; };

  const VERT = BAND + `uniform float uT,uWave,uGutT; varying vec2 vU; varying float vS; varying vec3 vN,vV,vW; void main(){ vU=uv; vec4 w=modelMatrix*vec4(position,1.); vec3 n=normalize(mat3(modelMatrix)*normal); vS=band(dep(w.y));
      if(uWave>0.){ float k=sin(w.y*70.+w.x*46.-uGutT*2.1)*.5+.5; w.xyz+=n*(k*k*.0046*(1.-vS)-.0012*vS)*uWave; }
      vN=n; vW=w.xyz; vV=normalize(cameraPosition-w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }`;
  const VARY = 'varying vec2 vU; varying float vS; varying vec3 vN,vV,vW; ';
  const org = {};
  for (const [n, [c, hot]] of Object.entries(ORGANS)) {
    const brain = n === 'brain', m = new ShaderMaterial({ transparent: brain, uniforms: { uS, uT, uGutT, uDull: u(0), uMind, map: u(map), uWave: u(hot || reduced ? 0 : 1), uHot: u(hot), uDim: u(0) }, vertexShader: VERT,
      fragmentShader: LIT + VARY + `uniform sampler2D map; uniform float uHot,uDim,uMind,uDull; void main(){ vec3 c=texture2D(map,vU).rgb; float busy=mix(1.-vS,vS,uHot);
        float rim=pow(1.-abs(dot(normalize(vN),normalize(vV))),2.2); vec3 glow=mix(COOL,HOT,vS); float l=dot(c,vec3(.3,.6,.1));
        vec3 quiet=mix(vec3(l),glow*l,.35)*.62; vec3 col=mix(quiet,c*1.08,uHot>.5?.80+.20*busy:.12+.88*busy); col*=mix(vec3(1.),mix(vec3(.86,.99,.97),vec3(1.16,.74,.56),vS),uHot*.8); col+=glow*rim*(.18+.5*busy);
        col=mix(col,mix(vec3(.06,.24,.27),vec3(.34,.11,.12),vS)+col*.22,uDim); col=mix(col,vec3(l)*vec3(.74,.60,.42)*.86,uDull); float a=1.; ${brain ? 'a=mix(1.,.05+.42*rim+.10*(1.-l),uMind); col=mix(col,mix(vec3(.62,.93,.90),vec3(1.,.72,.55),vS),uMind*.7);' : ''} gl_FragColor=vec4(col,a); }` });
    const o = put(n, m), g = new Group(); g.position.copy(B(...c)); scene.add(g); g.updateMatrixWorld(true); g.attach(o); org[n] = { g, m, d: depth(c[2]) };
  }
  const seen = { transparent: true, depthWrite: false }, shared = { uS, uT, uClose, uWave: u(0) };
  put('bones', new ShaderMaterial({ ...seen, uniforms: shared, vertexShader: VERT, fragmentShader: 'uniform float uClose; ' + VARY + 'void main(){ float r=1.-abs(dot(normalize(vN),normalize(vV))); gl_FragColor=vec4(mix(vec3(.80,.96,.92),vec3(1.,.84,.70),vS),(.07+.34*r*r)*(1.-uClose*.72)); }' }), 3);
  // the diaphragm flattens as the lungs fill
  put('diaphragm', new ShaderMaterial({ transparent: true, depthTest: false, side: BackSide, uniforms: { uBr, uDia }, vertexShader: 'uniform float uBr; varying vec2 vU; varying vec3 vN,vV; void main(){ vU=uv; vec4 w=modelMatrix*vec4(position,1.); w.y-=uBr*.034*(1.-pow(uv.y,2.5)); vN=normalize(mat3(modelMatrix)*normal); vV=normalize(cameraPosition-w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: 'uniform float uDia; varying vec2 vU; varying vec3 vN,vV; void main(){ float f=.5+.5*sin(vU.x*420.); float mid=1.-smoothstep(.25,.45,vU.y); float l=.55+.45*abs(dot(normalize(vN),normalize(vV))); vec3 c=mix(mix(vec3(.80,.30,.26),vec3(.98,.52,.42),f),vec3(1.,.84,.74),mid*.8)*l; gl_FragColor=vec4(c,uDia*.92*(1.-smoothstep(.93,1.,vU.y))); }' }), 1);
  // hair, beads and cloth are solid while there is skin, and leave a faint outline in glass
  const lit = (n, t) => { const o = pick(n), c = t ? 'texture2D(map,vC.xy).rgb' : 'vC'; o.traverse((q) => { if (q.isMesh && !t) q.geometry.setAttribute('col', q.geometry.attributes.color); });
    const vert = CHEST + `${t ? '' : 'attribute vec3 col;'} varying vec3 vC,vW,vN,vV; void main(){ vC=${t ? 'vec3(uv,0.)' : 'col'}; vec4 w=modelMatrix*vec4(position,1.); w.xyz=chest(w.xyz); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); vV=normalize(cameraPosition-w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }`;
    if (n !== 'mat') { const g = o.clone(true); put(g, new ShaderMaterial({ ...seen, blending: AdditiveBlending, uniforms: { uBr, uSkin, uClose, uS }, vertexShader: vert, fragmentShader: SKIN + `uniform float uClose,uS[${N}]; varying vec3 vC,vW,vN,vV; void main(){ float r=1.-abs(dot(normalize(vN),normalize(vV))); gl_FragColor=vec4(mix(vec3(.55,.95,.88),vec3(1.,.55,.35),uS[2]),r*r*.13*(1.-skinAt(vW))*(1.-uClose)); }` }), 6); scene.attach(g); ghosts.push(g); }
    put(o, new ShaderMaterial({ uniforms: { uBr, uSkin, uS, map: u(t) }, vertexShader: vert, fragmentShader: SKIN + `uniform sampler2D map; uniform float uS[${N}]; varying vec3 vC,vW,vN,vV; void main(){ ${n === 'mat' ? '' : 'if(skinAt(vW)<.5) discard;'} vec3 c=${c}; ${n === 'mat' ? 'c*=mix(vec3(.86,.90,.90),vec3(.95,.55,.45),uS[' + (N - 1) + ']); vec3 pl=vW.y>.668?vec3(.20,.33,.34)*(.55+.55*max(0.,normalize(vN).y)):vec3(.46,.21,.15); c=mix(pl*mix(vec3(1.),vec3(1.2,.7,.6),uS[2]),c*1.35,uSkin);' : ''} gl_FragColor=vec4(c,1.); }` }), -1); scene.attach(o); return o; };
  const ghosts = [], wear = [lit('clothes', cloth), lit('hair'), lit('beads')], mat = lit('mat', cloth);
  // the skin: first its depth, then only the nearest layer, as real skin or as glass
  const skin = pick('seated'), pre = skin.clone(true); put(pre, new ShaderMaterial({ colorWrite: false, transparent: true, polygonOffset: true, polygonOffsetFactor: 1.5, polygonOffsetUnits: 4, uniforms: { uBr }, vertexShader: CHEST + 'void main(){vec4 w=modelMatrix*vec4(position,1.); w.xyz=chest(w.xyz); gl_Position=projectionMatrix*viewMatrix*w;}', fragmentShader: 'void main(){gl_FragColor=vec4(0.);}' }), 5);
  put(skin, new ShaderMaterial({ ...seen, uniforms: { ...shared, uHum, uSkin, uBr, map: u(yogi) }, vertexShader: CHEST + VERT.replace('vS=band(dep(w.y));', 'w.xyz=chest(w.xyz); vS=band(dep(w.y));'), fragmentShader: LIT + SKIN + 'uniform sampler2D map; uniform float uT,uClose,uHum; ' + VARY + `void main(){ vec3 nn=normalize(vN),vv=normalize(vV); float r=1.-max(0.,dot(nn,vv)); float edge=4.*vS*(1.-vS); vec3 c=mix(vec3(.70,1.,.93),vec3(1.,.66,.44),vS);
      float l=max(0.,dot(nn,normalize(vec3(-.5,.7,.6)))); float a=.045+.10*l*l+.72*pow(r,2.4)+edge*.30; a*=1.-uClose*.45;
      float d=length(vW-vec3(0.,1.54,.12)); float hum=pow(.5+.5*sin(d*170.-uT*22.),4.)*exp(-d*7.5)*uHum; vec4 g=vec4(mix(c+edge*.3,GOLD,min(1.,hum*1.6)),a+hum*.75);
      float k=skinAt(vW); vec3 s=texture2D(map,vU).rgb; s+=vec3(1.,.90,.78)*pow(max(0.,dot(nn,normalize(vv+normalize(vec3(-.5,.8,.7))))),26.)*.10; float rim=4.*k*(1.-k); gl_FragColor=mix(g,vec4(s,1.),k)+vec4(GOLD*rim*.55,rim*.25); }` }), 6);
  [skin, pre, pick('bones'), pick('diaphragm')].forEach((o) => scene.attach(o));
  // a pool of light on the floor
  const floor = new Mesh(new PlaneGeometry(1.7, 1.3), new ShaderMaterial({ ...seen, blending: AdditiveBlending, uniforms: { uBr, uS, uClose }, vertexShader: 'varying vec2 vU; void main(){ vU=uv-.5; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `uniform float uBr,uClose,uS[${N}]; varying vec2 vU; void main(){ float d=length(vU)*2.; gl_FragColor=vec4(mix(vec3(.35,.72,.62),vec3(.8,.32,.18),uS[${N - 1}]),pow(max(0.,1.-d),1.6)*(.34+.12*uBr)*(1.-uClose)); }` }));
  floor.rotation.x = -Math.PI / 2; floor.position.copy(B(0, -0.17, 0.655)); floor.renderOrder = -5; scene.add(floor);

  // ---- food: two plates in front of the mat, loaded when the reader is on the way there ----
  const plates = [], shade = new Mesh(new PlaneGeometry(0.46, 0.46), new ShaderMaterial({ ...seen, uniforms: { uA: u(0) }, vertexShader: 'varying vec2 vU; void main(){ vU=uv-.5; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'uniform float uA; varying vec2 vU; void main(){ gl_FragColor=vec4(.0,.05,.06,uA*.62*(1.-smoothstep(.27,.5,length(vU)))); }' }));
  shade.rotation.x = -Math.PI / 2; shade.position.copy(B(PLATE[0], PLATE[1], PLATE[2] - 0.003)); shade.renderOrder = -4; scene.add(shade); let asked = false;
  const cook = () => { asked = true; new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/3d/food.glb').then((f) => { ['tamasic', 'sattvic'].forEach((n) => { const o = f.scene.getObjectByName(n), g = new Group(), m = new ShaderMaterial({ transparent: true, uniforms: { uA: u(0) },
      vertexShader: 'attribute vec3 col; varying vec3 vC,vN,vV; void main(){ vC=col; vec4 w=modelMatrix*vec4(position,1.); vN=normalize(mat3(modelMatrix)*normal); vV=normalize(cameraPosition-w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }', fragmentShader: 'uniform float uA; varying vec3 vC,vN,vV; void main(){ float s=pow(max(0.,dot(normalize(vN),normalize(normalize(vV)+normalize(vec3(-.6,.8,-.3))))),40.); gl_FragColor=vec4(vC*1.06+s*.10,uA); }' });
      o.traverse((q) => { if (q.isMesh) { q.geometry.setAttribute('col', q.geometry.attributes.color); q.material = m; q.renderOrder = 8; } }); g.add(o); g.position.copy(B(...PLATE)); g.visible = false; scene.add(g); plates.push({ g, m, k: 0 }); }); }).catch((e) => { asked = false; console.warn('Plates not loaded:', e); }); };
  // the meal on its way: stomach, then gut. Some points stay in the colon: the bacteria that live there
  const tract = new CatmullRomCurve3([[0.006, 0, 1.24], [0.012, -0.008, 1.155], [0.052, -0.026, 1.128], [0.07, -0.045, 1.09], [0.052, -0.066, 1.052], [0.012, -0.074, 1.04], [-0.018, -0.062, 1.03], [0.05, -0.052, 0.965], [-0.05, -0.052, 0.96], [0.054, -0.07, 0.945], [-0.054, -0.07, 0.94], [0.054, -0.052, 0.925], [-0.054, -0.06, 0.912], [0.05, -0.06, 0.892], [-0.04, -0.06, 0.876], [0.02, -0.055, 0.862]].map((q) => B(...q))).getSpacedPoints(200);
  const home = new CatmullRomCurve3([[-0.062, -0.045, 0.852], [-0.084, -0.042, 0.9], [-0.084, -0.042, 0.97], [-0.045, -0.072, 0.998], [0.045, -0.072, 1.0], [0.086, -0.038, 1.0], [0.086, -0.034, 0.92], [0.058, -0.036, 0.855]].map((q) => B(...q))).getSpacedPoints(100);
  const en = 190, ep = new Float32Array(en * 3), ek = new Float32Array(en * 2), eu = []; for (let i = 0; i < en; i++) { eu.push({ u: (i * 0.618) % 1, j: [Math.sin(i * 12.9), Math.sin(i * 78.2), Math.sin(i * 37.7)], bug: i % 5 < 2 }); ek[i * 2] = eu[i].bug ? 1 : 0; ek[i * 2 + 1] = (i * 0.37) % 1; }
  const eg = new BufferGeometry(); eg.setAttribute('position', new BufferAttribute(ep, 3)); eg.setAttribute('k', new BufferAttribute(ek, 2));
  const meal = new Points(eg, new ShaderMaterial({ ...seen, depthTest: false, uniforms: { uPx, uEat, uDull, uT }, vertexShader: 'attribute vec2 k; uniform float uPx,uDull,uT; varying vec2 vK; varying float vT; void main(){ vK=k; vT=.5+.5*sin(uT*(1.2+k.y*1.6)+k.y*40.); vec4 m=viewMatrix*vec4(position,1.); gl_Position=projectionMatrix*m; gl_PointSize=uPx*(k.x>.5?.0046+.0016*vT:mix(.0062,.0088,uDull))/-m.z; }',
    fragmentShader: 'uniform float uEat,uDull; varying vec2 vK; varying float vT; void main(){ float r=length(gl_PointCoord-.5)*2.; if(r>1.) discard; float z=sqrt(1.-r*r); vec3 a=vK.y<.4?vec3(.98,.80,.34):vK.y<.7?vec3(.55,.80,.30):vec3(.98,.95,.86); vec3 b=vK.y<.5?vec3(.52,.27,.10):vec3(.80,.48,.16); vec3 c=mix(a,b,uDull)*(.45+.65*z); float al=1.; if(vK.x>.5){ c=mix(vec3(.62,1.,.62),vec3(.5,.5,.4),uDull)*(.7+.5*vT); al=mix(.35+.65*vT,.10,uDull); } gl_FragColor=vec4(c,al*uEat*(1.-smoothstep(.8,1.,r))); }' }));
  meal.frustumCulled = false; meal.renderOrder = 7; meal.visible = false; scene.add(meal);
  const digest = (dt) => { const D = uDull.value; for (let i = 0; i < en; i++) { const e = eu[i]; if (!e.bug) e.u = (e.u + dt * mix(0.050, 0.012, D)) % 1; const line = e.bug ? home : tract, x = (e.bug ? e.u : mix(e.u, Math.pow(e.u, 2.6) * 0.8, D)) * (line.length - 1.01), k = Math.floor(x), p = line[k], q = line[k + 1], j = e.bug ? 0.010 : x < 80 ? 0.014 : 0.006;
      ep[i * 3] = mix(p.x, q.x, x - k) + e.j[0] * j; ep[i * 3 + 1] = mix(p.y, q.y, x - k) + e.j[1] * j; ep[i * 3 + 2] = mix(p.z, q.z, x - k) + 0.016 + e.j[2] * j * 0.4; } eg.attributes.position.needsUpdate = true; };

  const line = (n, uni, body, grow = '') => scene.attach(put(n, new ShaderMaterial({ ...seen, blending: AdditiveBlending, uniforms: { uS, uT, uPS, uPR, uVag, uMind, uBusy, uGrow, uGlu, ...uni }, vertexShader: BAND + `uniform float uGrow; varying float vL,vS; void main(){ vL=uv.x; vec4 w=modelMatrix*vec4(position,1.); ${grow} vS=band(dep(w.y)); gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: LIT + 'uniform float uT,uPS,uPR,uVag,uMind,uBusy,uGrow,uGlu; varying float vL,vS; void main(){ vec3 c; ' + body + ' gl_FragColor=vec4(c,1.); }' }), 4));
  line('nerves_stress', {}, 'float k=pow(1.-fract((uPS-vL)/.075),5.); c=vec3(1.,.50,.12)*(.05+vS*(.45+1.7*k))*(1.-uMind);');
  line('nerves_rest', {}, 'float k=pow(1.-fract((uPR-vL)/.15),2.2); c=vec3(.30,1.,.78)*(.08+(1.-vS)*(.35+.35*uVag+(1.1+1.5*uVag)*k))*(1.-uMind*.85);');
  // busy mind: sparks everywhere. steady mind: the web dims and one path carries the light
  line('mind_web', {}, 'float id=floor(vL*31.); float fl=pow(.5+.5*sin(uT*(3.+fract(id*.37)*6.)+id*2.4),6.); float k=pow(1.-fract(vL*14.-uT*1.6),4.); c=mix(vec3(.25,.62,.62)*(.20+.25*k*k),vec3(1.,.52,.22)*(.16+1.5*fl)+vec3(1.,.8,.6)*k*fl,uBusy)*uMind*uGlu;');
  line('mind_path', {}, 'float k=pow(1.-fract((uT*.055-vL)/.12),2.4); c=GOLD*(.10+.22*uGrow+(1.-uBusy)*(.22+.85*k)*(.55+.35*uGrow))*uMind*uGlu;', 'w.xyz+=normalize(mat3(modelMatrix)*normal)*(-.0005+.0010*uGrow);');

  // air: nose, throat, windpipe, lungs. It moves with the breath, in and out
  const way = [-1, 1].map((s) => new CatmullRomCurve3([[0, -0.36, 1.47], [0, -0.25, 1.5], [s * 0.008, -0.158, 1.533], [s * 0.004, -0.115, 1.548], [0, -0.066, 1.525], [0, -0.05, 1.455], [0, -0.042, 1.37], [0, -0.028, 1.29], [s * 0.035, -0.022, 1.257], [s * 0.08, -0.02, 1.215]].map((q) => B(...q))).getSpacedPoints(80));
  const n = small ? 170 : 260, pos = new Float32Array(n * 3), al = new Float32Array(n), air = []; let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < n; i++) air.push({ u: rnd(), s: i % 2, v: 0.7 + rnd() * 0.6, x: rnd() * 2 - 1, y: rnd() * 2 - 1, z: rnd() * 2 - 1 });
  const ag = new BufferGeometry(); ag.setAttribute('position', new BufferAttribute(pos, 3)); ag.setAttribute('al', new BufferAttribute(al, 1));
  const puffs = new Points(ag, new ShaderMaterial({ ...seen, depthTest: false, blending: AdditiveBlending, uniforms: { uPx, uAir, uOut }, vertexShader: 'attribute float al; uniform float uPx; varying float vA; void main(){ vA=al; vec4 m=viewMatrix*vec4(position,1.); gl_Position=projectionMatrix*m; gl_PointSize=uPx*.0085/-m.z; }',
    fragmentShader: 'uniform float uAir,uOut; varying float vA; void main(){ float r=length(gl_PointCoord-.5)*2.; float a=pow(max(0.,1.-r),1.8); gl_FragColor=vec4(mix(vec3(.62,1.,.95),vec3(1.,.72,.38),uOut)*a*vA*uAir*1.25,1.); }' }));
  puffs.frustumCulled = false; puffs.renderOrder = 7; scene.add(puffs);
  let nos = 0; // which nostril: -1, 0 (both), 1
  const blow = (dt, flow) => { for (let i = 0; i < n; i++) { const a = air[i]; a.u += dt * flow * a.v * 0.42; if (a.u > 1) a.u -= 1; if (a.u < 0) a.u += 1;
      const f = a.u * 79, k = Math.floor(f), w = way[a.s], p = w[k], q = w[k + 1], out = Math.max(0, 1 - a.u / 0.3), deep = clamp((a.u - 0.78) / 0.22), j = 0.0028 + 0.035 * out * out;
      const side = nos * (0.0085 * clamp(1 - Math.abs(a.u - 0.26) / 0.2) + 0.075 * out), own = 1 - Math.abs(nos) * clamp((0.45 - a.u) / 0.1);
      pos[i * 3] = mix(p.x, q.x, f - k) * own + side + a.x * (j + 0.03 * deep); pos[i * 3 + 1] = mix(p.y, q.y, f - k) + a.z * (j + 0.075 * deep); pos[i * 3 + 2] = mix(p.z, q.z, f - k) + a.y * (j + 0.04 * deep);
      al[i] = (a.u > 0.42 && a.u < 0.78 ? 0.5 : 1) * Math.min(1, a.u / 0.12) * (1 - ease(clamp((a.u - 0.9) / 0.1))) * (0.35 + 0.65 * Math.min(1, Math.abs(flow))); } ag.attributes.position.needsUpdate = ag.attributes.al.needsUpdate = true; };

  // ---- layout ----
  let W = 1, H = 1, region, wide, centers = [];
  const measure = () => {
    W = canvas.clientWidth; H = canvas.clientHeight; gl.setSize(W, H, false); gl.getDrawingBufferSize(uRes.value); wide = W / H > 1;
    centers = steps.map((s) => { const r = s.getBoundingClientRect(); return r.top + scrollY + r.height / 2; });
    region = wide ? { x: W * 0.42, y: H * 0.09, w: W * 0.55, h: H * 0.86 } : { x: 0, y: H * 0.1, w: W, h: H * 0.455 }; svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  };
  const q = quality(gl, ratio, measure);

  // ---- choices: a stop with two states opens in the first and settles into the second by itself; a tap wins until you scroll on ----
  const sel = steps.map(() => 0), auto = steps.map((s) => s.querySelectorAll('[data-pick]').length === 2); let stop = -1, since = 0, tapped = false;
  const choose = (i, k) => { sel[i] = k; const bs = steps[i].querySelectorAll('[data-pick]'); bs.forEach((b, j) => b.setAttribute('aria-pressed', String(j === k))); };
  root.addEventListener('click', (e) => { const b = e.target.closest('[data-pick]'); if (!b) return; const i = steps.indexOf(b.closest('[data-step]')); tapped = true; choose(i, [...steps[i].querySelectorAll('[data-pick]')].indexOf(b)); if (i === 7) { ph = 0; nadi = 0; } });
  const where = (now) => {
    const y = scrollY + innerHeight / 2, L = centers.length - 1; let i = 0, f = 0;
    if (y >= centers[L]) i = L; else if (y > centers[0]) { while (i < L && y >= centers[i + 1]) i++; f = (y - centers[i]) / (centers[i + 1] - centers[i]); }
    const st = f > 0.55 ? i + 1 : i; if (st !== stop) { stop = st; since = now; tapped = false; if (auto[st]) choose(st, 0); }
    if (auto[st] && !tapped && now - since > 4200 && !sel[st]) choose(st, 1);
    return Math.min(L, i + ease(clamp((f - 0.22) / 0.6)));
  };

  // ---- one minute with the figure ----
  const guide = root.querySelector('.guide'), word = guide.querySelector('.word'), num = guide.querySelector('.num'), left = guide.querySelector('.left'), go = guide.querySelector('button');
  let run = 0, shownNum = ''; // run: breaths left
  const say = (el, t) => { if (el.textContent !== t) el.textContent = t; };
  const end = (t) => { run = 0; guide.classList.remove('on'); say(word, ''); say(num, ''); shownNum = ''; say(left, t); say(go, t ? 'Go again' : 'Start one minute'); };
  go.addEventListener('click', () => { if (run) return end(''); run = 6; ph = 0; guide.classList.add('on'); say(go, 'Stop'); });

  // heart and breath, drawn as they happen
  const tr = root.querySelector('.trace'), tc = tr.getContext('2d'), log = [];
  const trace = () => { const r = Math.min(2, devicePixelRatio), w = tr.clientWidth, h = tr.clientHeight; if (!w) return; if (tr.width !== Math.round(w * r)) { tr.width = Math.round(w * r); tr.height = Math.round(h * r); } tc.setTransform(r, 0, 0, r, 0, 0); tc.clearRect(0, 0, w, h);
    const T = uT.value, x = (t) => w - ((T - t) / 12) * w; if (!log.length) return; tc.beginPath(); tc.moveTo(x(log[0][0]), h); for (const [t, b] of log) tc.lineTo(x(t), h - 6 - b * (h * 0.42)); tc.lineTo(w, h); tc.closePath(); tc.fillStyle = 'rgba(169,236,216,.28)'; tc.fill();
    tc.beginPath(); for (const [t, , k] of log) tc.lineTo(x(t), h * 0.42 - k * h * 0.34); tc.strokeStyle = '#ffb552'; tc.lineWidth = 2.5; tc.lineJoin = 'round'; tc.stroke(); };

  const su = root.querySelector('.sugar'), sc = su.getContext('2d'); let st = 0;
  const g = (x, m, w) => Math.exp(-(((x - m) / w) ** 2)), sugarAt = (x, D) => 0.34 + mix(0.24 * g(x, 0.34, 0.24), 0.60 * g(x, 0.22, 0.12) - 0.25 * g(x, 0.60, 0.15), D) * Math.min(1, x / 0.08);
  const sugar = (D) => { const r = Math.min(2, devicePixelRatio), w = su.clientWidth, h = su.clientHeight; if (!w) return; if (su.width !== Math.round(w * r)) { su.width = Math.round(w * r); su.height = Math.round(h * r); } sc.setTransform(r, 0, 0, r, 0, 0); sc.clearRect(0, 0, w, h); const y = (v) => h - 5 - v * (h - 12), col = D > 0.5 ? '#ffb552' : '#a9ecd8';
    sc.setLineDash([3, 6]); sc.strokeStyle = 'rgba(255,255,255,.4)'; sc.lineWidth = 1.5; sc.beginPath(); sc.moveTo(0, y(0.34)); sc.lineTo(w, y(0.34)); sc.stroke(); sc.setLineDash([]);
    for (const [to, a] of [[1, 0.35], [st, 1]]) { sc.globalAlpha = a; sc.beginPath(); for (let i = 0; i <= 90; i++) { const x = (i / 90) * to; sc.lineTo(x * (w - 8), y(sugarAt(x, D))); } sc.strokeStyle = col; sc.lineWidth = 3; sc.lineJoin = sc.lineCap = 'round'; sc.stroke(); } sc.globalAlpha = 1; sc.beginPath(); sc.arc(st * (w - 8), y(sugarAt(st, D)), 6, 0, 7); sc.fillStyle = '#fff'; sc.fill(); };

  let p = 0, last = 0, ph = 0, hp = 0, nadi = 0, vis = false, raf = 0, sway = 0, tagged = -1; const S = uS.value, v = new Vector3(), dim = Object.fromEntries(Object.keys(org).map((k) => [k, 0]));
  const at = (d) => { const x = clamp(d) * (N - 1), i = Math.floor(x); return mix(S[i], S[Math.min(N - 1, i + 1)], x - i); };

  const frame = (now) => {
    raf = 0; const raw = now - last, dt = Math.min(0.05, raw / 1000 || 0.016); last = now; if (vis) q(raw);
    const goal = where(now); p = reduced ? Math.round(goal) : p + (goal - p) * (1 - Math.exp(-dt * 8));
    const cur = Math.round(p), tense = stop === 3 && sel[3] === 0 ? 1 : 0, k = 1 - Math.exp(-dt * (reduced ? 99 : tense ? 13 : 5)); if (run && stop !== 8) end('');
    S[C] += (tense - S[C]) * k; for (let i = 1; i < N; i++) for (const j of [C - i, C + i]) if (j >= 0 && j < N) S[j] += (S[j - Math.sign(j - C)] - S[j]) * k;
    if (root.dataset.mode !== (tense ? 'stress' : 'rest')) root.dataset.mode = tense ? 'stress' : 'rest';
    // the breath: 4 seconds in, 6 out when calm
    const sl = at(org.lungs.d), sh = at(org.heart.d), fi = mix(0.4, 0.48, sl); const step = reduced && !run ? 0 : dt / mix(10, 2.6, sl); ph += step; if (ph >= 1) { ph -= 1; nadi++; if (run && --run === 0) end('Done. Notice how you feel.'); }
    const inn = ph < fi, br = inn ? ease(ph / fi) : 1 - ease((ph - fi) / (1 - fi)), flow = step ? (inn ? Math.sin((ph / fi) * Math.PI) : -Math.sin(((ph - fi) / (1 - fi)) * Math.PI) * 0.72) * mix(1, 1.8, sl) : 0; uBr.value = reduced ? 0.5 : br;
    if (!reduced) { uT.value += dt; uPS.value += dt * 0.5; uPR.value += dt * (inn ? 0.05 : 0.17); uGutT.value += dt * mix(1, 0.3, uDull.value); }
    // the heart runs a little faster on the breath in, slower on the breath out
    if (!reduced) hp = (hp + dt * mix(1.02 * (1 + 0.24 * (2 * br - 1)), 1.95, sh)) % 1;
    const beat = Math.exp(-Math.pow((hp - 0.12) / 0.07, 2)) + 0.55 * Math.exp(-Math.pow((hp - 0.36) / 0.08, 2)); org.heart.g.scale.setScalar(1 + beat * mix(0.06, 0.12, sh));
    const amp = mix(0.15, 0.05, sl), b = uBr.value; org.lungs.g.scale.set(1 + amp * 0.75 * b, 1 + amp * 0.6 * b, 1 + amp * b); org.lungs.g.position.y = 1.235 - 0.014 * b * (1 - sl);
    org.adrenals.g.scale.setScalar(1 + 0.22 * at(org.adrenals.d) * (0.6 + 0.4 * Math.sin(uT.value * 9)));
    const drop = -0.007 * b * (1 - sl); for (const o of ['liver', 'stomach']) org[o].g.position.y = ORGANS[o][0][2] + drop;

    const i = Math.min(Math.floor(p), KEYS.length - 2), t = p - i, a = KEYS[i], z = KEYS[i + 1], m = (f) => mix(a[f] || 0, z[f] || 0, t), near = KEYS[cur], to = (x, w, s = 6) => { x.value += (w - x.value) * (1 - Math.exp(-dt * (reduced ? 99 : s))); };
    for (const o in org) { const want = near.f && !near.f.includes(o) ? 1 : 0; dim[o] += (want - dim[o]) * (1 - Math.exp(-dt * 7)); org[o].m.uniforms.uDim.value = dim[o] * 0.8; }
    to(uClose, near.f ? 1 : 0); to(uMind, near.mind || 0, 4); to(uVag, near.vag || 0); to(uAir, near.air || 0); to(uDia, near.dia || 0); pick1.visible = uDia.value > 0.01; to(uRing, near.ring || 0, 3); to(uOut, inn ? 0 : 1, 5); org.brain.m.depthWrite = uMind.value < 0.3;
    to(uBusy, cur < 5 || ((cur === 5 || cur === 11) && !sel[cur]) ? 1 : 0, 1.8);
    uSkin.value = reduced ? near.real || 0 : ease(clamp(m('real') * 1.25 - 0.125)); const all = uSkin.value > 0.995, none = uSkin.value < 0.005;
    for (const o in org) org[o].g.visible = !all; inner.forEach((o) => { o.visible = !all; }); wear.forEach((o) => { o.visible = !none; }); ghosts.forEach((o) => { o.visible = !all && uClose.value < 0.98; });
    to(uDull, cur === 10 && !sel[10] ? 1 : 0, 2.2); to(uEat, near.eat || 0, 5); for (const o of ['stomach', 'gut', 'colon']) org[o].m.uniforms.uDull.value = uDull.value * 0.75; org.stomach.g.scale.setScalar(1 + 0.10 * uDull.value);
    meal.visible = uEat.value > 0.01; if (meal.visible) digest(reduced ? 0 : dt);
    if (cur === 11) { st = reduced ? 1 : (st + dt / 7) % 1; const D = clamp(uBusy.value); sugar(D); uGlu.value = reduced ? 1 : 0.45 + 1.0 * sugarAt(st, D); } else uGlu.value += (1 - uGlu.value) * 0.1;
    if (!asked && p > 5) cook(); const on = m('plate') > 0.02; plates.forEach((q, j) => { const want = on && sel[cur === 12 ? 12 : 9] === j ? 1 : 0; q.k += (want - q.k) * (1 - Math.exp(-dt * (reduced ? 99 : want ? 5 : 9))); const e = q.k; q.g.visible = e > 0.01; q.m.uniforms.uA.value = clamp(e * 1.6 - 0.3) * clamp(m('plate') * 2); q.g.rotation.y = (1 - e) * (want ? -1.1 : 1.1); q.g.position.y = PLATE[2] + (1 - e) * (want ? 0.05 : -0.02); }); shade.material.uniforms.uA.value = plates.length ? m('plate') : 0; to(uGrow, cur === 6 ? sel[6] : 0, 1.1);
    const kind = stop === 7 ? sel[7] : 0; to(uHum, kind === 2 && !inn && !reduced ? 1 : 0, 5); const side = kind === 1 ? (inn === (nadi % 2 === 0) ? 1 : -1) : 0; nos += (side - nos) * (1 - Math.exp(-dt * 7));
    if (uAir.value > 0.01) blow(dt, flow); puffs.visible = uAir.value > 0.01; pick0.forEach((o) => { o.visible = uMind.value > 0.01; });
    if (stop === 7) say(ways, reduced ? '' : kind === 1 ? `${inn ? 'In' : 'Out'} through the ${side > 0 ? 'left' : 'right'}` : kind === 2 ? (inn ? 'Breathe in' : 'Hum, gently') : inn ? 'Breathe in' : 'Breathe out');
    if (run) { const s = inn ? 4 - Math.floor(ph * 10) : 10 - Math.floor(ph * 10), txt = String(Math.max(1, s)); say(word, inn ? 'Breathe in' : 'Breathe out'); if (txt !== shownNum) { shownNum = txt; num.textContent = txt; } say(left, `Breath ${7 - run} of 6`); }
    if (!reduced) { log.push([uT.value, br, beat]); while (log[0][0] < uT.value - 12.2) log.shift(); } if (cur === 2) trace();

    sway += dt * 0.35; const asp = region.w / region.h, tan = Math.tan(12 * rad), d = Math.max(m('hh') / tan, m('hw') / (tan * asp));
    const an = (m('a') + (reduced ? 0 : Math.sin(sway) * 5)) * rad, el = m('el') * rad, T = [0, 1, 2].map((c) => mix(a.t[c], z.t[c], t));
    cam.fov = 24; cam.aspect = asp; cam.position.copy(B(T[0] + d * Math.cos(el) * Math.cos(an), T[1] + d * Math.cos(el) * Math.sin(an), T[2] + d * Math.sin(el))); cam.lookAt(B(...T)); cam.setViewOffset(region.w, region.h, -region.x, -region.y, W, H); cam.updateMatrixWorld();
    uPx.value = (region.h * gl.getPixelRatio()) / (2 * tan); v.copy(B(0, -0.05, 1.2)).project(cam); uHeart.value.set(((v.x + 1) / 2) * uRes.value.x, ((v.y + 1) / 2) * uRes.value.y, (0.56 / (d * tan)) * (region.h / H));
    const show = near.tags && Math.abs(p - cur) < 0.12 ? 1 : 0; if (show !== tagged) { tagged = show; root.classList.toggle('tagged', !!show); } if (show) label();
    gl.render(scene, cam); if (vis) raf = requestAnimationFrame(frame);
  };
  const pick1 = scene.getObjectByName('diaphragm'), inner = ['bones', 'nerves_stress', 'nerves_rest'].map((n) => scene.getObjectByName(n)).filter(Boolean); const pick0 = [scene.getObjectByName('mind_web'), scene.getObjectByName('mind_path')], ways = root.querySelector('.now');
  const lines = tags.map(() => { const l = document.createElementNS('http://www.w3.org/2000/svg', 'path'); svg.append(l); return l; });
  const label = () => {
    const sides = { l: [], r: [] };
    tags.forEach((el, i) => { v.copy(B(...el.dataset.at.split(',').map(Number))).project(cam); sides[el.dataset.side].push({ el, i, x: ((v.x + 1) / 2) * W, y: ((1 - v.y) / 2) * H, h: el.offsetHeight, w: el.offsetWidth }); });
    for (const s of ['l', 'r']) { let min = region.y + (wide ? 0 : 4); sides[s].sort((a, b) => a.y - b.y).forEach((o) => { const top = Math.max(min, o.y - o.h / 2); min = top + o.h + (wide ? 14 : 8);
      const x = s === 'l' ? (wide ? region.x + 10 : 14) : wide ? region.x + region.w - o.w : W - 14 - o.w; o.el.style.transform = `translate(${x.toFixed(1)}px,${top.toFixed(1)}px)`;
      const ex = s === 'l' ? x + o.w + 6 : x - 6, ey = top + o.h / 2, bend = mix(ex, o.x, 0.35); lines[o.i].setAttribute('d', `M${ex.toFixed(1)} ${ey.toFixed(1)}L${bend.toFixed(1)} ${ey.toFixed(1)}L${o.x.toFixed(1)} ${o.y.toFixed(1)}`); }); }
  };

  measure(); addEventListener('resize', measure); new ResizeObserver(measure).observe(document.body);
  [map, yogi, cloth].forEach((m) => gl.initTexture(m)); if (gl.compileAsync) await gl.compileAsync(scene, cam);
  const wake = () => { if (vis && !raf) { last = performance.now(); raf = requestAnimationFrame(frame); } };
  new IntersectionObserver(([e]) => { vis = e.isIntersecting; wake(); }).observe(root);
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); vis = false; root.classList.remove('live', 'tagged'); });
  p = where(performance.now()); frame(performance.now()); root.classList.add('live');
}
