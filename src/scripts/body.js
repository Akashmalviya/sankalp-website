// "Two modes": a glass body. Stress colour runs down from the brain, rest colour follows it.
// Model: blender/body.py. The mode travels through 12 bands from head (0) to hips (11), so every organ changes in its turn.
import { WebGLRenderer, Scene, PerspectiveCamera, ShaderMaterial, TextureLoader, Mesh, PlaneGeometry, Group, Vector3, Vector2, Points, BufferGeometry, BufferAttribute, AdditiveBlending, NormalBlending, NoColorSpace, LinearMipmapLinearFilter, LinearSRGBColorSpace } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { quality } from './quality.js';

const rad = Math.PI / 180, N = 12;
const B = (x, y, z) => new Vector3(x, z, -y);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, t) => a + (b - a) * t, ease = (t) => t * t * (3 - 2 * t);
const depth = (z) => clamp((1.68 - z) / 0.86);

// name: centre (Blender), how it reacts (1 = busy in stress, 0 = busy in rest)
const ORGANS = { brain: [[0, -0.03, 1.607], 1], eyes: [[0, -0.101, 1.571], 1], heart: [[0.018, -0.055, 1.205], 1], lungs: [[0, -0.018, 1.235], 1], airway: [[0, -0.018, 1.235], 1], liver: [[-0.04, -0.045, 1.095], 1], adrenals: [[0, 0.024, 1.09], 1], kidneys: [[0, 0.028, 1.045], 1], stomach: [[0.05, -0.045, 1.085], 0], colon: [[0, -0.05, 0.935], 0], gut: [[0, -0.05, 0.935], 0] };
const KEYS = [
  { a: -90, el: 3, t: [0, 0, 1.215], hw: 0.43, hh: 0.5, f: null, tags: 1 },
  { a: -140, el: 7, t: [0, -0.035, 1.59], hw: 0.13, hh: 0.125, f: ['brain', 'eyes'] },
  { a: -84, el: 2, t: [0.0, -0.03, 1.245], hw: 0.19, hh: 0.18, f: ['heart', 'lungs', 'airway'] },
  { a: -222, el: 12, t: [-0.005, 0, 1.085], hw: 0.17, hh: 0.16, f: ['adrenals', 'liver', 'kidneys'] },
  { a: -98, el: 2, t: [0.0, -0.05, 0.99], hw: 0.18, hh: 0.18, f: ['stomach', 'gut', 'colon'] },
  { a: -90, el: 3, t: [0, 0, 1.215], hw: 0.43, hh: 0.5, f: null, tags: 1 },
];
const BAND = `uniform float uS[${N}]; float band(float d){ float x=clamp(d,0.,1.)*${N - 1}.; int i=int(floor(x)); int j=min(i+1,${N - 1}); return mix(uS[i],uS[j],fract(x)); }\n`;
const DEPTH = 'float dep(float y){ return (1.68-y)/.86; }\n';
const LIT = 'const vec3 HOT=vec3(1.,.46,.16), COOL=vec3(.42,.95,.80);\n';

