// The scroll story: one Blender pavilion, lit twice (dusk, morning), moved by the page position.
// Model and light come from blender/pavilion.py. Coordinates below are Blender's (z up); B() converts.
import { WebGLRenderer, Scene, PerspectiveCamera, ShaderMaterial, TextureLoader, Mesh, PlaneGeometry, Group, Vector3, Vector2, Quaternion, Sprite, SpriteMaterial, CanvasTexture, AdditiveBlending, DoubleSide, NoColorSpace, LinearMipmapLinearFilter, LinearSRGBColorSpace } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { quality } from './quality.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const rad = Math.PI / 180, PR = 3, TOP = 0.66, ROOF = 4.66;
const ANG = [-112, -40, 32, 104, 176].map((a) => a * rad);
const SINK = [0.44, 0.2, 0.3, 0.14, 0.26];
const LEAN = [4.6, -2, 2.8, -1.4, 2.2].map((a) => a * rad);
const B = (x, y, z) => new Vector3(x, z, -y);
const polar = (r, a, z) => [r * Math.cos(a), r * Math.sin(a), z];
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const mix = (a, b, t) => a + (b - a) * t;
const ease = (t) => t * t * (3 - 2 * t);

// a: side we look from, el: height of the eye, t: point we look at, hw/hh: half size that must fit
const KEYS = [
  { a: -101 * rad, el: 5, t: [0, 0, 4.15], hw: 6.3, hh: 4.9, day: 0 },
  { a: -96 * rad, el: 17, t: [0, 0, 7.15], hw: 3.5, hh: 2.5, day: 0 },
  { a: -124 * rad, el: 4, t: [0, 0, 2.7], hw: 4.7, hh: 3.1, day: 0 },
  ...ANG.map((a, i) => ({ a: a + 0.34, el: [13, 21, 13, 14, 11][i], t: polar(3.7, a + 0.2, [1.75, 1.55, 1.75, 1.75, 1.85][i]), hw: 1.75, hh: 1.75, day: [0, 0.14, 0.3, 0.78, 0.92][i] })),
  { a: 257 * rad, el: 7, t: [0, 0, 4.15], hw: 6.3, hh: 4.9, day: 1 },
];

const SKY = `
uniform float uDay, uHor; uniform vec2 uRes;
vec3 sky(){
  float h = gl_FragCoord.y / uRes.y - uHor;          // height above the horizon, in screens
  float near = uRes.x > uRes.y ? smoothstep(.22,.62, gl_FragCoord.x / uRes.x) : 1.;   // the sun sets behind the pavilion, not behind the words
  vec3 e = mix(mix(vec3(.33,.36,.41), vec3(.86,.52,.40), near), vec3(.30,.42,.46), smoothstep(0.,.17,h)); e = mix(e, vec3(.055,.17,.225), smoothstep(.1,.62,h));
  vec3 m = mix(vec3(.985,.90,.82), vec3(.78,.885,.905), smoothstep(0.,.26,h)); m = mix(m, vec3(.53,.74,.80), smoothstep(.15,.75,h));
  vec3 s = mix(e, m, uDay), g = mix(mix(vec3(.10,.235,.27), mix(vec3(.17,.28,.32), vec3(.55,.42,.39), near), smoothstep(-.13,0.,h)), mix(vec3(.86,.91,.905), vec3(.97,.91,.85), smoothstep(-.12,0.,h)), uDay);
  return mix(g, s, smoothstep(-.008,.012,h));
}`;

