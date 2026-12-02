type C3 = [number, number, number];
export type LookMode = "day" | "golden" | "night" | "space" | "underwater" | "storm";

export type LightPreset = {
  az: number; el: number;
  lit: C3; shade: C3; lift: C3; lambert: number; sideK: number; term: number;
  charTint: C3; charShade: number; charGrad: number; bodyGrad: number; sideTint: C3;
  blob: C3; actorShadow: boolean;
  top: string; hor: string; skyCurve: C3; fog: string; fogNear: number; fogFar: number; sunDisc: string;
  sunCol: string; sunI: number; sky: string; ground: string; hemiI: number;
  bias: number; normalBias: number;
};

export const LIGHTS: Record<LookMode, LightPreset> = {
  day: {
    az: 75, el: 48,
    lit: [1.58, 1.5, 1.33], shade: [0.3, 0.29, 0.36], lift: [0.05, 0.06, 0.11], lambert: 0.35, sideK: 0.84, term: 0.2,
    charTint: [1.0, 0.94, 0.92], charShade: 0.86, charGrad: 0.07, bodyGrad: 0.2, sideTint: [0.92, 0.90, 0.96],
    blob: [0.62, 0.58, 0.58], actorShadow: false,
    top: "#3e7fd2", hor: "#b8d0ec", skyCurve: [0.0, 0.5, 0.6], fog: "#b8d0ec", fogNear: 25, fogFar: 300, sunDisc: "#000000",
    sunCol: "#fff3e0", sunI: 2.8, sky: "#dcecff", ground: "#b49a78", hemiI: 0.55,
    bias: -0.00025, normalBias: 0.015,
  },
  golden: {
    az: 46, el: 18,
    lit: [1.55, 0.92, 0.42], shade: [0.18, 0.18, 0.34], lift: [0.05, 0.06, 0.16], lambert: 0.36, sideK: 0.84, term: 0.11,
    charTint: [1.0, 0.78, 0.56], charShade: 0.88, charGrad: 0.1, bodyGrad: 0.25, sideTint: [0.85, 0.80, 0.95],
    blob: [0.75, 0.74, 0.9], actorShadow: true,
    top: "#6a4f8c", hor: "#ffd08a", skyCurve: [0.05, 0.6, 1.0], fog: "#efb489", fogNear: 50, fogFar: 380, sunDisc: "#ffcf9e",
    sunCol: "#ffab5e", sunI: 5.5, sky: "#d8b0b8", ground: "#8a6a60", hemiI: 0.5,
    bias: -0.0006, normalBias: 0.03,
  },
  night: {
    az: 55, el: 34,
    lit: [0.85, 0.96, 1.28], shade: [0.16, 0.20, 0.36], lift: [0.06, 0.08, 0.16], lambert: 0.36, sideK: 0.86, term: 0.2,
    charTint: [0.86, 0.92, 1.0], charShade: 0.82, charGrad: 0.09, bodyGrad: 0.22, sideTint: [0.78, 0.84, 0.98],
    blob: [0.55, 0.58, 0.75], actorShadow: false,
    top: "#0e1938", hor: "#2e487a", skyCurve: [0.0, 0.4, 0.8], fog: "#223862", fogNear: 28, fogFar: 260, sunDisc: "#f2f5ff",
    sunCol: "#bfd8ff", sunI: 2.2, sky: "#4e6fa8", ground: "#2c344a", hemiI: 0.48,
    bias: -0.0003, normalBias: 0.02,
  },
  space: {
    az: 60, el: 30,
    lit: [1.55, 1.52, 1.44], shade: [0.18, 0.20, 0.28], lift: [0.04, 0.05, 0.09], lambert: 0.42, sideK: 0.84, term: 0.14,
    charTint: [1.0, 0.97, 0.92], charShade: 0.82, charGrad: 0.10, bodyGrad: 0.24, sideTint: [0.82, 0.86, 0.95],
    blob: [0.42, 0.44, 0.52], actorShadow: true,
    top: "#050711", hor: "#0d1224", skyCurve: [0.0, 0.3, 0.7], fog: "#080b18", fogNear: 90, fogFar: 420, sunDisc: "#fff7e0",
    sunCol: "#fff4d8", sunI: 3.2, sky: "#1c2440", ground: "#353742", hemiI: 0.35,
    bias: -0.0003, normalBias: 0.02,
  },
  underwater: {
    az: 25, el: 64,
    lit: [0.82, 1.38, 1.52], shade: [0.16, 0.34, 0.48], lift: [0.06, 0.15, 0.22], lambert: 0.38, sideK: 0.85, term: 0.25,
    charTint: [0.78, 0.96, 1.0], charShade: 0.84, charGrad: 0.08, bodyGrad: 0.22, sideTint: [0.68, 0.88, 0.98],
    blob: [0.45, 0.60, 0.68], actorShadow: false,
    top: "#0b4e73", hor: "#1d85a6", skyCurve: [0.0, 0.5, 0.8], fog: "#167396", fogNear: 14, fogFar: 130, sunDisc: "#a2f4ff",
    sunCol: "#99ecff", sunI: 2.5, sky: "#3ea7c8", ground: "#18465a", hemiI: 0.62,
    bias: -0.00025, normalBias: 0.015,
  },
  storm: {
    az: 45, el: 40,
    lit: [1.18, 1.24, 1.30], shade: [0.24, 0.28, 0.38], lift: [0.06, 0.08, 0.12], lambert: 0.35, sideK: 0.84, term: 0.24,
    charTint: [0.92, 0.95, 1.0], charShade: 0.86, charGrad: 0.07, bodyGrad: 0.2, sideTint: [0.84, 0.88, 0.95],
    blob: [0.56, 0.58, 0.64], actorShadow: false,
    top: "#2f3d56", hor: "#6a7b92", skyCurve: [0.0, 0.5, 0.8], fog: "#687a92", fogNear: 20, fogFar: 220, sunDisc: "#000000",
    sunCol: "#d8e4f5", sunI: 2.3, sky: "#7e8fa6", ground: "#4a5360", hemiI: 0.6,
    bias: -0.00025, normalBias: 0.015,
  },
};

