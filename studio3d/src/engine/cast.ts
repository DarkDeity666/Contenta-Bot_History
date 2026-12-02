import * as THREE from "three";
import {
  Pen, bodyFront, bodySide, characterOutfit, fxNote, fxBurst, fxSplash, fxPuff, fxStars, fxCreak, fxRing, fxBlob, fxShadow, fxContact,
  fxSpark, fxFire, fxBubble, Outfit, Expr, Prop,
} from "./toon";
import { FPS, ActorSpec, ActorKeySpec, FxSpec, clamp01 } from "./story";
import { LIGHTS, LookMode } from "./lights";
import { NOINK } from "./ink";
import { cardShade, blobMaterial, CARD_K } from "./cardshade";

type Entry = { cv: HTMLCanvasElement; tex: THREE.CanvasTexture; w: number; h: number };
export type Req = { key: string; w: number; h: number; k: number; draw: (p: Pen) => void; tex?: THREE.CanvasTexture };

const makeEntry = (w: number, h: number): Entry => {
  const cv = document.createElement("canvas");
  cv.width = w;
  cv.height = h;
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return { cv, tex, w, h };
};

export class Pool {
  private live = new Map<string, Entry>();
  private free = new Map<string, Entry[]>();
  private queue: [string, Req][] = [];
  private hit = new Set<string>();

  frame() {
    this.hit.clear();
    this.queue.length = 0;
  }

  ask(key: string, w: number, h: number, k: number, draw: (p: Pen) => void): THREE.CanvasTexture {
    this.hit.add(key);
    const e = this.live.get(key);
    if (e && e.w === w && e.h === h) return e.tex;
    const req: Req = { key, w, h, k, draw };
    this.queue.push([key, req]);
    const list = this.free.get(`${w}x${h}`);
    const slot = list?.pop() ?? makeEntry(w, h);
    if (e) {
      const d = this.free.get(`${e.w}x${e.h}`) ?? [];
      d.push(e);
      this.free.set(`${e.w}x${e.h}`, d);
    }
    this.live.set(key, slot);
    req.tex = slot.tex;
    return slot.tex;
  }

  flush() {
    const tmp = new Set<string>();
    for (const [key, e] of this.live) {
      if (!this.hit.has(key)) {
        const d = this.free.get(`${e.w}x${e.h}`) ?? [];
        d.push(e);
        this.free.set(`${e.w}x${e.h}`, d);
        this.live.delete(key);
      } else if (e.w >= 1400) {
        tmp.add(key);
      }
    }
    for (const [key, req] of this.queue) {
      const e = this.live.get(key)!;
      const g = e.cv.getContext("2d")!;
      g.save();
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.clearRect(0, 0, e.w, e.h);
      g.scale(req.k, req.k);
      req.draw(new Pen(g));
      g.restore();
      e.tex.needsUpdate = true;
    }
    void tmp;
  }

  dispose() {
    for (const e of this.live.values()) e.tex.dispose();
    for (const list of this.free.values()) for (const e of list) e.tex.dispose();
    this.live.clear();
    this.free.clear();
  }
}

export const POOL = new Pool();
const CHAR_H = 1.95;
const H_DESIGN = 975;
const TIERS = [
  [30, 1800, 3000, 3],
  [85, 900, 1500, 1.5],
  [210, 480, 800, 0.8],
  [1e9, 240, 400, 0.4],
] as const;

export const tier = (d: number) => TIERS.find((t) => d < t[0])!;

const DEG = 180 / Math.PI;
export const light2D = (camYaw: number, sunPos: THREE.Vector3) =>
  -(Math.atan2(sunPos.x, sunPos.z) - camYaw) * DEG - 90;