export async function start(root) {
  const canvas = root.querySelector('canvas'), steps = [...root.querySelectorAll('[data-step]')];
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const small = Math.min(innerWidth, innerHeight) < 700;
  const gl = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  gl.outputColorSpace = LinearSRGBColorSpace;       // textures already hold final screen colours
  const ratio = Math.min(devicePixelRatio, small ? 1.6 : 1.75); gl.setPixelRatio(ratio);
  const scene = new Scene(), cam = new PerspectiveCamera(30, 1, 0.5, 120);
  const uDay = { value: 0 }, uRes = { value: new Vector2(1, 1) }, uTime = { value: 0 }, uCrack = { value: 1 }, uHor = { value: 0.3 };

  const bg = new Mesh(new PlaneGeometry(2, 2), new ShaderMaterial({ uniforms: { uDay, uRes, uHor }, depthWrite: false, depthTest: false,
    vertexShader: 'void main(){gl_Position=vec4(position.xy,1.,1.);}', fragmentShader: SKY + 'void main(){gl_FragColor=vec4(sky(),1.);}' }));
  bg.frustumCulled = false; bg.renderOrder = -1; scene.add(bg);

  const tl = new TextureLoader(), suf = small ? '-m' : '';
  const tex = async (n) => { const t = await tl.loadAsync(`/3d/${n}${suf}.webp`); t.flipY = false; t.colorSpace = NoColorSpace; t.minFilter = LinearMipmapLinearFilter; t.anisotropy = Math.min(8, gl.capabilities.getMaxAnisotropy()); return t; };
  const lit = async (g) => {
    const [e, m] = await Promise.all([tex(g + '_evening'), tex(g + '_morning')]);
    const ground = g === 'ground';
    return new ShaderMaterial({ uniforms: { e: { value: e }, m: { value: m }, uDay, uRes, uHor }, side: DoubleSide, transparent: false,
      vertexShader: 'varying vec2 vU; varying vec3 vW; void main(){vU=uv; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w;}',
      fragmentShader: SKY + `uniform sampler2D e,m; varying vec2 vU; varying vec3 vW;
        void main(){ vec3 c=mix(texture2D(e,vU).rgb, texture2D(m,vU).rgb, uDay);
        ${ground ? 'c=mix(c, sky(), smoothstep(6.6,13.,length(vW.xz)));' : ''} gl_FragColor=vec4(c,1.);}` });
  };
  const names = ['ground', 'base', 'pillars', 'roof', 'props'];
  const [gltf, ...mats] = await Promise.all([new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/3d/pavilion.glb'), ...names.map(lit)]);
  const M = Object.fromEntries(names.map((n, i) => [n, mats[i]]));
  M.crack = new ShaderMaterial({ uniforms: { uCrack, uDay }, side: DoubleSide, polygonOffset: true, polygonOffsetFactor: -2,
    vertexShader: 'varying float u; void main(){u=uv.x; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'uniform float uCrack,uDay; varying float u; void main(){ if(u>uCrack*1.02-.01) discard; gl_FragColor=vec4(mix(vec3(.05,.03,.05),vec3(.22,.10,.09),uDay),1.);}' });
  M.flames = new ShaderMaterial({ uniforms: { uTime }, vertexShader: `uniform float uTime; varying float h;
      void main(){ vec4 w=modelMatrix*vec4(position,1.); float s=w.x*7.+w.z*11.; h=fract(sin(floor(s))*1.)*.1;
      w.x+=sin(uTime*5.+s)*.006; w.z+=cos(uTime*6.3+s)*.006; w.y+=sin(uTime*8.+s*2.)*.005; gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: 'varying float h; void main(){ gl_FragColor=vec4(1.,.86+h,.55,1.); }' });

  gltf.scene.updateMatrixWorld(true);
  const pick = (n) => gltf.scene.getObjectByName(n);
  const setMat = (o, m) => o.traverse((c) => { if (c.isMesh) c.material = m; });
  const pivot = (at, objs) => { const g = new Group(); g.position.copy(at); scene.add(g); g.updateMatrixWorld(true); objs.forEach((o) => g.attach(o)); return g; };
  for (const n of ['ground', 'base', 'props', 'flames', 'roof', 'crack']) setMat(pick(n), M[n]);
  const pillars = ANG.map((a, k) => { const o = pick('pillar_' + k); setMat(o, M.pillars); return pivot(B(...polar(PR, a, TOP)), [o]); });
  const roof = pivot(new Vector3(0, ROOF, 0), [pick('roof'), pick('crack')]);
  ['ground', 'base', 'props', 'flames'].forEach((n) => scene.add(pick(n)));

  // soft glow round the lamps
  const gc = document.createElement('canvas'); gc.width = gc.height = 128; const x = gc.getContext('2d'), gr = x.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,190,110,.75)'); gr.addColorStop(0.25, 'rgba(255,150,70,.26)'); gr.addColorStop(1, 'rgba(255,120,40,0)'); x.fillStyle = gr; x.fillRect(0, 0, 128, 128);
  const gt = new CanvasTexture(gc); gt.colorSpace = NoColorSpace;
  const samai = polar(4, ANG[4] + 0.31, TOP + 1.4);
  const glows = [[B(0, 0, ROOF - 0.6), 2.6], [B(...samai), 2.1]].map(([p, s]) => { const g = new Sprite(new SpriteMaterial({ map: gt, blending: AdditiveBlending, depthWrite: false, transparent: true })); g.position.copy(p); g.scale.setScalar(s); scene.add(g); return g; });

  // ---- page position -> story position ----
  let centers = [], W = 1, H = 1, region;
  const measure = () => {
    W = canvas.clientWidth; H = canvas.clientHeight; gl.setSize(W, H, false); gl.getDrawingBufferSize(uRes.value);
    centers = steps.map((s) => { const r = s.getBoundingClientRect(); return r.top + scrollY + r.height / 2; });
    const wide = W / H > 1;
    region = wide ? { x: W * 0.4, y: H * 0.07, w: W * 0.58, h: H * 0.88 } : { x: 0, y: H * 0.08, w: W, h: H * 0.44 };
  };
  const target = () => {
    const y = scrollY + innerHeight / 2;
    if (y <= centers[0]) return 0;
    for (let i = 0; i < centers.length - 1; i++) if (y < centers[i + 1]) {
      const t = (y - centers[i]) / (centers[i + 1] - centers[i]);
      return i + ease(clamp((t - 0.2) / 0.6));       // rest a little at every stop
    }
    return centers.length - 1;
  };
  let p = 0, yaw = 0, yawTo = 0, last = 0, up = SINK.map(() => 0), day = 0;
  const pos = new Vector3(), look = new Vector3(), q = new Quaternion(), n = new Vector3(), Y = new Vector3(0, 1, 0);

  const pose = (dt) => {
    const i = Math.min(Math.floor(p), KEYS.length - 2), t = p - i, a = KEYS[i], b = KEYS[i + 1], k = (f) => mix(a[f], b[f], t);
    // pillars rise when the story reaches them
    let total = 0, z = 0, gx = 0, gy = 0;
    for (let j = 0; j < 5; j++) {
      const goal = p > 2.86 + j ? 1 : 0; up[j] = reduced ? goal : up[j] + (goal - up[j]) * (1 - Math.exp(-dt * 1.9));
      if (Math.abs(goal - up[j]) < 0.002) up[j] = goal;
      const off = 1 - ease(up[j]), s = SINK[j] * off; total += off / 5; z += s / 5;
      gx += (0.4 * s * Math.cos(ANG[j])) / PR; gy += (0.4 * s * Math.sin(ANG[j])) / PR;
      pillars[j].position.y = TOP - s;
      pillars[j].quaternion.setFromAxisAngle(n.set(Math.sin(ANG[j]), 0, Math.cos(ANG[j])), LEAN[j] * off);
    }
    // the roof rests on whatever the pillars give it
    roof.position.y = ROOF - z; n.set(gx * 1.25, 1, -gy * 1.25).normalize(); roof.quaternion.copy(q.setFromUnitVectors(Y, n));
    uCrack.value = clamp(total * 1.15);
    day = k('day'); uDay.value = day;
    const flick = reduced ? 1 : 1 + 0.06 * Math.sin(uTime.value * 9) + 0.04 * Math.sin(uTime.value * 23);
    glows.forEach((g) => { g.material.opacity = (1 - day * 0.85) * flick; });
    glows[0].position.y = ROOF - 0.6 - z;

    const asp = region.w / region.h, tan = Math.tan((15 * Math.PI) / 180), d = Math.max(k('hh') / tan, k('hw') / (tan * asp));
    const an = k('a') + yaw, el = k('el') * rad;
    const T = [0, 1, 2].map((c) => mix(a.t[c], b.t[c], t));
    look.copy(B(...T)); pos.copy(B(T[0] + d * Math.cos(el) * Math.cos(an), T[1] + d * Math.cos(el) * Math.sin(an), T[2] + d * Math.sin(el)));
    cam.fov = 30; cam.aspect = asp; cam.position.copy(pos); cam.lookAt(look);
    cam.setViewOffset(region.w, region.h, -region.x, -region.y, W, H);
    uHor.value = 1 - (region.y + region.h * (0.5 - Math.tan(el) / (2 * tan))) / H;
  };
  const theme = () => { if (root.getBoundingClientRect().bottom < 60) return; const d = day > 0.5 ? 'day' : 'dusk'; if (document.documentElement.dataset.sky !== d) document.documentElement.dataset.sky = d; };

  // drag sideways to look around; it drifts back when you scroll on
  let drag = null;
  root.addEventListener('pointerdown', (e) => { if (e.target.closest('a,button,.slab') || (e.pointerType === 'mouse' && e.button)) return; drag = { x: e.clientX, y0: yawTo }; });
  addEventListener('pointermove', (e) => { if (drag) { yawTo = drag.y0 - ((e.clientX - drag.x) / W) * 3.6; root.classList.add('dragging'); } });
  const drop = () => { drag = null; root.classList.remove('dragging'); };
  addEventListener('pointerup', drop); addEventListener('pointercancel', drop);
  addEventListener('scroll', () => { if (!drag) yawTo = Math.atan2(Math.sin(yawTo), Math.cos(yawTo)) * 0.96; }, { passive: true });

  let visible = true, raf = 0;
  const frame = (now) => {
    raf = 0; const raw = now - last; if (visible) q2(raw); const dt = Math.min(0.05, (now - last) / 1000 || 0.016); last = now; if (!reduced) uTime.value += dt;
    const g = target(); p = reduced ? Math.round(g) : p + (g - p) * (1 - Math.exp(-dt * 9)); if (Math.abs(g - p) < 0.0004) p = g;
    const lim = Math.round(p) === KEYS.length - 1 ? 9 : 0.5; yawTo = clamp(yawTo, -lim, lim); yaw = reduced ? yawTo : yaw + (yawTo - yaw) * (1 - Math.exp(-dt * 7));
    pose(dt); theme(); gl.render(scene, cam); if (visible) raf = requestAnimationFrame(frame);
  };
  const q2 = quality(gl, ratio, measure); measure(); p = target();
  mats.forEach((m) => { gl.initTexture(m.uniforms.e.value); gl.initTexture(m.uniforms.m.value); }); if (gl.compileAsync) await gl.compileAsync(scene, cam);   // no stutter on the first scroll
  if (p > 2.86) up = up.map((_, j) => (p > 2.86 + j ? 1 : 0));
  addEventListener('resize', measure); new ResizeObserver(measure).observe(root); document.fonts?.ready.then(measure);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting && !document.hidden; if (visible && !raf) raf = requestAnimationFrame(frame); }).observe(root);
  document.addEventListener('visibilitychange', () => { if (!document.hidden && !raf && root.getBoundingClientRect().bottom > 0) { visible = true; last = performance.now(); raf = requestAnimationFrame(frame); } });
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); visible = false; root.classList.remove('live'); delete document.documentElement.dataset.sky; });
  frame(performance.now()); root.classList.add('live');
}
