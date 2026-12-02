import * as THREE from "three";
import { LIGHTS, LOOK, LookMode } from "./lights";
import { untone, TONE, CHAR } from "./shade";
import { cloudHD, waterNear, waterFar, CLOUD_DAY, CLOUD_GOLD } from "./paint";
import { NOINK } from "./ink";

const RAD = Math.PI / 180;
const lin = (c: string) => new THREE.Color(c);

const SKY_VERT = `varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`;
const SKY_FRAG = `
  uniform vec3 c0, c1, c2, c3, c4;
  uniform vec3 sunDir, sunCol;
  uniform vec3 starTint;
  uniform float sunVis, starStrength;
  varying vec3 vD;
  float hash3(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  void main() {
    vec3 d = normalize(vD);
    float e = asin(clamp(d.y, -1.0, 1.0)) * 57.29578;
    vec3 g = mix(c0, c1, smoothstep(0.0, 3.5, e));
    g = mix(g, c2, smoothstep(3.5, 9.0, e));
    g = mix(g, c3, smoothstep(9.0, 18.0, e));
    g = mix(g, c4, smoothstep(18.0, 40.0, e));
    if (sunVis > 0.5) {
      float cd = dot(d, normalize(sunDir));
      g += sunCol * (0.28 * pow(max(cd, 0.0), 8.0) + smoothstep(0.996, 0.999, cd) * 1.4);
    }
    if (starStrength > 0.01 && e > 1.0) {
      vec3 gStar = d * 175.0;
      vec3 cell = floor(gStar);
      float h = hash3(cell);
      if (h > 0.986) {
        float distC = length(fract(gStar) - 0.5);
        float glow = smoothstep(0.28, 0.05, distC);
        g += starTint * glow * smoothstep(0.986, 0.999, h) * starStrength;
      }
    }
    gl_FragColor = vec4(g, 1.0);
  }
`;

const WATER_VERT = `
  varying vec3 vW;
  void main() {
    vec4 w = modelMatrix * vec4(position, 1.0);
    vW = w.xyz;
    gl_Position = projectionMatrix * viewMatrix * w;
  }
`;

const WATER_FRAG = `
  uniform vec3 cNear, cMid, cFar, cCrest, cTrough, cGlint, cShade, fogColor;
  uniform sampler2D tNear, tFar;
  uniform float tSec, fogNear, fogFar;
  varying vec3 vW;
  void main() {
    float dist = length(vW.xz - cameraPosition.xz);
    vec3 base = mix(cNear, cMid, smoothstep(12.0, 65.0, dist));
    base = mix(base, cFar, smoothstep(65.0, 180.0, dist));
    vec2 uvN = vW.xz * 0.125 + vec2(tSec * 0.04, tSec * 0.015);
    vec2 uvF = vW.xz * 0.025 + vec2(tSec * 0.02, -tSec * 0.01);
    vec3 sN = texture2D(tNear, uvN).rgb;
    vec3 sF = texture2D(tFar, uvF).rgb;
    float mixF = smoothstep(18.0, 85.0, dist);
    float crest = mix(sN.r, sF.r, mixF);
    float trough = mix(sN.g, sF.g, mixF);
    float glint = mix(sN.b, sF.b, mixF);
    vec3 col = mix(base, cTrough, trough * 0.55);
    col = mix(col, cCrest, crest * 0.65);
    col = mix(col, cGlint, glint * 0.72);
    float f = fogFar > fogNear ? clamp((dist - fogNear) / (fogFar - fogNear), 0.0, 1.0) : 0.0;
    col = mix(col, fogColor, f * 0.65);
    gl_FragColor = vec4(col * mix(cShade, vec3(1.0), 0.68), 1.0);
  }
`;