export const viewOf = (cam: THREE.PerspectiveCamera, pos: THREE.Vector3, facing: number): { side: -1 | 0 | 1; mirror: boolean } => {
  const c = Math.atan2(cam.position.x - pos.x, cam.position.z - pos.z);
  let d = (((c - facing) * DEG) % 360 + 540) % 360 - 180;
  const a = Math.abs(d);
  if (a < 32) return { side: 0, mirror: false };
  if (a > 125) return { side: d > 0 ? 1 : -1, mirror: d < 0 };
  return { side: d > 0 ? 1 : -1, mirror: false };
};

export const lidAt = (t: number, seed: number, trig?: number): number => {
  const pulse = (u: number) => (u < 0 || u > 0.14 ? 0 : Math.sin((u / 0.14) * Math.PI));
  const f = (t * 0.43 + ((seed * 0.37) % 1)) % 1;
  const base = pulse(f * 2.1);
  return trig !== undefined ? Math.max(base, pulse(t - trig)) : base;
};

const cardGeo = new THREE.PlaneGeometry(0.6 * CHAR_H, CHAR_H);
cardGeo.translate(0, (H_DESIGN / 1000) * CHAR_H - CHAR_H / 2, 0);

const unitGeo = new THREE.PlaneGeometry(1, 1);

const SH_BLOBS = new Map<string, THREE.MeshBasicMaterial>();
const blobMat = (pool: Pool, col: string): THREE.MeshBasicMaterial => {
  let m = SH_BLOBS.get(col);
  if (!m) {
    const tex = pool.ask("fxBlob_soft_" + col, 128, 128, 1, (p) => fxBlob(p, col));
    m = new THREE.MeshBasicMaterial({
      map: tex,
      transparent: true,
      depthWrite: false,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -2,
    });
    SH_BLOBS.set(col, m);
  }
  return m;
};

const SH_SHADOWS = new Map<string, THREE.MeshBasicMaterial>();
const shadowMat = (pool: Pool, col: string): THREE.MeshBasicMaterial => {
  let m = SH_SHADOWS.get(col);
  if (!m) {
    const tex = pool.ask("fxShadow_" + col, 128, 256, 1, (p) => fxShadow(p, col));
    m = blobMaterial(tex);
    SH_SHADOWS.set(col, m);
  }
  return m;
};

const fxGeo = new THREE.PlaneGeometry(1, 1);

export class DynamicActor {
  group = new THREE.Group();
  card: THREE.Mesh;
  mat: THREE.MeshLambertMaterial;
  blobMesh: THREE.Mesh;
  shadowMesh: THREE.Mesh;
  outfit: Outfit;
  spec: ActorSpec;
  heightRatio = 1.0;

  constructor(spec: ActorSpec, pool: Pool) {
    this.spec = spec;
    const base = characterOutfit(spec.role, spec.variant ?? spec.seed);
    this.outfit = {
      ...base,
      ...(spec.skin ? { skin: spec.skin } : {}),
      ...(spec.jacket ? { jacket: spec.jacket } : {}),
      ...(spec.pants ? { pants: spec.pants } : {}),
      ...(spec.hat !== undefined ? { hat: spec.hat } : {}),
    };
    this.heightRatio = spec.scale ?? 1.0;
    this.mat = cardShade(new THREE.MeshLambertMaterial({ transparent: true, alphaTest: 0.45, side: THREE.DoubleSide }));
    this.card = new THREE.Mesh(cardGeo, this.mat);
    this.card.layers.set(NOINK);
    this.card.castShadow = false; // soft radial contact blob replaces quad shadow cleanly

    const bm = blobMat(pool, "#726d6a");
    this.blobMesh = new THREE.Mesh(unitGeo, bm);
    this.blobMesh.rotation.x = -Math.PI / 2;
    this.blobMesh.position.y = 0.035;
    this.blobMesh.scale.set(1.15, 0.85, 1);
    this.blobMesh.layers.set(NOINK);

    const sm = shadowMat(pool, "#8e8892");
    this.shadowMesh = new THREE.Mesh(unitGeo, sm);
    this.shadowMesh.rotation.x = -Math.PI / 2;
    this.shadowMesh.position.y = 0.022;
    this.shadowMesh.scale.set(0.85, 2.1, 1);
    this.shadowMesh.layers.set(NOINK);
    this.shadowMesh.visible = false;

    this.group.add(this.card, this.blobMesh);
    this.group.scale.setScalar(this.heightRatio);
  }