export type WorldLook = {
  sky: { c: string[]; e: number[] };
  water: { near: string; mid: string; far: string; crest: string; trough: string; glint: string; shade: C3 };
  bounce: C3;
  sat: number;
  cloud: { lit: string; mid: string; shade: string };
};

export const LOOK: Record<LookMode, WorldLook> = {
  day: {
    sky: { c: ["#b8d0ec", "#9cbfea", "#6a9fe0", "#4f8cdb", "#3373cc"], e: [0, 3, 8, 16, 40] },
    water: { near: "#22a7b6", mid: "#167fb2", far: "#1a5596", crest: "#7ddfe8", trough: "#0e4a80", glint: "#ffffff", shade: [0.5, 0.56, 0.72] },
    cloud: { lit: "#fbf8f1", mid: "#e1e5f3", shade: "#c3cbe9" },
    bounce: [0, 0, 0],
    sat: 1.08,
  },
  golden: {
    sky: { c: ["#ffc47c", "#f7ae78", "#e8967c", "#c4848e", "#8a6f8a"], e: [0, 4, 10, 20, 40] },
    water: { near: "#1e3a6e", mid: "#355f96", far: "#d4a48e", crest: "#d9a088", trough: "#16294f", glint: "#ffe2b0", shade: [0.42, 0.46, 0.72] },
    cloud: { lit: "#ffd2a8", mid: "#f2a08f", shade: "#a98fc4" },
    bounce: [0.04, 0.02, 0.0],
    sat: 1.1,
  },
  night: {
    sky: { c: ["#2e487a", "#253b68", "#1a2b52", "#121f3f", "#0b142c"], e: [0, 4, 10, 22, 42] },
    water: { near: "#153052", mid: "#1b406c", far: "#284c7c", crest: "#688ec4", trough: "#0c1c36", glint: "#dce8ff", shade: [0.35, 0.42, 0.64] },
    cloud: { lit: "#6f86b2", mid: "#4d608c", shade: "#344469" },
    bounce: [0.02, 0.03, 0.06],
    sat: 0.98,
  },
  space: {
    sky: { c: ["#0c1122", "#090d1b", "#060914", "#04060d", "#020308"], e: [0, 4, 10, 22, 42] },
    water: { near: "#10162b", mid: "#0a0e1d", far: "#060914", crest: "#46588c", trough: "#03050a", glint: "#ffffff", shade: [0.3, 0.35, 0.5] },
    cloud: { lit: "#1f2948", mid: "#141b32", shade: "#0d1122" },
    bounce: [0.02, 0.02, 0.03],
    sat: 1.02,
  },
  underwater: {
    sky: { c: ["#2392b2", "#1d7a9c", "#156385", "#0d4a6b", "#083452"], e: [0, 4, 10, 22, 42] },
    water: { near: "#24a6c2", mid: "#1b809e", far: "#105975", crest: "#9cf2ff", trough: "#0a394f", glint: "#d6fbff", shade: [0.36, 0.52, 0.65] },
    cloud: { lit: "#6bd6e8", mid: "#3ba2ba", shade: "#1b6a82" },
    bounce: [0.02, 0.07, 0.09],
    sat: 1.05,
  },
  storm: {
    sky: { c: ["#73849c", "#62738c", "#4d5e78", "#3a4963", "#2b364d"], e: [0, 4, 10, 22, 42] },
    water: { near: "#2e506b", mid: "#284359", far: "#3b5266", crest: "#8fa6ba", trough: "#1c2e3d", glint: "#c8d6e3", shade: [0.42, 0.48, 0.56] },
    cloud: { lit: "#b5c2d1", mid: "#7e8fa3", shade: "#536275" },
    bounce: [0.01, 0.02, 0.03],
    sat: 0.92,
  },
};
