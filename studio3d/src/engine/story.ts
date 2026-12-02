import * as THREE from "three";
import type { LookMode } from "./lights";

export const FPS = 30;
export const D0 = 6.0;
export const BRIDGE_Y = D0;
export const fr = (sec: number) => Math.round(sec * FPS);
export const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);
export const smooth = (a: number, b: number, x: number) => {
  const t = clamp01((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
export const smoother = (t: number) => {
  const u = clamp01(t);
  return u * u * u * (u * (u * 6 - 15) + 10);
};
export const easeOut = (t: number) => {
  const u = clamp01(t);
  return 1 - (1 - u) ** 3;
};
export const easeIn = (t: number) => {
  const u = clamp01(t);
  return u * u * u;
};

export interface WordTiming {
  word: string;
  start: number;
  end: number;
}

export interface KeyframeVal {
  f: number;
  pos?: [number, number, number];
  rot?: [number, number, number];
  scale?: [number, number, number] | number;
}

export interface PropSpec {
  id: string;
  kind: string;
  pos: [number, number, number];
  rot?: [number, number, number];
  scale?: [number, number, number] | number;
  color?: string;
  accent?: string;
  variant?: number;
  seed?: number;
  keys?: KeyframeVal[];
  spin?: [number, number, number];
  bob?: [number, number]; // [amp, freqHz]
  swing?: [number, number, number]; // [axis: 0|1|2, ampRad, freqHz]
}

export interface ActorKeySpec {
  f: number;
  pos: [number, number, number];
  facing?: number; // radians world yaw
  pose?: "stand" | "march" | "stroll" | "sit" | "fall" | "push";
  expr?: string;
  prop?: string | null;
  tilt?: number;
  headTilt?: number;
  look?: number;
  wave?: number;
}

export interface ActorSpec {
  id: string;
  role: string; // e.g. 'cleopatra', 'pharaoh', 'astronaut', 'viking', 'roman', 'scientist', 'worker', 'citizen', 'soldier', 'judge', 'diver', 'kid'
  seed: number;
  scale?: number;
  variant?: number;
  skin?: string;
  jacket?: string;
  pants?: string;
  hat?: string | null;
  pose?: "stand" | "march" | "stroll" | "sit" | "fall" | "push";
  expr?: string;
  prop?: string | null;
  pos: [number, number, number];
  facing?: number;
  speed?: number; // gait phase speed multiplier
  talkAt?: [number, number][];
  keys?: ActorKeySpec[];
}

export interface FxSpec {
  id: string;
  kind: "burst" | "splash" | "puff" | "stars" | "creak" | "ring" | "spark" | "fire" | "bubble" | "note";
  pos: [number, number, number];
  startFrame: number;
  durationFrames: number;
  scale?: number;
  color?: string;
  rise?: number;
  seed?: number;
}

export type EnvKind =
  | "giza"
  | "moon"
  | "siberia_forest"
  | "boston_street"
  | "viking_fjord"
  | "jurassic_coast"
  | "highway_tree"
  | "jungle_outpost"
  | "highway_tanker"
  | "railroad_desert"
  | "roman_harbor"
  | "london_sewer"
  | "underwater_wreck"
  | "oxford_quad"
  | "aztec_lake"
  | "town_bridge"
  | "palace_hall"
  | "courtroom"
  | "laboratory"
  | "roman_senate"
  | "salem_village"
  | "congo_jungle"
  | "haiti_plantation"
  | "hiroshima_city"
  | "north_atlantic"
  | "constantinople_walls"
  | "paris_revolution";

export interface SceneSpec {
  id: string;
  env: EnvKind;
  look: LookMode;
  water?: boolean;
  waterY?: number;
  clouds?: boolean;
  stars?: boolean;
  seed?: number;
  props: PropSpec[];
  actors: ActorSpec[];
  fx: FxSpec[];
}

export interface CamKeySpec {
  f: number;
  pos: [number, number, number];
  lookAt: [number, number, number];
  fov?: number;
  rollDeg?: number;
  ease?: "smooth" | "out" | "in" | "linear";
}

export interface ShotSpec {
  id: number;
  sceneId: string;
  startFrame: number;
  endFrame: number;
  look: LookMode;
  transition?: "cut" | "xfade" | "flash";
  xfadeFrames?: number;
  camKeys: CamKeySpec[];
  pushDrift?: [number, number, number]; // steady per-shot anti-freeze camera drift over the shot
  pushZoom?: number; // steady subtle fov tighten (e.g. -3 deg) so zero frames freeze
  dof?: [number, number, number]; // [focusDist, maxBlur, range]
  kickFrame?: number;
  kickAmp?: number;
  foreground?: { kind: string; offset: [number, number, number]; scale?: number };
  clause?: string;
}

export interface ShortPlan {
  title: string;
  fps: number;
  durationFrames: number;
  words: WordTiming[];
  scenes: SceneSpec[];
  shots: ShotSpec[];
  showCaptions?: boolean;
}

export type CamEval = {
  pos: THREE.Vector3;
  look: THREE.Vector3;
  fov: number;
  roll: number;
  shot: ShotSpec;
  dof: [number, number, number];
};

function interpTuple3(a: [number, number, number], b: [number, number, number], t: number): [number, number, number] {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}

export function evalCam(plan: ShortPlan, frame: number, shotOverride?: ShotSpec): CamEval {
  const shot =
    shotOverride ??
    plan.shots.find((s) => frame >= s.startFrame && frame < s.endFrame) ??
    plan.shots[plan.shots.length - 1];

  const keys = shot.camKeys;
  let pos: [number, number, number] = keys[0]?.pos ?? [0, 5, 16];
  let look: [number, number, number] = keys[0]?.lookAt ?? [0, 2, 0];
  let fov = keys[0]?.fov ?? 42;
  let roll = keys[0]?.rollDeg ?? 0;

  if (keys.length >= 2) {
    let i = 0;
    while (i < keys.length - 2 && frame >= keys[i + 1].f) i++;
    const a = keys[i], b = keys[i + 1];
    const span = Math.max(1, b.f - a.f);
    const u = clamp01((frame - a.f) / span);
    const e = b.ease === "out" ? easeOut(u) : b.ease === "in" ? easeIn(u) : b.ease === "linear" ? u : smoother(u);
    pos = interpTuple3(a.pos, b.pos, e);
    look = interpTuple3(a.lookAt, b.lookAt, e);
    fov = (a.fov ?? 42) + ((b.fov ?? a.fov ?? 42) - (a.fov ?? 42)) * e;
    roll = (a.rollDeg ?? 0) + ((b.rollDeg ?? 0) - (a.rollDeg ?? 0)) * e;
  }

  // Anti-freeze micro-creep on every single frame (Nafay rule: zero frozen holds >= 4f)
  const shotSpan = Math.max(1, shot.endFrame - shot.startFrame);
  const progress = clamp01((frame - shot.startFrame) / shotSpan);
  const drift = shot.pushDrift ?? [0.28 * (shot.id % 2 === 0 ? 1 : -1), 0.06, -0.55];
  pos = [
    pos[0] + drift[0] * progress,
    pos[1] + drift[1] * progress,
    pos[2] + drift[2] * progress,
  ];
  fov += (shot.pushZoom ?? -2.4) * progress;

  // 7-frame alternating impact shake on kickFrame
  if (shot.kickFrame !== undefined) {
    const dt = frame - shot.kickFrame;
    if (dt >= 0 && dt < 7) {
      const k = Math.exp(-dt * 0.42) * (dt % 2 === 0 ? 1 : -1) * (shot.kickAmp ?? 0.35);
      pos[1] += k * 0.6;
      pos[0] += k * 0.35;
      roll += k * 1.4;
    }
  }

  // Subtle organic breathing motion even during long holds
  pos[1] += Math.sin(frame * 0.08) * 0.025;

  const pV = new THREE.Vector3(...pos);
  const lV = new THREE.Vector3(...look);
  const autoFocus = Math.max(3, pV.distanceTo(lV));
  const dof: [number, number, number] = shot.dof ?? [autoFocus, 0.28, autoFocus * 0.9];

  return { pos: pV, look: lV, fov, roll, shot, dof };
}