  private evalKey(frame: number): {
    pos: [number, number, number];
    facing: number;
    pose: NonNullable<ActorSpec["pose"]>;
    expr: Expr;
    prop: Prop;
    tilt: number;
    headTilt: number;
    look: number;
    wave?: number;
    trigBlink?: number;
  } {
    const keys = this.spec.keys;
    let pos: [number, number, number] = [...this.spec.pos];
    let facing = this.spec.facing ?? 0;
    let pose = this.spec.pose ?? "stand";
    let expr = (this.spec.expr ?? "neutral") as Expr;
    let prop = (this.spec.prop ?? null) as Prop;
    let tilt = 0;
    let headTilt = 0;
    let look = 0;
    let wave: number | undefined = undefined;
    let trigBlink: number | undefined = undefined;

    if (keys && keys.length > 0) {
      let idx = 0;
      while (idx < keys.length - 1 && frame >= keys[idx + 1].f) idx++;
      const a: ActorKeySpec = keys[idx];
      const b: ActorKeySpec | undefined = keys[idx + 1];
      if (b && b.f > a.f) {
        const u = clamp01((frame - a.f) / (b.f - a.f));
        pos = [
          a.pos[0] + (b.pos[0] - a.pos[0]) * u,
          a.pos[1] + (b.pos[1] - a.pos[1]) * u,
          a.pos[2] + (b.pos[2] - a.pos[2]) * u,
        ];
        const fa = a.facing ?? facing;
        const fb = b.facing ?? fa;
        facing = fa + (fb - fa) * u;
        tilt = (a.tilt ?? 0) + ((b.tilt ?? a.tilt ?? 0) - (a.tilt ?? 0)) * u;
        headTilt = (a.headTilt ?? 0) + ((b.headTilt ?? a.headTilt ?? 0) - (a.headTilt ?? 0)) * u;
        look = (a.look ?? 0) + ((b.look ?? a.look ?? 0) - (a.look ?? 0)) * u;
        wave = a.wave !== undefined ? a.wave + ((b.wave ?? a.wave) - a.wave) * u : b.wave;
      } else {
        pos = [...a.pos];
        facing = a.facing ?? facing;
        tilt = a.tilt ?? 0;
        headTilt = a.headTilt ?? 0;
        look = a.look ?? 0;
        wave = a.wave;
      }
      pose = a.pose ?? pose;
      expr = (a.expr ?? expr) as Expr;
      if (a.prop !== undefined) prop = (a.prop ?? null) as Prop;
      if (idx > 0 && keys[idx].expr !== keys[idx - 1].expr) trigBlink = keys[idx].f / FPS;
    }

    // Dynamic emotional mouth articulation, head nodding & eye movement across ALL emotions!
    const talking = (this.spec.talkAt ?? []).some(([s, e]) => frame >= s && frame <= e);
    if (talking) {
      const beat = Math.floor(frame / 4) % 3;
      if (expr === "neutral" || expr === "heroic" || expr === "smile") {
        expr = (beat === 0 ? "smile" : beat === 1 ? "grin" : "smile_closed") as Expr;
      } else if (expr === "stern" || expr === "angry") {
        expr = (beat === 0 ? "angry" : beat === 1 ? "pained" : "stern") as Expr;
      } else if (expr === "nervous" || expr === "fear" || expr === "shock") {
        expr = (beat === 0 ? "fear" : beat === 1 ? "shock" : "nervous") as Expr;
      } else if (expr === "sad") {
        expr = (beat === 0 ? "sad" : beat === 1 ? "nervous" : "pained") as Expr;
      } else if (expr === "plotting") {
        expr = (beat === 0 ? "plotting" : "smile") as Expr;
      } else if (expr === "grin" || expr === "laugh") {
        expr = (beat === 0 ? "grin" : "laugh") as Expr;
      }
      tilt += Math.sin(frame * 0.38 + this.spec.seed) * 2.8;
      headTilt += Math.sin(frame * 0.42 + this.spec.seed * 0.7) * 4.2;
      look += Math.sin(frame * 0.24 + this.spec.seed) * 0.65;
    } else {
      headTilt += Math.sin(frame * 0.09 + this.spec.seed) * 1.6;
      look += Math.sin(frame * 0.07 + this.spec.seed) * 0.35;
    }

    return { pos, facing, pose, expr, prop, tilt, headTilt, look, wave, trigBlink };
  }