export function createEnvironmentController(
  scene: THREE.Scene,
  lookMode: LookMode,
  options: { water?: boolean; waterY?: number; clouds?: boolean; stars?: boolean } = {}
) {
  const skyGeo = new THREE.SphereGeometry(750, 32, 20);
  const skyUniforms: Record<string, THREE.IUniform> = {
    c0: { value: new THREE.Color() },
    c1: { value: new THREE.Color() },
    c2: { value: new THREE.Color() },
    c3: { value: new THREE.Color() },
    c4: { value: new THREE.Color() },
    sunDir: { value: new THREE.Vector3(0.4, 0.5, 0.7) },
    sunCol: { value: new THREE.Color("#fff3d0") },
    sunVis: { value: 0 },
    starStrength: { value: 0 },
    starTint: { value: new THREE.Color("#f5f8ff") },
  };
  const skyMat = new THREE.ShaderMaterial({
    vertexShader: SKY_VERT,
    fragmentShader: SKY_FRAG,
    uniforms: skyUniforms,
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
  });
  const skyMesh = new THREE.Mesh(skyGeo, skyMat);
  skyMesh.layers.set(NOINK);
  scene.add(skyMesh);

  const fog = new THREE.Fog("#b8d0ec", 25, 300);
  scene.fog = fog;

  const hemi = new THREE.HemisphereLight("#dcecff", "#b49a78", 0.55);
  const sun = new THREE.DirectionalLight("#fff3e0", 2.8);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  sun.shadow.camera.near = 2;
  sun.shadow.camera.far = 260;
  sun.shadow.camera.left = -45;
  sun.shadow.camera.right = 45;
  sun.shadow.camera.top = 45;
  sun.shadow.camera.bottom = -45;
  scene.add(hemi, sun, sun.target);

  const cloudGroup = new THREE.Group();
  cloudGroup.layers.set(NOINK);
  cloudGroup.visible = lookMode !== "space" && lookMode !== "underwater";
  const cloudSprites: THREE.Sprite[] = [];
  if (options.clouds !== false) {
    for (let i = 0; i < 8; i++) {
      const tex = cloudHD(i + 1, CLOUD_DAY);
      const sm = new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, fog: false, opacity: 0.92 });
      const sp = new THREE.Sprite(sm);
      const ang = (i / 8) * Math.PI * 2;
      const dist = 160 + (i % 3) * 45;
      sp.position.set(Math.cos(ang) * dist, 38 + (i % 4) * 14, Math.sin(ang) * dist);
      sp.scale.set(54 + (i % 3) * 18, 27 + (i % 3) * 9, 1);
      sp.layers.set(NOINK);
      cloudSprites.push(sp);
      cloudGroup.add(sp);
    }
    scene.add(cloudGroup);
  }

  // Optional water plane
  let waterMesh: THREE.Mesh | null = null;
  let waterMat: THREE.ShaderMaterial | null = null;
  if (options.water) {
    const tN = waterNear();
    const tF = waterFar();
    waterMat = new THREE.ShaderMaterial({
      vertexShader: WATER_VERT,
      fragmentShader: WATER_FRAG,
      uniforms: {
        cNear: { value: new THREE.Color() },
        cMid: { value: new THREE.Color() },
        cFar: { value: new THREE.Color() },
        cCrest: { value: new THREE.Color() },
        cTrough: { value: new THREE.Color() },
        cGlint: { value: new THREE.Color() },
        cShade: { value: new THREE.Vector3(0.5, 0.56, 0.72) },
        fogColor: { value: new THREE.Color() },
        tNear: { value: tN },
        tFar: { value: tF },
        tSec: { value: 0 },
        fogNear: { value: 30 },
        fogFar: { value: 300 },
      },
    });
    const wg = new THREE.PlaneGeometry(600, 600);
    wg.rotateX(-Math.PI / 2);
    waterMesh = new THREE.Mesh(wg, waterMat);
    waterMesh.position.y = options.waterY ?? 0;
    waterMesh.layers.set(NOINK);
    scene.add(waterMesh);
  }

  let curLook: LookMode | null = null;

  const update = (mode: LookMode, cam: THREE.PerspectiveCamera, lookTarget: THREE.Vector3, tSec: number, showWater?: boolean) => {
    const L = LIGHTS[mode];
    const LK = LOOK[mode];
    const showClouds = mode !== "space" && mode !== "underwater";
    cloudGroup.visible = showClouds;
    for (const sp of cloudSprites) sp.visible = showClouds;
    if (waterMesh && showWater !== undefined) waterMesh.visible = showWater;

    skyMesh.position.copy(cam.position);
    // Sun relative to camera axis (stable across shot!)
    const fwd = new THREE.Vector3().subVectors(lookTarget, cam.position);
    fwd.y = 0;
    if (fwd.lengthSq() < 0.001) fwd.set(0, 0, -1);
    fwd.normalize();
    const camYaw = Math.atan2(fwd.x, fwd.z);
    const sunAz = camYaw + L.az * RAD;
    const sunEl = L.el * RAD;
    const dir = new THREE.Vector3(Math.sin(sunAz) * Math.cos(sunEl), Math.sin(sunEl), Math.cos(sunAz) * Math.cos(sunEl));

    sun.position.copy(lookTarget).addScaledVector(dir, 90);
    sun.target.position.copy(lookTarget);
    sun.target.updateMatrixWorld();

    if (curLook !== mode) {
      curLook = mode;
      sun.color.copy(lin(L.sunCol));
      sun.intensity = L.sunI;
      sun.shadow.bias = L.bias;
      sun.shadow.normalBias = L.normalBias;
      hemi.color.copy(lin(L.sky));
      hemi.groundColor.copy(lin(L.ground));
      hemi.intensity = L.hemiI;

      fog.color.copy(untone(lin(L.fog)));
      fog.near = L.fogNear;
      fog.far = L.fogFar;

      const sCols = [skyUniforms.c0, skyUniforms.c1, skyUniforms.c2, skyUniforms.c3, skyUniforms.c4];
      LK.sky.c.forEach((hex, idx) => (sCols[idx].value as THREE.Color).copy(untone(lin(hex))));
      (skyUniforms.sunCol.value as THREE.Color).copy(untone(lin(L.sunDisc !== "#000000" ? L.sunDisc : L.sunCol)));
      skyUniforms.sunVis.value = mode === "golden" || mode === "night" || mode === "space" || mode === "underwater" ? 1 : 0;
      skyUniforms.starStrength.value = mode === "space" ? 1.4 : mode === "night" ? 0.85 : 0;

      // Sync cloud palette dynamically when crossing day <-> golden <-> storm
      const cloudPal = mode === "golden" ? CLOUD_GOLD : CLOUD_DAY;
      cloudSprites.forEach((sp, idx) => {
        sp.material.map = cloudHD(idx + 1, cloudPal);
        sp.material.needsUpdate = true;
      });

      // Update Nafay twoTone world lighting + cardShade character lighting uniforms
      TONE.uLitCol.value.set(...L.lit);
      TONE.uShadeCol.value.set(...L.shade);
      TONE.uShadeLift.value.set(...L.lift);
      TONE.uLambert.value = L.lambert;
      TONE.uSideK.value = L.sideK;
      TONE.uTerm.value = L.term;
      TONE.uBounce.value.set(...LK.bounce);
      TONE.uSat.value = LK.sat;

      CHAR.uCharTint.value.set(...L.charTint);
      CHAR.uCharShade.value = L.charShade;
      CHAR.uGrad.value = L.charGrad;
      CHAR.uBodyGrad.value = L.bodyGrad;
      CHAR.uSideTint.value.set(...L.sideTint);

      if (waterMat) {
        (waterMat.uniforms.cNear.value as THREE.Color).copy(untone(lin(LK.water.near)));
        (waterMat.uniforms.cMid.value as THREE.Color).copy(untone(lin(LK.water.mid)));
        (waterMat.uniforms.cFar.value as THREE.Color).copy(untone(lin(LK.water.far)));
        (waterMat.uniforms.cCrest.value as THREE.Color).copy(untone(lin(LK.water.crest)));
        (waterMat.uniforms.cTrough.value as THREE.Color).copy(untone(lin(LK.water.trough)));
        (waterMat.uniforms.cGlint.value as THREE.Color).copy(untone(lin(LK.water.glint)));
        (waterMat.uniforms.cShade.value as THREE.Vector3).set(...LK.water.shade);
        (waterMat.uniforms.fogColor.value as THREE.Color).copy(fog.color);
        waterMat.uniforms.fogNear.value = L.fogNear;
        waterMat.uniforms.fogFar.value = L.fogFar;
      }
    }

    (skyUniforms.sunDir.value as THREE.Vector3).copy(dir);
    if (waterMat) waterMat.uniforms.tSec.value = tSec;
    cloudGroup.position.x = Math.sin(tSec * 0.04) * 3.5;

    return sun.position.clone();
  };

  const dispose = () => {
    scene.remove(skyMesh, cloudGroup, hemi, sun, sun.target);
    skyGeo.dispose();
    skyMat.dispose();
    if (waterMesh) {
      scene.remove(waterMesh);
      waterMesh.geometry.dispose();
      waterMat?.dispose();
    }
    for (const sp of cloudSprites) sp.material.dispose();
  };

  return { update, dispose, sun };
}