export async function start(root) {
  const canvas = root.querySelector('canvas'), steps = [...root.querySelectorAll('[data-step]')], tags = [...root.querySelectorAll('.tag')], svg = root.querySelector('.leaders');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches, small = Math.min(innerWidth, innerHeight) < 700;
  const gl = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  gl.outputColorSpace = LinearSRGBColorSpace; const ratio = Math.min(devicePixelRatio, small ? 1.6 : 1.75); gl.setPixelRatio(ratio);
  const scene = new Scene(), cam = new PerspectiveCamera(24, 1, 0.05, 20);
  const uS = { value: new Array(N).fill(0) }, uT = { value: 0 }, uRes = { value: new Vector2(1, 1) }, uBreath = { value: 0 }, uPS = { value: 0 }, uPR = { value: 0 }, uClose = { value: 0 }, uPx = { value: 1 };

  const bg = new Mesh(new PlaneGeometry(2, 2), new ShaderMaterial({ uniforms: { uS, uRes }, depthWrite: false, depthTest: false, vertexShader: 'void main(){gl_Position=vec4(position.xy,1.,1.);}',
    fragmentShader: BAND + `uniform vec2 uRes; void main(){ vec2 q=gl_FragCoord.xy/uRes; float s=band(1.05-q.y*1.1); bool w=uRes.x>uRes.y; vec2 c=w?vec2(.69,.5):vec2(.5,.7);
      float g=1.-smoothstep(0.,w?.62:.55,length((q-c)*vec2(w?uRes.x/uRes.y*.62:.8,1.)));
      vec3 h=mix(vec3(.20,.055,.085),vec3(.66,.235,.17),g*.85), r=mix(vec3(.035,.17,.20),vec3(.17,.50,.49),g*.85); gl_FragColor=vec4(mix(r,h,s),1.); }` }));
  bg.frustumCulled = false; bg.renderOrder = -10; scene.add(bg);

  const [gltf, map] = await Promise.all([new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/3d/body.glb'), new TextureLoader().loadAsync(`/3d/scans${small ? '-m' : ''}.webp`)]);
  map.flipY = false; map.colorSpace = NoColorSpace; map.minFilter = LinearMipmapLinearFilter; map.anisotropy = 4;
  gltf.scene.updateMatrixWorld(true);
  const pick = (n) => gltf.scene.getObjectByName(n), setMat = (o, m, order = 0) => o.traverse((c) => { if (c.isMesh) { c.material = m; c.renderOrder = order; c.frustumCulled = false; } });

  const VERT = BAND + DEPTH + `uniform float uT,uWave; varying vec2 vU; varying float vS; varying vec3 vN,vV; void main(){ vU=uv; vec4 w=modelMatrix*vec4(position,1.); vec3 n=normalize(mat3(modelMatrix)*normal); vS=band(dep(w.y));
      if(uWave>0.){ float k=sin(w.y*70.+w.x*46.-uT*2.1)*.5+.5; w.xyz+=n*(k*k*.0046*(1.-vS)-.0012*vS)*uWave; }
      vN=n; vV=normalize(cameraPosition-w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }`;
  const org = {};
  for (const [n, [c, hot]] of Object.entries(ORGANS)) {
    const m = new ShaderMaterial({ uniforms: { uS, uT, map: { value: map }, uWave: { value: hot ? 0 : reduced ? 0 : 1 }, uHot: { value: hot }, uDim: { value: 0 } }, vertexShader: VERT,
      fragmentShader: LIT + `uniform sampler2D map; uniform float uHot,uDim; varying vec2 vU; varying float vS; varying vec3 vN,vV; void main(){ vec3 c=texture2D(map,vU).rgb; c=mix(c,c*c*1.38,.6); float busy=mix(1.-vS,vS,uHot);
        float rim=pow(1.-abs(dot(normalize(vN),normalize(vV))),2.2); vec3 glow=mix(COOL,HOT,vS); float l=dot(c,vec3(.3,.6,.1));
        vec3 quiet=mix(c,mix(vec3(l),glow*l,.45),.55)*.76; vec3 col=mix(quiet,c*1.10,uHot>.5?.72+.28*busy:.12+.88*busy);
        vec3 nn=normalize(vN),hv=normalize(normalize(vec3(-.45,.75,.6))+normalize(vV)); float wet=pow(max(0.,dot(nn,hv)),46.)*.34+pow(max(0.,dot(nn,hv)),9.)*.07; col*=mix(vec3(1.),mix(vec3(.80,.98,.96),vec3(1.10,.80,.68),vS),uHot*.7); col+=glow*rim*(.12+.34*busy)+wet*(.55+.45*busy);
        col=mix(col,mix(vec3(.06,.24,.27),vec3(.34,.11,.12),vS)+col*.22,uDim); gl_FragColor=vec4(col,1.); }` });
    const o = pick(n); setMat(o, m); const g = new Group(); g.position.copy(B(...c)); scene.add(g); g.updateMatrixWorld(true); g.attach(o); org[n] = { g, m, c, d: depth(c[2]) };
  }
  // eyes: iris, pupil and lids are drawn on the ball. From far the lids hide most of it, so nobody stares; close up the whole eye sits in its socket
  const uPupil = { value: 0.18 };
  const eye = new ShaderMaterial({ uniforms: { uS, uPupil, uClose, uDim: org.eyes.m.uniforms.uDim }, vertexShader: BAND + 'varying vec3 vN,vV; varying float vS,vX; void main(){ vec4 w=modelMatrix*vec4(position,1.); vN=normalize(mat3(modelMatrix)*normal); vX=sign(w.x); vS=uS[1]; vV=normalize(cameraPosition-w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: `uniform float uPupil,uDim,uClose; varying vec3 vN,vV; varying float vS,vX; float h1(float n){ return fract(sin(n*91.7)*4375.5); } float no(float x){ float i=floor(x); return mix(h1(i),h1(i+1.),smoothstep(0.,1.,x-i)); }
      void main(){ vec3 n=normalize(vN); float a=acos(clamp(n.z,-1.,1.)), t=atan(n.y,n.x); const float I=.50;
        vec3 white=mix(vec3(.93,.90,.87),vec3(.80,.56,.50),smoothstep(.55,1.35,a)); white=mix(white,vec3(.80,.42,.38),.22*smoothstep(.55,.95,no(t*15.+a*5.))*smoothstep(.7,1.5,a));
        float f=no(t*26.)*.6+no(t*61.+4.)*.4, k=smoothstep(uPupil,I,a); vec3 iris=mix(vec3(.62,.38,.17),vec3(.34,.18,.08),k)*(.6+.8*f); iris*=1.-.65*smoothstep(I*.82,I,a);
        vec3 c=mix(iris,white,smoothstep(I-.03,I+.03,a)); c=mix(vec3(.012,.01,.012),c,smoothstep(uPupil-.02,uPupil+.02,a));
        float side=n.x*vX, lid=.40*(1.-pow(abs(side*1.02),2.2))+.05*side, up=n.y-lid*1.0, lo=-n.y-lid*.86; float open=mix(1.-smoothstep(-.02,.03,max(up,lo)),1.,smoothstep(.3,.9,uClose));
        c*=mix(.62+.38*smoothstep(-.02,-.26,up),.80+.20*n.y,uClose); c*=1.-.30*uClose*smoothstep(1.,2.,a);                       // shade under the upper lid
        vec3 hv=normalize(normalize(vec3(-.35,.62,.9))+normalize(vV)); c+=vec3(1.,.98,.95)*smoothstep(.9965,.9985,dot(n,hv))*.9*step(a,.8);
        float r=pow(1.-abs(dot(n,normalize(vV))),2.); vec3 back=mix(vec3(.13,.40,.42),vec3(.46,.17,.15),vS)*(1.+1.3*r); c=mix(back,c*mix(vec3(1.),vec3(1.06,.9,.84),vS),open*(1.-uClose*.30*smoothstep(I,I+.5,a)));
        gl_FragColor=vec4(mix(c,back*.8,uDim),1.); }` });
  org.eyes.g.traverse((o) => { if (o.isMesh) o.material = eye; });

  const ghost = (frag, extra = {}) => new ShaderMaterial({ uniforms: { uS, uT, uClose, uWave: { value: 0 } }, vertexShader: VERT.replace('varying float vS;', 'varying float vS; varying float vY; varying float vX;').replace('vN=n;', 'vN=n; vY=w.y; vX=abs(w.x);'), fragmentShader: LIT + 'uniform float uT,uClose; varying float vS,vY,vX; varying vec3 vN,vV;' + frag, transparent: true, depthWrite: false, ...extra });
  // the lungs are thin glass, so the airways inside show
  org.lungs.g.traverse((o) => { if (o.isMesh) { o.renderOrder = 2; o.material = new ShaderMaterial({ uniforms: { ...org.lungs.m.uniforms, uClose }, transparent: true, depthWrite: false, vertexShader: VERT,
    fragmentShader: LIT + `uniform sampler2D map; uniform float uDim,uClose; varying vec2 vU; varying float vS; varying vec3 vN,vV; void main(){ vec3 c=texture2D(map,vU).rgb; vec3 n=normalize(vN),v=normalize(vV); float r=1.-abs(dot(n,v));
      vec3 hv=normalize(normalize(vec3(-.45,.75,.6))+v); float wet=pow(max(0.,dot(n,hv)),60.)*.35; c=mix(c,c*mix(COOL,HOT,vS)*1.3,.18)+wet; float a=mix(.40,.30,uClose)+.55*pow(r,1.7)+wet; gl_FragColor=vec4(c+mix(COOL,HOT,vS)*r*r*.25,clamp(a,0.,.95)*(1.-uDim*.75)); }` }); } });
  const xray = (o, k) => setMat(o, ghost('void main(){ float r=1.-abs(dot(normalize(vN),normalize(vV))); gl_FragColor=vec4(mix(vec3(.80,.96,.92),vec3(1.,.84,.70),vS),(.07+.34*r*r)*' + k + '); }'), 3);
  xray(pick('bones'), '(1.-uClose*.72)'); xray(pick('skull'), '(.42+uClose*.30)');
  // glass skin: first its depth, then only the nearest layer, so arms and back do not show twice
  const skin = pick('body'), pre = skin.clone(true); setMat(pre, new ShaderMaterial({ colorWrite: false, transparent: true, polygonOffset: true, polygonOffsetFactor: 1.5, polygonOffsetUnits: 4, vertexShader: 'void main(){vec4 w=modelMatrix*vec4(position,1.); gl_Position=projectionMatrix*viewMatrix*w;}', fragmentShader: 'void main(){gl_FragColor=vec4(0.);}' }), 5);
  setMat(skin, ghost(`void main(){ float r=1.-max(0.,dot(normalize(vN),normalize(vV))); float edge=4.*vS*(1.-vS); vec3 c=mix(vec3(.70,1.,.93),vec3(1.,.66,.44),vS);
      float l=max(0.,dot(normalize(vN),normalize(vec3(-.5,.7,.6)))); float a=.045+.10*l*l+.72*pow(r,2.4)+edge*.30; a*=smoothstep(.70,.88,vY+smoothstep(.17,.25,vX)*.2)*(1.-uClose*.45); gl_FragColor=vec4(c+edge*.3,a); }`), 6);
  [skin, pre, pick('bones'), pick('skull')].forEach((o) => scene.attach(o));

  const nerve = (n, on, speed, gap, sharp, col) => { const o = pick(n); setMat(o, new ShaderMaterial({ uniforms: { uS, uP: speed }, transparent: true, depthWrite: false, blending: AdditiveBlending,
      vertexShader: BAND + DEPTH + 'varying float vL,vS; void main(){ vL=uv.x; vec4 w=modelMatrix*vec4(position,1.); vS=band(dep(w.y)); gl_Position=projectionMatrix*viewMatrix*w; }',
      fragmentShader: `uniform float uP; varying float vL,vS; void main(){ float on=${on ? 'vS' : '1.-vS'}; float x=fract((uP-vL)/${gap}); float k=pow(1.-x,${sharp}); gl_FragColor=vec4(vec3(${col})*(.10+on*(.45+1.7*k)),1.); }` }), 4); scene.attach(o); };
  nerve('nerves_stress', 1, uPS, '.075', '5.', '1.,.50,.12'); nerve('nerves_rest', 0, uPR, '.15', '2.2', '.30,1.,.78');

  // adrenaline from the glands, sugar from the liver, carried by the blood
  const n = 210, a0 = new Float32Array(n * 3), a2 = new Float32Array(n * 3), sd = new Float32Array(n * 2); const ends = [[0, -0.03, 1.6], [0.25, 0, 1.12], [-0.25, 0, 1.12], [0.09, 0, 0.8], [-0.09, 0, 0.8], [0.08, -0.05, 1.3], [-0.08, -0.05, 1.3]];
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < n; i++) { const sugar = i % 3 === 0, s = i % 2 ? 1 : -1, p = sugar ? [-0.05 + rnd() * 0.06, -0.05, 1.1] : [s * 0.05, 0.024, 1.095], e = ends[i % ends.length], j = () => (rnd() - 0.5) * 0.05; B(...p).toArray(a0, i * 3); B(e[0] + j(), e[1] + j(), e[2] + j() * 1.6).toArray(a2, i * 3); sd[i * 2] = rnd(); sd[i * 2 + 1] = sugar ? 1 : 0; }
  const pg = new BufferGeometry(); pg.setAttribute('position', new BufferAttribute(a0, 3)); pg.setAttribute('e', new BufferAttribute(a2, 3)); pg.setAttribute('sd', new BufferAttribute(sd, 2));
  const drops = new Points(pg, new ShaderMaterial({ uniforms: { uS, uT, uPx }, transparent: true, depthWrite: false, blending: NormalBlending, vertexShader: BAND + DEPTH + `attribute vec3 e; attribute vec2 sd; uniform float uT,uPx; varying float vA; varying float vK; void main(){ float t=fract(uT*.16+sd.x); vec3 h=vec3(.012,1.21,.05); vec3 p=t<.3?mix(position,h,smoothstep(0.,1.,t/.3)):mix(h,e,smoothstep(0.,1.,(t-.3)/.7));
      p+=.012*vec3(sin(sd.x*90.+t*9.),sin(sd.x*50.+t*7.),cos(sd.x*70.+t*8.)); vA=band(dep(1.09))*smoothstep(0.,.05,t)*(1.-smoothstep(.85,1.,t)); vK=sd.y; vec4 m=viewMatrix*vec4(p,1.); gl_Position=projectionMatrix*m; gl_PointSize=uPx*(sd.y>.5?.0052:.0066)/-m.z; }`,
    fragmentShader: 'varying float vA,vK; void main(){ vec2 q=gl_PointCoord-.5; float r=length(q); float a=vK>.5?1.-smoothstep(.22,.5,r):1.-smoothstep(.34,.5,r); gl_FragColor=vec4(vK>.5?vec3(1.,.97,.92):mix(vec3(1.,.58,.10),vec3(1.,.86,.45),1.-r*2.),a*vA); }' }));
  drops.frustumCulled = false; drops.renderOrder = 4; scene.add(drops);

  // ---- layout ----
  let W = 1, H = 1, region, wide, centers = [];
  const measure = () => {
    W = canvas.clientWidth; H = canvas.clientHeight; gl.setSize(W, H, false); gl.getDrawingBufferSize(uRes.value); wide = W / H > 1;
    centers = steps.map((s) => { const r = s.getBoundingClientRect(); return r.top + scrollY + r.height / 2; });
    region = wide ? { x: W * 0.42, y: H * 0.09, w: W * 0.55, h: H * 0.86 } : { x: 0, y: H * 0.085, w: W, h: H * 0.47 }; svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  };
  const q = quality(gl, ratio, measure);

  // ---- mode: scroll decides, a tap on either button wins until you scroll on ----
  let mode = 0, tapped = null, shown = -1, stop = -1, since = 0;
  const setMode = (m) => { mode = m; root.dataset.mode = m ? 'stress' : 'rest'; root.querySelectorAll('[data-mode-btn]').forEach((b) => b.setAttribute('aria-pressed', String((b.dataset.modeBtn === 'stress') === !!m))); };
  root.addEventListener('click', (e) => { const b = e.target.closest('[data-mode-btn]'); if (!b) return; tapped = 1; setMode(b.dataset.modeBtn === 'stress' ? 1 : 0); });
  const where = () => {
    const y = scrollY + innerHeight / 2, L = centers.length - 1; let i = 0, f = 0;
    if (y >= centers[L]) i = L; else if (y > centers[0]) { while (i < L && y >= centers[i + 1]) i++; f = (y - centers[i]) / (centers[i + 1] - centers[i]); }
    const st = f > 0.55 ? i + 1 : i; if (st !== stop) { stop = st; since = performance.now(); tapped = null; }
    // each stop opens in stress, then settles into rest by itself. The first one opens at rest, so the alarm can be seen running down
    if (st === 0 && root.getBoundingClientRect().top > innerHeight * 0.3) since = performance.now();      // the first stop starts its clock when the reader gets there
    const s = performance.now() - since; if (tapped === null) { const m = st === L ? 0 : st === 0 ? (s > 2200 && s < 9000 ? 1 : 0) : s < 4200 ? 1 : 0; if (m !== mode) setMode(m); }
    return Math.min(L, i + ease(clamp((f - 0.22) / 0.6)));
  };

  let p = 0, last = 0, bp = 0, hp = 0, vis = false, raf = 0, sway = 0; const S = uS.value, v = new Vector3(), dim = Object.fromEntries(Object.keys(org).map((k) => [k, 0])); const words = root.querySelector('.breath');
  const at = (d) => { const x = clamp(d) * (N - 1), i = Math.floor(x); return mix(S[i], S[Math.min(N - 1, i + 1)], x - i); };

  const frame = (now) => {
    if (gl.getContext().isContextLost()) return;
    raf = 0; const raw = now - last, dt = Math.min(0.05, raw / 1000 || 0.016); last = now; if (vis) q(raw);
    const goal = where(); p = reduced ? Math.round(goal) : p + (goal - p) * (1 - Math.exp(-dt * 8));
    const k = 1 - Math.exp(-dt * (reduced ? 99 : 13)); S[0] += (mode - S[0]) * k; for (let i = 1; i < N; i++) S[i] += (S[i - 1] - S[i]) * k;
    const sh = at(org.heart.d), sl = at(org.lungs.d);
    if (!reduced) { uT.value += dt; uPS.value += dt * 0.55; uPR.value += dt * 0.12; bp += (dt / mix(10, 2.4, sl)) * Math.PI * 2; hp = (hp + dt * mix(1.0, 2.05, sh)) % 1; }
    // breath in for half the cycle, out for the other half
    const br = Math.sin(bp - Math.PI / 2) * 0.5 + 0.5, amp = mix(0.13, 0.055, sl); for (const o of [org.lungs.g, org.airway.g]) o.scale.set(1 + amp * 0.8 * br, 1 + amp * 0.55 * br, 1 + amp * br);
    const beat = Math.exp(-Math.pow((hp - 0.12) / 0.07, 2)) + 0.55 * Math.exp(-Math.pow((hp - 0.36) / 0.08, 2)); org.heart.g.scale.setScalar(1 + beat * mix(0.045, 0.12, sh));
    org.adrenals.g.scale.setScalar(1 + 0.22 * at(org.adrenals.d) * (0.6 + 0.4 * Math.sin(uT.value * 9)));
    uPupil.value = mix(0.17, 0.34, S[1]);
    if (words && !reduced) { const t = Math.cos(bp - Math.PI / 2) > 0 ? 'Breathe in' : 'Breathe out'; if (words.textContent !== t) words.textContent = t; words.style.setProperty('--b', br.toFixed(3)); }

    const i = Math.min(Math.floor(p), KEYS.length - 2), t = p - i, a = KEYS[i], b = KEYS[i + 1], m = (f) => mix(a[f], b[f], t), near = KEYS[Math.round(p)];
    for (const o in org) { const want = near.f && !near.f.includes(o) ? 1 : 0; dim[o] += (want - dim[o]) * (1 - Math.exp(-dt * 7)); org[o].m.uniforms.uDim.value = dim[o] * 0.68; }
    uClose.value += ((near.f ? 1 : 0) - uClose.value) * (1 - Math.exp(-dt * 6));
    sway += dt * 0.35; const asp = region.w / region.h, tan = Math.tan(12 * rad), full = !wide && !near.f ? 1.0 : 1, d = Math.max(m('hh') / tan, (m('hw') * full) / (tan * asp));
    const an = (m('a') + (reduced ? 0 : Math.sin(sway) * 5)) * rad, el = m('el') * rad, T = [0, 1, 2].map((c) => mix(a.t[c], b.t[c], t));
    cam.fov = 24; cam.aspect = asp; cam.position.copy(B(T[0] + d * Math.cos(el) * Math.cos(an), T[1] + d * Math.cos(el) * Math.sin(an), T[2] + d * Math.sin(el))); cam.lookAt(B(...T)); cam.setViewOffset(region.w, region.h, -region.x, -region.y, W, H); cam.updateMatrixWorld();
    uPx.value = (region.h * gl.getPixelRatio()) / (2 * tan);
    const show = KEYS[Math.round(p)].tags && Math.abs(p - Math.round(p)) < 0.12 ? 1 : 0; if (show !== shown) { shown = show; root.classList.toggle('tagged', !!show); }
    if (show) label();
    if (root.getBoundingClientRect().top < 60 && root.getBoundingClientRect().bottom > 60 && document.documentElement.dataset.sky !== 'dusk') document.documentElement.dataset.sky = 'dusk';
    gl.render(scene, cam); if (vis) raf = requestAnimationFrame(frame);
  };
  const lines = tags.map(() => { const l = document.createElementNS('http://www.w3.org/2000/svg', 'path'); svg.append(l); return l; });
  const label = () => {
    const sides = { l: [], r: [] };
    tags.forEach((el, i) => { v.copy(B(...el.dataset.at.split(',').map(Number))).project(cam); sides[el.dataset.side].push({ el, i, x: ((v.x + 1) / 2) * W, y: ((1 - v.y) / 2) * H, h: el.offsetHeight, w: el.offsetWidth }); });
    for (const s of ['l', 'r']) { let min = region.y + (wide ? 0 : 4); sides[s].sort((a, b) => a.y - b.y).forEach((o) => { const top = Math.max(min, o.y - o.h / 2); min = top + o.h + (wide ? 14 : 8);
      const x = s === 'l' ? (wide ? region.x - 6 : 14) : wide ? region.x + region.w - o.w : W - 14 - o.w; o.el.style.transform = `translate(${x.toFixed(1)}px,${top.toFixed(1)}px)`;
      const ex = s === 'l' ? x + o.w + 6 : x - 6, ey = top + o.h / 2, bend = mix(ex, o.x, 0.35); lines[o.i].setAttribute('d', `M${ex.toFixed(1)} ${ey.toFixed(1)}L${bend.toFixed(1)} ${ey.toFixed(1)}L${o.x.toFixed(1)} ${o.y.toFixed(1)}`); }); }
  };

  measure(); addEventListener('resize', measure); new ResizeObserver(measure).observe(document.body);
  gl.initTexture(map); if (gl.compileAsync) await gl.compileAsync(scene, cam);
  const wake = () => { if (vis && !raf) { last = performance.now(); raf = requestAnimationFrame(frame); } };
  new IntersectionObserver(([e]) => { vis = e.isIntersecting; wake(); }).observe(root);
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); vis = false; root.classList.remove('live', 'tagged'); });
  setMode(0); p = where(); for (let i = 0; i < N; i++) S[i] = mode; frame(performance.now()); root.classList.add('live');
}