  update(frame: number, tSec: number, cam: THREE.PerspectiveCamera, sunPos: THREE.Vector3, lookMode: LookMode, pool: Pool) {
    const st = this.evalKey(frame);
    const prevSt = this.evalKey(Math.max(0, frame - 1));
    const nextSt = this.evalKey(frame + 1);
    const dx = nextSt.pos[0] - prevSt.pos[0];
    const dz = nextSt.pos[2] - prevSt.pos[2];
    const mps = Math.hypot(dx, dz) * (FPS / 2); // instantaneous horizontal ground speed (m/s)
    const startPos = this.spec.keys?.[0]?.pos ?? this.spec.pos;
    const distTraveled = Math.hypot(st.pos[0] - startPos[0], st.pos[2] - startPos[2]);

    this.group.position.set(st.pos[0], st.pos[1], st.pos[2]);

    const camYaw = Math.atan2(cam.position.x - st.pos[0], cam.position.z - st.pos[2]);
    this.card.rotation.y = camYaw;
    const dist = cam.position.distanceTo(this.group.position);
    const [, cw, ch, ck] = tier(dist);

    const view = viewOf(cam, this.group.position, st.facing);
    const l2 = light2D(camYaw, sunPos);
    const lid = lidAt(tSec, this.spec.seed, st.trigBlink);

    // Zero moonwalking: only cycle walk legs when physically moving across ground, phase locked to arc distance!
    const wantsWalk = st.pose === "march" || st.pose === "stroll";
    const isMoving = wantsWalk && mps >= 0.25;
    const effectivePose = wantsWalk && !isMoving ? "stand" : st.pose;
    const phRaw = isMoving ? ((distTraveled / 1.55 + (this.spec.seed % 7) * 0.14) % 1) : 0;
    const phaseBin = isMoving ? Math.round(phRaw * 16) / 16 : 0;
    const lidBin = Math.round(lid * 4) / 4;
    const propKey = st.prop ?? "none";

    // Render crisp character card via Pool
    const viewTag = view.side !== 0 && isMoving ? `S${view.mirror ? "L" : "R"}` : "F";
    const headBin = Math.round(st.headTilt / 2);
    const lookBin = Math.round(st.look * 2);
    const key = `act_${this.spec.id}_${cw}x${ch}_${viewTag}_${effectivePose}_${st.expr}_${propKey}_${phaseBin}_${lidBin}_${Math.round(l2 / 30)}_${Math.round((st.wave ?? 0) * 4)}_${headBin}_${lookBin}`;

    const tex = pool.ask(key, cw, ch, ck, (p) => {
      if (view.side !== 0 && isMoving) {
        if (view.mirror) {
          p.g.translate(600, 0);
          p.g.scale(-1, 1);
        }
        bodySide(p, this.outfit, {
          phase: phaseBin,
          expr: st.expr,
          mode: effectivePose === "march" ? "march" : "stand",
          stride: Math.min(1.15, Math.max(0.55, mps / 1.55)),
          blink: lidBin,
          light: l2,
          seed: this.spec.seed,
        });
      } else {
        const frontMode = effectivePose === "push" ? "stand" : effectivePose;
        bodyFront(p, this.outfit, {
          phase: phaseBin,
          expr: st.expr,
          mode: frontMode,
          blink: lidBin,
          prop: st.prop,
          tilt: st.tilt,
          headTilt: st.headTilt,
          look: st.look,
          wave: st.wave,
          light: l2,
          facing: view.side === 0 ? 0 : (view.side > 0 ? 1 : -1),
          seed: this.spec.seed,
        });
      }
    });

    const L = LIGHTS[lookMode];
    this.mat.map = tex;
    this.mat.needsUpdate = true;
    void L;
    CARD_K.uPx.value = 1;

    // Contact shadow & grounded alignment
    const grounded = st.pose !== "fall";
    this.blobMesh.visible = grounded;
    this.card.visible = true;
    void CARD_K;
    void fxContact;
  }

  dispose() {
    this.mat.dispose();
  }
}

export class DynamicFxItem {
  mesh: THREE.Mesh;
  mat: THREE.MeshBasicMaterial;
  spec: FxSpec;

  constructor(spec: FxSpec) {
    this.spec = spec;
    this.mat = new THREE.MeshBasicMaterial({ transparent: true, alphaTest: 0.08, depthWrite: false, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(fxGeo, this.mat);
    this.mesh.layers.set(NOINK);
    this.mesh.position.set(...spec.pos);
    const s = spec.scale ?? 1.8;
    this.mesh.scale.set(s, s, 1);
  }

  update(frame: number, cam: THREE.PerspectiveCamera, pool: Pool) {
    const start = this.spec.startFrame;
    const end = start + Math.max(1, this.spec.durationFrames);
    if (frame < start || frame > end) {
      this.mesh.visible = false;
      return;
    }
    this.mesh.visible = true;
    const u = clamp01((frame - start) / (end - start));
    const q = Math.round(u * 12) / 12;
    this.mesh.position.set(this.spec.pos[0], this.spec.pos[1] + (this.spec.rise ?? 0.6) * u, this.spec.pos[2]);
    this.mesh.quaternion.copy(cam.quaternion);

    const k = this.spec.kind;
    let w = 400;
    let h = 400;
    let sc = 1;
    let draw: (p: Pen) => void = (p) => fxBurst(p, q, this.spec.color ?? "#ffd447");

    if (k === "burst") {
      w = 500; h = 500;
      draw = (p) => fxBurst(p, q, this.spec.color ?? "#ffd447");
    } else if (k === "splash") {
      w = 800; h = 800;
      draw = (p) => fxSplash(p, q);
    } else if (k === "puff") {
      w = 300; h = 300;
      draw = (p) => fxPuff(p, q);
    } else if (k === "stars") {
      w = 420; h = 210;
      draw = (p) => fxStars(p, q);
    } else if (k === "creak") {
      w = 300; h = 300;
      draw = (p) => fxCreak(p, (Math.floor(frame / 4) % 4) as 0 | 1 | 2 | 3);
    } else if (k === "ring") {
      w = 600; h = 600;
      this.mesh.rotation.set(-Math.PI / 2, 0, 0);
      draw = (p) => fxRing(p, q);
    } else if (k === "spark") {
      w = 600; h = 600;
      draw = (p) => fxSpark(p, q);
    } else if (k === "fire") {
      w = 400; h = 600;
      draw = (p) => fxFire(p, (frame * 0.08) % 1);
    } else if (k === "bubble") {
      w = 400; h = 500;
      draw = (p) => fxBubble(p, u);
    } else if (k === "note") {
      w = 240; h = 240;
      draw = (p) => fxNote(p, this.spec.seed ?? 0, this.spec.color ?? "#f5b83d");
    }

    const key = `fx_${this.spec.id}_${k}_${q}`;
    const tex = pool.ask(key, w, h, sc, draw);
    this.mat.map = tex;
    this.mat.opacity = u > 0.8 ? 1 - (u - 0.8) / 0.2 : 1;
    this.mat.needsUpdate = true;
  }

  dispose() {
    this.mat.dispose();
  }
}
