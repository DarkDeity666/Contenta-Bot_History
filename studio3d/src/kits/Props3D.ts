import * as THREE from "three";
import { twoTone } from "../engine/shade";
import { facadeHD, roofHD, stoneHD, grassHD, planksHD, beamHD, cobbleHD } from "../engine/paint";
import { PropSpec, clamp01, smoother } from "../engine/story";

const MAT_CACHE = new Map<string, THREE.Material>();

export function toonMat(color: string, opts: { map?: THREE.Texture; shininess?: number; transparent?: boolean; opacity?: number; emissive?: string; emissiveIntensity?: number; side?: THREE.Side } = {}): THREE.Material {
  const key = `${color}_${opts.map?.uuid ?? ""}_${opts.shininess ?? 0}_${opts.transparent ? opts.opacity : 1}_${opts.emissive ?? ""}`;
  let m = MAT_CACHE.get(key);
  if (m) return m;

  if (opts.transparent) {
    m = new THREE.MeshPhongMaterial({
      color,
      transparent: true,
      opacity: opts.opacity ?? 0.4,
      shininess: opts.shininess ?? 70,
      specular: "#ffffff",
      side: opts.side ?? THREE.DoubleSide,
      depthWrite: false,
    });
  } else if (opts.shininess && opts.shininess > 0) {
    m = twoTone(
      new THREE.MeshPhongMaterial({
        color,
        map: opts.map ?? null,
        shininess: opts.shininess,
        specular: "#d8dee6",
        emissive: opts.emissive ?? "#000000",
        emissiveIntensity: opts.emissiveIntensity ?? 0,
        side: opts.side ?? THREE.FrontSide,
      })
    );
  } else {
    m = twoTone(
      new THREE.MeshLambertMaterial({
        color,
        map: opts.map ?? null,
        emissive: opts.emissive ?? "#000000",
        emissiveIntensity: opts.emissiveIntensity ?? 0,
        side: opts.side ?? THREE.FrontSide,
      })
    );
  }
  MAT_CACHE.set(key, m);
  return m;
}

const shadowAll = (root: THREE.Object3D, cast = true, receive = true) => {
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (m.isMesh) {
      m.castShadow = cast;
      m.receiveShadow = receive;
    }
  });
  return root;
};

export function buildPropObject(spec: PropSpec): THREE.Object3D {
  const root = new THREE.Group();
  const cMain = spec.color ?? "#d4b483";
  const cAcc = spec.accent ?? "#8a623c";
  const seed = spec.seed ?? 1;

  switch (spec.kind) {
    case "great_pyramid": {
      const mSandstone = toonMat("#dcc294", { map: stoneHD("stoneHD") });
      const mGold = toonMat("#f0c654", { shininess: 65 });
      const mDark = toonMat("#7c6244");
      // Stepped inner courses + main smooth pyramid + gleaming electrum cap
      const base = new THREE.Mesh(new THREE.BoxGeometry(22, 1.2, 22), mSandstone);
      base.position.y = 0.6;
      const body = new THREE.Mesh(new THREE.ConeGeometry(13.8, 12.2, 4), mSandstone);
      body.rotation.y = Math.PI / 4;
      body.position.y = 7.1;
      const cap = new THREE.Mesh(new THREE.ConeGeometry(2.6, 2.3, 4), mGold);
      cap.rotation.y = Math.PI / 4;
      cap.position.y = 12.1;
      // Stepped tomb entrance portal with limestone lintel & chevron blocks
      const gateFrame = new THREE.Mesh(new THREE.BoxGeometry(3.2, 2.8, 1.2), mSandstone);
      gateFrame.position.set(0, 1.8, 9.8);
      const gate = new THREE.Mesh(new THREE.BoxGeometry(1.7, 2.0, 1.4), mDark);
      gate.position.set(0, 1.4, 9.9);
      const lintel = new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.55, 1.5), mSandstone);
      lintel.position.set(0, 3.35, 9.85);
      const causeway = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.36, 4.5), mSandstone);
      causeway.position.set(0, 0.18, 11.4);
      root.add(base, body, cap, gateFrame, gate, lintel, causeway);
      // Scattered heavy masonry blocks being hauled cleanly beside portal
      for (let i = 0; i < 3; i++) {
        const b = new THREE.Mesh(new THREE.BoxGeometry(1.05, 0.78, 1.05), mSandstone);
        b.position.set(-2.4 + i * 2.4, 0.39, 12.2 + (i % 2) * 0.8);
        b.rotation.y = (i * 0.25) % 0.6;
        root.add(b);
      }
      break;
    }

    case "sphinx": {
      const mStone = toonMat("#d8b989", { map: stoneHD("tstoneHD") });
      const mGold = toonMat("#3d6a9c");
      const haunch = new THREE.Mesh(new THREE.BoxGeometry(3.4, 2.1, 6.2), mStone);
      haunch.position.set(0, 1.05, 0);
      for (const sx of [-1.1, 1.1]) {
        const paw = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.7, 3.2), mStone);
        paw.position.set(sx, 0.35, 3.6);
        root.add(paw);
      }
      const neck = new THREE.Mesh(new THREE.CylinderGeometry(1.0, 1.25, 2.2, 10), mStone);
      neck.position.set(0, 2.4, 2.1);
      const head = new THREE.Mesh(new THREE.SphereGeometry(1.05, 14, 12), mStone);
      head.position.set(0, 3.6, 2.2);
      const nemes = new THREE.Mesh(new THREE.CylinderGeometry(1.25, 1.65, 1.9, 6), mGold);
      nemes.position.set(0, 3.35, 1.95);
      root.add(haunch, neck, head, nemes);
      break;
    }

    case "obelisk": {
      const mGranite = toonMat(cMain, { map: stoneHD("wallHD") });
      const mGold = toonMat("#f2c84b", { shininess: 80 });
      const ped = new THREE.Mesh(new THREE.BoxGeometry(2.2, 1.2, 2.2), mGranite);
      ped.position.y = 0.6;
      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.85, 7.6, 4), mGranite);
      shaft.rotation.y = Math.PI / 4;
      shaft.position.y = 5.0;
      const tip = new THREE.Mesh(new THREE.ConeGeometry(0.55, 1.0, 4), mGold);
      tip.rotation.y = Math.PI / 4;
      tip.position.y = 9.3;
      root.add(ped, shaft, tip);
      break;
    }

    case "palace_column":
    case "roman_arch": {
      const mMarble = toonMat(cMain, { map: stoneHD("copeHD") });
      if (spec.kind === "palace_column") {
        const b = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.45, 1.5), mMarble);
        b.position.y = 0.22;
        const col = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.5, 5.2, 14), mMarble);
        col.position.y = 3.0;
        const cap = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.45, 1.4), mMarble);
        cap.position.y = 5.8;
        root.add(b, col, cap);
      } else {
        for (const sx of [-2.2, 2.2]) {
          const pier = new THREE.Mesh(new THREE.BoxGeometry(1.4, 4.4, 1.4), mMarble);
          pier.position.set(sx, 2.2, 0);
          root.add(pier);
        }
        const arch = new THREE.Mesh(new THREE.TorusGeometry(2.2, 0.68, 10, 20, Math.PI), mMarble);
        arch.position.set(0, 4.2, 0);
        const top = new THREE.Mesh(new THREE.BoxGeometry(6.2, 1.0, 1.5), mMarble);
        top.position.set(0, 6.4, 0);
        root.add(arch, top);
      }
      break;
    }

    case "aztec_pyramid": {
      const mStone = toonMat("#cbb89a", { map: stoneHD("stoneHD") });
      const mJade = toonMat("#32946d");
      for (let t = 0; t < 4; t++) {
        const w = 13 - t * 2.5;
        const tier = new THREE.Mesh(new THREE.BoxGeometry(w, 1.5, w), mStone);
        tier.position.y = 0.75 + t * 1.5;
        root.add(tier);
      }
      const stairs = new THREE.Mesh(new THREE.BoxGeometry(3.2, 6.4, 2.2), mStone);
      stairs.rotation.x = -0.45;
      stairs.position.set(0, 2.9, 4.3);
      const shrine = new THREE.Mesh(new THREE.BoxGeometry(3.6, 2.2, 3.6), mStone);
      shrine.position.y = 7.1;
      const trim = new THREE.Mesh(new THREE.BoxGeometry(3.9, 0.45, 3.9), mJade);
      trim.position.y = 8.2;
      root.add(stairs, shrine, trim);
      break;
    }

    case "lunar_lander": {
      const mGold = toonMat("#e6b235", { shininess: 75 });
      const mSilver = toonMat("#d8dee8", { shininess: 50 });
      const mDark = toonMat("#242934", { shininess: 25 });
      // Octagonal gold-foil descent stage
      const descent = new THREE.Mesh(new THREE.CylinderGeometry(1.75, 1.85, 1.35, 8), mGold);
      descent.position.y = 2.05;
      root.add(descent);
      // 4 articulated spider legs + round dish footpads
      for (let i = 0; i < 4; i++) {
        const a = (i / 4) * Math.PI * 2 + Math.PI / 4;
        const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 2.35, 8), mGold);
        leg.position.set(Math.cos(a) * 1.9, 1.15, Math.sin(a) * 1.9);
        leg.rotation.z = Math.cos(a) * 0.42;
        leg.rotation.x = -Math.sin(a) * 0.42;
        const pad = new THREE.Mesh(new THREE.CylinderGeometry(0.48, 0.56, 0.14, 14), mGold);
        pad.position.set(Math.cos(a) * 2.45, 0.08, Math.sin(a) * 2.45);
        root.add(leg, pad);
      }
      // Ascent cabin + windows + dish antenna + engine bell
      const cabin = new THREE.Mesh(new THREE.BoxGeometry(2.15, 1.55, 2.05), mSilver);
      cabin.position.y = 3.45;
      for (const sx of [-0.5, 0.5]) {
        const win = new THREE.Mesh(new THREE.BoxGeometry(0.45, 0.42, 0.14), mDark);
        win.position.set(sx, 3.65, 1.03);
        root.add(win);
      }
      const dish = new THREE.Mesh(new THREE.ConeGeometry(0.55, 0.25, 14), mSilver);
      dish.rotation.x = -0.8;
      dish.position.set(0.85, 4.45, 0.4);
      const bell = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.65, 0.9, 14), mDark);
      bell.position.y = 1.1;
      root.add(cabin, dish, bell);
      break;
    }

    case "planet_earth": {
      const mSea = toonMat("#2a68b8", { shininess: 35 });
      const mLand = toonMat("#489c4c");
      const mCloud = toonMat("#ffffff");
      const sphere = new THREE.Mesh(new THREE.SphereGeometry(3.2, 24, 18), mSea);
      root.add(sphere);
      for (let i = 0; i < 6; i++) {
        const cont = new THREE.Mesh(new THREE.SphereGeometry(1.1 + (i % 2) * 0.45, 10, 10), mLand);
        const th = i * 1.1;
        const ph = (i % 3 - 1) * 0.55;
        cont.position.set(Math.cos(th) * Math.cos(ph) * 2.45, Math.sin(ph) * 2.45, Math.sin(th) * Math.cos(ph) * 2.45);
        cont.scale.set(1.2, 0.5, 1.0);
        root.add(cont);
      }
      const ringC = new THREE.Mesh(new THREE.TorusGeometry(3.32, 0.08, 8, 28), mCloud);
      ringC.rotation.x = 1.1;
      root.add(ringC);
      break;
    }

    case "asteroid": {
      const mRock = toonMat("#4a423e");
      const mGlow = toonMat("#ff7a22", { emissive: "#ff4800", emissiveIntensity: 0.7 });
      const rock = new THREE.Mesh(new THREE.DodecahedronGeometry(1.35, 1), mRock);
      const shell = new THREE.Mesh(new THREE.ConeGeometry(1.75, 4.6, 12), mGlow);
      shell.rotation.x = Math.PI / 2;
      shell.position.z = -1.6;
      root.add(rock, shell);
      break;
    }

    case "tanker_truck": {
      const mCab = toonMat(cMain, { shininess: 30 });
      const mTire = toonMat("#24262b");
      const mChrome = toonMat("#cbd2dc", { shininess: 65 });
      const mGlass = toonMat("#cbe8f6", { transparent: true, opacity: 0.34, shininess: 90 });
      const mLiquid = toonMat("#3298db", { shininess: 50 });
      const mBaffle = toonMat("#6d7582");
      // Chassis frame
      const frame = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.35, 8.8), mBaffle);
      frame.position.set(0, 0.85, 0);
      root.add(frame);
      // Cab
      const hood = new THREE.Mesh(new THREE.BoxGeometry(2.1, 1.3, 1.8), mCab);
      hood.position.set(0, 1.65, 3.3);
      const cab = new THREE.Mesh(new THREE.BoxGeometry(2.2, 2.2, 1.9), mCab);
      cab.position.set(0, 2.1, 1.85);
      const wind = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.85, 0.14), toonMat("#5b74a8"));
      wind.position.set(0, 2.55, 2.8);
      root.add(hood, cab, wind);
      // 6 wheels
      for (const wz of [3.2, -1.6, -3.2]) {
        for (const wx of [-1.1, 1.1]) {
          const t = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.44, 16), mTire);
          t.rotation.z = Math.PI / 2;
          t.position.set(wx, 0.62, wz);
          const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.47, 12), mChrome);
          hub.rotation.z = Math.PI / 2;
          hub.position.set(wx, 0.62, wz);
          root.add(t, hub);
        }
      }
      // Liquid inside transparent cutaway tank + baffles (pivot-named for animation!)
      const liq = new THREE.Mesh(new THREE.CylinderGeometry(0.96, 0.96, 5.2, 18), mLiquid);
      liq.name = "slosh_liquid";
      liq.rotation.x = Math.PI / 2;
      liq.scale.set(0.92, 1, 0.56);
      liq.position.set(0, 1.85, -1.45);
      root.add(liq);

      for (const bz of [-0.1, -1.45, -2.8]) {
        const baf = new THREE.Mesh(new THREE.CylinderGeometry(1.02, 1.02, 0.08, 16), mBaffle);
        baf.rotation.x = Math.PI / 2;
        baf.position.set(0, 2.15, bz);
        root.add(baf);
      }
      const tank = new THREE.Mesh(new THREE.CylinderGeometry(1.12, 1.12, 5.4, 20), mGlass);
      tank.rotation.x = Math.PI / 2;
      tank.position.set(0, 2.15, -1.45);
      root.add(tank);
      break;
    }

    case "sedan_car": {
      const mCar = toonMat(cMain, { shininess: 40 });
      const mGlass = toonMat("#667aa6");
      const mTire = toonMat("#24262b");
      const mLight = toonMat("#ffe98a", { emissive: "#ffd54f", emissiveIntensity: 0.4 });
      const body = new THREE.Mesh(new THREE.BoxGeometry(2.05, 0.85, 4.4), mCar);
      body.position.y = 0.78;
      const top = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.75, 2.2), mCar);
      top.position.set(0, 1.52, -0.2);
      const glass = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.52, 1.8), mGlass);
      glass.position.set(0, 1.52, -0.2);
      root.add(body, top, glass);
      for (const wx of [-0.98, 0.98]) {
        for (const wz of [-1.35, 1.35]) {
          const w = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.32, 14), mTire);
          w.rotation.z = Math.PI / 2;
          w.position.set(wx, 0.42, wz);
          root.add(w);
        }
        const hl = new THREE.Mesh(new THREE.SphereGeometry(0.16, 8, 8), mLight);
        hl.position.set(wx * 0.68, 0.82, 2.22);
        root.add(hl);
      }
      break;
    }

    case "railroad_track":
    case "railroad_warped":
    case "railroad_white": {
      const warped = spec.kind === "railroad_warped";
      const white = spec.kind === "railroad_white";
      const mTie = toonMat("#6e492e", { map: beamHD() });
      const mRail = toonMat(white ? "#f5f4ee" : "#808892", { shininess: white ? 20 : 65 });
      const mBallast = toonMat("#8f8375", { map: cobbleHD() });
      const bed = new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.25, 48), mBallast);
      bed.position.y = 0.12;
      root.add(bed);
      const nTies = 36;
      for (let i = 0; i < nTies; i++) {
        const z = -23 + i * 1.32;
        const dx = warped ? Math.sin(z * 0.28) * 1.45 : 0;
        const tie = new THREE.Mesh(new THREE.BoxGeometry(2.65, 0.16, 0.3), mTie);
        tie.position.set(dx, 0.31, z);
        if (warped) tie.rotation.y = Math.cos(z * 0.28) * 0.34;
        root.add(tie);
      }
      for (const side of [-0.78, 0.78]) {
        const pts: THREE.Vector3[] = [];
        for (let i = 0; i <= 40; i++) {
          const z = -24 + (48 * i) / 40;
          const dx = warped ? Math.sin(z * 0.28) * 1.45 : 0;
          pts.push(new THREE.Vector3(dx + side, 0.46, z));
        }
        const curve = new THREE.CatmullRomCurve3(pts);
        const railGeo = new THREE.TubeGeometry(curve, 44, 0.08, 6, false);
        const rail = new THREE.Mesh(railGeo, mRail);
        root.add(rail);
      }
      break;
    }

    case "storage_tank": {
      const mIron = toonMat("#4e5662", { shininess: 40 });
      const mDark = toonMat("#2c313a");
      const mMol = toonMat("#54240c", { shininess: 65 });
      const shell = new THREE.Mesh(new THREE.CylinderGeometry(4.6, 4.6, 6.2, 22, 1, false, 0, Math.PI * 1.55), mIron);
      shell.position.y = 3.1;
      const top = new THREE.Mesh(new THREE.ConeGeometry(4.7, 1.4, 22), mDark);
      top.position.y = 6.9;
      // Torn steel plates splayed open + pouring dark amber molasses pool
      for (let i = 0; i < 4; i++) {
        const p = new THREE.Mesh(new THREE.BoxGeometry(1.3, 2.8, 0.16), mIron);
        p.position.set(2.4 + i * 0.4, 1.5 + (i % 2) * 0.7, 3.6 - i * 0.7);
        p.rotation.set(0.55, 0.4 * i, -0.35);
        root.add(p);
      }
      const pool = new THREE.Mesh(new THREE.CylinderGeometry(5.5, 6.2, 0.42, 20), mMol);
      pool.position.set(2.6, 0.21, 3.2);
      root.add(shell, top, pool);
      break;
    }

    case "molasses_wave": {
      const mMol = toonMat("#4c1e08", { shininess: 85 });
      const mFoam = toonMat("#8f4a1c", { shininess: 40 });
      const surge = new THREE.Mesh(new THREE.CylinderGeometry(2.6, 3.8, 12, 16, 1, false, 0, Math.PI), mMol);
      surge.rotation.z = Math.PI / 2;
      surge.position.y = 1.65;
      const curl = new THREE.Mesh(new THREE.TorusGeometry(2.6, 0.85, 10, 20, Math.PI), mFoam);
      curl.rotation.y = Math.PI / 2;
      curl.position.set(0, 3.2, 0.6);
      const apron = new THREE.Mesh(new THREE.BoxGeometry(12.5, 0.65, 11), mMol);
      apron.position.set(0, 0.32, 3.5);
      root.add(surge, curl, apron);
      break;
    }

    case "ichthyosaur_fossil": {
      const mSlab = toonMat("#7c7d82", { map: stoneHD("wallHD") });
      const mBone = toonMat("#efe6cf");
      const slab = new THREE.Mesh(new THREE.BoxGeometry(7.2, 3.8, 1.2), mSlab);
      slab.position.y = 1.9;
      slab.rotation.x = -0.2;
      root.add(slab);
      // Curved articulated vertebral column + ribs + elongated skull
      for (let i = 0; i < 16; i++) {
        const x = -2.4 + i * 0.32;
        const y = 1.95 + Math.sin(i * 0.32) * 0.38;
        const v = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.26, 0.35), mBone);
        v.position.set(x, y, 0.58);
        root.add(v);
        if (i >= 3 && i <= 11) {
          const rib = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.95, 0.25), mBone);
          rib.position.set(x, y - 0.15, 0.62);
          rib.rotation.z = 0.25;
          root.add(rib);
        }
      }
      const skull = new THREE.Mesh(new THREE.ConeGeometry(0.45, 1.7, 6), mBone);
      skull.rotation.z = -Math.PI / 2;
      skull.position.set(2.9, 2.05, 0.62);
      root.add(skull);
      break;
    }

    case "iron_helmet":
    case "horned_helmet": {
      const mSteel = toonMat("#8c95a2", { shininess: 70 });
      const mHorn = toonMat("#f4edd8", { shininess: 30 });
      const dome = new THREE.Mesh(new THREE.SphereGeometry(1.3, 18, 14, 0, Math.PI * 2, 0, Math.PI * 0.55), mSteel);
      dome.position.y = 1.2;
      const band = new THREE.Mesh(new THREE.CylinderGeometry(1.33, 1.33, 0.3, 18), mSteel);
      band.position.y = 1.2;
      const nasal = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.95, 0.25), mSteel);
      nasal.position.set(0, 0.85, 1.28);
      root.add(dome, band, nasal);
      if (spec.kind === "horned_helmet") {
        for (const sx of [-1, 1]) {
          const horn = new THREE.Mesh(new THREE.ConeGeometry(0.32, 1.9, 10), mHorn);
          horn.position.set(sx * 1.45, 2.05, 0);
          horn.rotation.z = -sx * 0.85;
          root.add(horn);
        }
      }
      break;
    }

    case "viking_longship": {
      const mOak = toonMat("#7c4e2e", { map: beamHD() });
      const mSail = toonMat("#d84338");
      const mStripe = toonMat("#f4efe2");
      const hull = new THREE.Mesh(new THREE.CylinderGeometry(1.3, 0.9, 9.5, 10), mOak);
      hull.rotation.x = Math.PI / 2;
      hull.scale.set(1.2, 1, 0.72);
      hull.position.y = 0.65;
      const prow = new THREE.Mesh(new THREE.BoxGeometry(0.32, 2.6, 0.85), mOak);
      prow.position.set(0, 1.85, 4.9);
      prow.rotation.x = 0.35;
      const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.18, 6.2, 8), mOak);
      mast.position.y = 3.6;
      const sail = new THREE.Mesh(new THREE.BoxGeometry(3.8, 3.2, 0.12), mSail);
      sail.position.set(0, 4.0, 0.25);
      const stripe = new THREE.Mesh(new THREE.BoxGeometry(1.2, 3.22, 0.14), mStripe);
      stripe.position.set(0, 4.0, 0.26);
      root.add(hull, prow, mast, sail, stripe);
      for (const sx of [-1.45, 1.45]) {
        for (let k = -2; k <= 2; k++) {
          const shield = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.45, 0.08, 12), k % 2 === 0 ? mSail : mStripe);
          shield.rotation.z = Math.PI / 2;
          shield.position.set(sx, 1.15, k * 1.15);
          root.add(shield);
        }
      }
      break;
    }

    case "antikythera_gear": {
      const mBronze = toonMat("#b88c4a", { shininess: 60 });
      const mPatina = toonMat("#4e8476");
      const disc = new THREE.Mesh(new THREE.CylinderGeometry(2.1, 2.1, 0.25, 24), mBronze);
      disc.rotation.x = Math.PI / 2;
      root.add(disc);
      for (let i = 0; i < 18; i++) {
        const a = (i / 18) * Math.PI * 2;
        const tooth = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.38, 0.26), mPatina);
        tooth.position.set(Math.cos(a) * 2.2, Math.sin(a) * 2.2, 0);
        tooth.rotation.z = a;
        root.add(tooth);
      }
      const inner = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 0.95, 0.34, 16), mPatina);
      inner.rotation.x = Math.PI / 2;
      root.add(inner);
      break;
    }

    case "sewer_tunnel": {
      const mBrick = toonMat("#8a4b38", { map: facadeHD("sewerBrick", 8, 6, { wall: "#8a4b38", shutter: "#5c2e22", brick: true }) });
      const mWalk = toonMat("#9d9282", { map: stoneHD("wallHD") });
      const mWater = toonMat("#28788c", { shininess: 60 });
      const vault = new THREE.Mesh(new THREE.CylinderGeometry(5.6, 5.6, 26, 20, 1, true, 0, Math.PI), mBrick);
      vault.rotation.z = Math.PI / 2;
      vault.rotation.y = Math.PI / 2;
      vault.material = toonMat("#8a4b38", { side: THREE.BackSide });
      vault.position.y = 2.0;
      const water = new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.4, 26), mWater);
      water.position.y = 0.2;
      for (const sx of [-3.4, 3.4]) {
        const path = new THREE.Mesh(new THREE.BoxGeometry(2.8, 1.35, 26), mWalk);
        path.position.set(sx, 0.68, 0);
        root.add(path);
      }
      root.add(vault, water);
      break;
    }

    case "chinampa_plot": {
      const mEarth = toonMat("#6f4b32");
      const mGrass = toonMat("#649e38", { map: grassHD() });
      const mCrop = toonMat("#7ab842");
      const mMaize = toonMat("#e6bd44");
      const bed = new THREE.Mesh(new THREE.BoxGeometry(6.5, 0.75, 9.0), mEarth);
      bed.position.y = 0.25;
      const top = new THREE.Mesh(new THREE.BoxGeometry(6.6, 0.22, 9.1), mGrass);
      top.position.y = 0.65;
      root.add(bed, top);
      for (let x = -2.2; x <= 2.2; x += 1.45) {
        for (let z = -3.4; z <= 3.4; z += 1.7) {
          const stalk = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.14, 1.65, 7), mCrop);
          stalk.position.set(x, 1.5, z);
          const cob = new THREE.Mesh(new THREE.SphereGeometry(0.22, 8, 8), mMaize);
          cob.position.set(x + 0.12, 1.7, z);
          root.add(stalk, cob);
        }
      }
      break;
    }

    case "lone_tree":
    case "pine_tree":
    case "fallen_tree":
    case "palm_tree": {
      const mTrunk = toonMat("#6f492e", { map: beamHD() });
      if (spec.kind === "pine_tree" || spec.kind === "fallen_tree") {
        const mPine = toonMat("#2f6840");
        const grp = new THREE.Group();
        const tr = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.36, 3.0, 8), mTrunk);
        tr.position.y = 1.5;
        grp.add(tr);
        for (let k = 0; k < 3; k++) {
          const cone = new THREE.Mesh(new THREE.ConeGeometry(1.55 - k * 0.35, 2.2, 9), mPine);
          cone.position.y = 2.6 + k * 1.25;
          grp.add(cone);
        }
        if (spec.kind === "fallen_tree") {
          grp.rotation.z = Math.PI / 2 - 0.1;
          grp.position.y = 0.45;
        }
        root.add(grp);
      } else if (spec.kind === "palm_tree") {
        const mLeaf = toonMat("#4e8e38");
        const tr = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.3, 4.6, 8), mTrunk);
        tr.position.y = 2.3;
        tr.rotation.z = 0.08 * (seed % 2 ? 1 : -1);
        root.add(tr);
        for (let k = 0; k < 6; k++) {
          const frond = new THREE.Mesh(new THREE.ConeGeometry(0.45, 2.3, 5), mLeaf);
          const a = (k / 6) * Math.PI * 2;
          frond.position.set(Math.cos(a) * 0.9, 4.45, Math.sin(a) * 0.9);
          frond.rotation.z = -Math.cos(a) * 1.15;
          frond.rotation.x = Math.sin(a) * 1.15;
          root.add(frond);
        }
      } else {
        const mCanopy = toonMat("#58963a", { map: grassHD() });
        const tr = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.48, 3.4, 9), mTrunk);
        tr.position.y = 1.7;
        root.add(tr);
        const offsets: [number, number, number, number][] = [
          [0, 4.2, 0, 1.65],
          [-1.0, 3.6, 0.4, 1.2],
          [1.05, 3.7, -0.35, 1.25],
          [0.2, 4.9, 0.3, 1.15],
        ];
        for (const [ox, oy, oz, rad] of offsets) {
          const b = new THREE.Mesh(new THREE.SphereGeometry(rad, 12, 10), mCanopy);
          b.position.set(ox, oy, oz);
          root.add(b);
        }
      }
      break;
    }

    case "brick_house": {
      const mWall = toonMat(cMain, { map: facadeHD(`house_${seed}`, 5.5, 5.2, { wall: cMain, shutter: cAcc, door: true, brick: seed % 2 === 0 }) });
      const mRoof = toonMat(cAcc, { map: roofHD(cAcc, seed % 3 === 0) });
      const body = new THREE.Mesh(new THREE.BoxGeometry(5.5, 5.2, 4.8), mWall);
      body.position.y = 2.6;
      const roof = new THREE.Mesh(new THREE.ConeGeometry(4.4, 2.6, 4), mRoof);
      roof.rotation.y = Math.PI / 4;
      roof.position.y = 6.5;
      root.add(body, roof);
      break;
    }

    case "hourglass": {
      const mWood = toonMat("#6d4628", { map: beamHD() });
      const mGlass = toonMat("#dcf2ff", { transparent: true, opacity: 0.36, shininess: 90 });
      const mSand = toonMat("#ecc572");
      for (const py of [0.2, 4.2]) {
        const cap = new THREE.Mesh(new THREE.CylinderGeometry(1.45, 1.45, 0.35, 16), mWood);
        cap.position.y = py;
        root.add(cap);
      }
      for (let i = 0; i < 4; i++) {
        const a = (i / 4) * Math.PI * 2;
        const post = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 3.8, 8), mWood);
        post.position.set(Math.cos(a) * 1.15, 2.2, Math.sin(a) * 1.15);
        root.add(post);
      }
      const coneTop = new THREE.Mesh(new THREE.ConeGeometry(1.05, 1.8, 16), mGlass);
      coneTop.rotation.x = Math.PI;
      coneTop.position.y = 3.1;
      const coneBot = new THREE.Mesh(new THREE.ConeGeometry(1.05, 1.8, 16), mGlass);
      coneBot.position.y = 1.3;
      const sandPile = new THREE.Mesh(new THREE.ConeGeometry(0.82, 0.95, 14), mSand);
      sandPile.position.y = 0.85;
      root.add(coneTop, coneBot, sandPile);
      break;
    }

    case "scale_justice": {
      const mBrass = toonMat("#cfa346", { shininess: 70 });
      const base = new THREE.Mesh(new THREE.CylinderGeometry(0.9, 1.1, 0.35, 16), mBrass);
      base.position.y = 0.18;
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.14, 3.6, 10), mBrass);
      pole.position.y = 2.0;
      const beam = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.14, 0.16), mBrass);
      beam.position.y = 3.6;
      beam.name = "balance_beam";
      for (const sx of [-1.5, 1.5]) {
        const pan = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.45, 0.2, 14), mBrass);
        pan.position.set(sx, 2.4, 0);
        root.add(pan);
      }
      root.add(base, pole, beam);
      break;
    }

    case "vault_safe":
    case "factory": {
      const mSteel = toonMat(spec.kind === "vault_safe" ? "#4e5968" : "#8c4a38", { shininess: 40 });
      const body = new THREE.Mesh(new THREE.BoxGeometry(4.2, 4.4, 3.8), mSteel);
      body.position.y = 2.2;
      root.add(body);
      if (spec.kind === "vault_safe") {
        const wheel = new THREE.Mesh(new THREE.TorusGeometry(0.85, 0.14, 8, 18), toonMat("#d8b44e", { shininess: 80 }));
        wheel.position.set(0, 2.2, 1.98);
        root.add(wheel);
      } else {
        for (const sx of [-1.2, 1.2]) {
          const stack = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.55, 4.2, 12), toonMat("#545b66"));
          stack.position.set(sx, 6.2, -0.6);
          root.add(stack);
        }
      }
      break;
    }

    case "cannon":
    case "microscope": {
      const mMetal = toonMat(spec.kind === "cannon" ? "#353a42" : "#b89648", { shininess: 60 });
      const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.42, 2.6, 12), mMetal);
      barrel.rotation.x = spec.kind === "cannon" ? -1.15 : -0.45;
      barrel.position.set(0, 1.5, 0.3);
      const base = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.65, 1.8), toonMat("#6b4428"));
      base.position.y = 0.35;
      root.add(barrel, base);
      break;
    }

    case "senate_dais": {
      const mMarble = toonMat("#f2eadb", { map: stoneHD("copeHD") });
      const mGold = toonMat("#e2b846", { shininess: 75 });
      const mRed = toonMat("#a62928");
      const step1 = new THREE.Mesh(new THREE.BoxGeometry(8.6, 0.6, 5.2), mMarble);
      step1.position.y = 0.3;
      const step2 = new THREE.Mesh(new THREE.BoxGeometry(6.4, 0.6, 3.8), mMarble);
      step2.position.set(0, 0.9, -0.4);
      const throne = new THREE.Mesh(new THREE.BoxGeometry(1.5, 2.2, 1.2), mGold);
      throne.position.set(0, 2.2, -1.0);
      const cushion = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.35, 1.1), mRed);
      cushion.position.set(0, 1.9, -0.8);
      const bannerPole = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 5.5, 10), mGold);
      bannerPole.position.set(-2.6, 2.9, -1.5);
      const banner = new THREE.Mesh(new THREE.BoxGeometry(1.3, 2.0, 0.08), mRed);
      banner.position.set(-2.6, 4.4, -1.5);
      root.add(step1, step2, throne, cushion, bannerPole, banner);
      break;
    }

    case "crown_laurel": {
      const mGold = toonMat("#f2c846", { shininess: 85 });
      const ring = new THREE.Mesh(new THREE.TorusGeometry(1.15, 0.22, 10, 24), mGold);
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 1.8;
      root.add(ring);
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * Math.PI * 2;
        const sp = new THREE.Mesh(new THREE.ConeGeometry(0.24, 0.85, 6), mGold);
        sp.position.set(Math.cos(a) * 1.12, 2.25, Math.sin(a) * 1.12);
        root.add(sp);
      }
      break;
    }

    case "spectral_apparition": {
      const mGhost = new THREE.MeshBasicMaterial({ color: "#8ee6ff", transparent: true, opacity: 0.72, depthWrite: false });
      const gBody = new THREE.Group();
      gBody.name = "spectral_body";
      const robe = new THREE.Mesh(new THREE.ConeGeometry(0.95, 2.6, 12), mGhost);
      robe.position.y = 1.6;
      const head = new THREE.Mesh(new THREE.SphereGeometry(0.55, 12, 12), mGhost);
      head.position.y = 3.1;
      const halo = new THREE.Mesh(new THREE.TorusGeometry(0.9, 0.08, 8, 22), mGhost);
      halo.position.y = 2.6;
      gBody.add(robe, head, halo);
      root.add(gBody);
      break;
    }

    case "witch_tribunal_bench": {
      const mOak = toonMat("#4e3422", { map: planksHD() });
      const mStone = toonMat("#7c7770", { map: stoneHD("wallHD") });
      const bench = new THREE.Mesh(new THREE.BoxGeometry(5.6, 2.2, 2.0), mOak);
      bench.position.set(0, 1.1, -0.5);
      const desk = new THREE.Mesh(new THREE.BoxGeometry(6.0, 0.25, 2.3), mOak);
      desk.position.set(0, 2.25, -0.5);
      // Heavy pressing boulder stack beside the bench
      const slab = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.7, 1.2), mStone);
      slab.position.set(3.8, 0.35, 0.4);
      const slab2 = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.65, 1.0), mStone);
      slab2.position.set(3.8, 1.0, 0.4);
      root.add(bench, desk, slab, slab2);
      break;
    }

    case "gallows_frame": {
      const mWood = toonMat("#463020", { map: planksHD() });
      const base = new THREE.Mesh(new THREE.BoxGeometry(5.4, 0.55, 3.2), mWood);
      base.position.y = 0.28;
      const postL = new THREE.Mesh(new THREE.BoxGeometry(0.32, 4.8, 0.32), mWood);
      postL.position.set(-2.1, 2.6, 0);
      const postR = new THREE.Mesh(new THREE.BoxGeometry(0.32, 4.8, 0.32), mWood);
      postR.position.set(2.1, 2.6, 0);
      const beam = new THREE.Mesh(new THREE.BoxGeometry(5.2, 0.34, 0.36), mWood);
      beam.position.set(0, 5.0, 0);
      root.add(base, postL, postR, beam);
      break;
    }

    case "rubber_tree": {
      const mBark = toonMat("#6b4a30");
      const mSap = toonMat("#f0e6c8");
      const mLeaf = toonMat("#2c6e2f");
      const mBucket = toonMat("#7c848c");
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.62, 5.2, 10), mBark);
      trunk.position.y = 2.6;
      const tap = new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.07, 6, 14, Math.PI), mSap);
      tap.position.set(0, 1.7, 0.12);
      tap.rotation.set(0.35, 0, 0.3);
      const bucket = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.22, 0.48, 10), mBucket);
      bucket.position.set(0.55, 1.1, 0.32);
      const crown = new THREE.Mesh(new THREE.SphereGeometry(2.3, 12, 10), mLeaf);
      crown.scale.set(1.25, 0.85, 1.15);
      crown.position.y = 5.8;
      root.add(trunk, tap, bucket, crown);
      break;
    }

    case "plantation_mill": {
      const mWall = toonMat("#e4d6b8", { map: stoneHD("wallHD") });
      const mRoof = toonMat("#a64532");
      const body = new THREE.Mesh(new THREE.BoxGeometry(6.8, 3.6, 4.6), mWall);
      body.position.y = 1.8;
      const roof = new THREE.Mesh(new THREE.ConeGeometry(5.2, 2.2, 4), mRoof);
      roof.rotation.y = Math.PI / 4;
      roof.position.y = 4.7;
      const wheel = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, 0.5, 14), toonMat("#664128"));
      wheel.rotation.z = Math.PI / 2;
      wheel.position.set(3.7, 1.5, 0);
      root.add(body, roof, wheel);
      break;
    }

    case "royal_throne": {
      const mGold = toonMat("#d8ad42", { shininess: 70 });
      const mVelvet = toonMat("#8f1e28");
      const dais = new THREE.Mesh(new THREE.BoxGeometry(4.4, 0.5, 3.6), toonMat("#d8d0c0"));
      dais.position.y = 0.25;
      const back = new THREE.Mesh(new THREE.BoxGeometry(1.8, 3.6, 0.4), mGold);
      back.position.set(0, 2.3, -0.6);
      const seat = new THREE.Mesh(new THREE.BoxGeometry(1.8, 1.1, 1.4), mVelvet);
      seat.position.set(0, 1.05, 0);
      root.add(dais, back, seat);
      break;
    }

    case "ww2_bomber": {
      const mAlum = toonMat("#cfd6df", { shininess: 70 });
      const mDark = toonMat("#2c323b");
      const fuselage = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.42, 7.6, 12), mAlum);
      fuselage.rotation.x = Math.PI / 2;
      const wing = new THREE.Mesh(new THREE.BoxGeometry(10.8, 0.18, 1.45), mAlum);
      wing.position.set(0, 0.1, 0.2);
      const tail = new THREE.Mesh(new THREE.BoxGeometry(0.18, 1.6, 1.2), mAlum);
      tail.position.set(0, 0.9, -3.2);
      const hStab = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.14, 0.8), mAlum);
      hStab.position.set(0, 0.2, -3.2);
      const propG = new THREE.Group();
      propG.name = "propeller";
      for (const px of [-2.4, 2.4]) {
        const nac = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 1.1, 8), mDark);
        nac.rotation.x = Math.PI / 2;
        nac.position.set(px, 0.0, 0.8);
        const blade = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.12, 0.06), mDark);
        blade.position.set(px, 0.0, 1.4);
        propG.add(nac, blade);
      }
      root.add(fuselage, wing, tail, hStab, propG);
      break;
    }

    case "mushroom_cloud": {
      const mCore = toonMat("#ff6422", { emissive: "#ff4400", emissiveIntensity: 0.75 });
      const mSmoke = toonMat("#dfd6cc");
      const mRing = toonMat("#f4e8d8");
      const gCloud = new THREE.Group();
      gCloud.name = "mushroom_cap";
      const stem = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.85, 7.5, 14), mCore);
      stem.position.y = 3.75;
      const cap1 = new THREE.Mesh(new THREE.SphereGeometry(4.2, 16, 12), mCore);
      cap1.scale.set(1.35, 0.65, 1.35);
      cap1.position.y = 8.4;
      const cap2 = new THREE.Mesh(new THREE.SphereGeometry(3.6, 14, 10), mSmoke);
      cap2.scale.set(1.4, 0.6, 1.4);
      cap2.position.y = 9.6;
      const collar = new THREE.Mesh(new THREE.TorusGeometry(2.6, 0.45, 8, 22), mSmoke);
      collar.rotation.x = Math.PI / 2;
      collar.position.y = 5.4;
      gCloud.add(stem, cap1, cap2, collar);
      const ring = new THREE.Mesh(new THREE.TorusGeometry(4.2, 0.35, 8, 28), mRing);
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 0.45;
      ring.name = "shockwave_ring";
      root.add(gCloud, ring);
      break;
    }

    case "japanese_city_block": {
      const ruined = Boolean(spec.variant && spec.variant >= 2);
      const mWall = toonMat(ruined ? "#453e38" : "#d9cbb2", { map: stoneHD("wallHD") });
      const mRoof = toonMat(ruined ? "#2c2826" : "#3a4b5c");
      const mRed = toonMat("#b8352a");
      for (const [bx, bz, bw, bh] of [[-2.6, 0, 2.4, ruined ? 1.3 : 2.8], [0, -0.6, 2.8, ruined ? 1.5 : 3.4], [2.7, 0.2, 2.3, ruined ? 1.1 : 2.5]]) {
        const b = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, 2.2), mWall);
        b.position.set(bx, bh / 2, bz);
        root.add(b);
        if (!ruined) {
          const rf = new THREE.Mesh(new THREE.ConeGeometry(bw * 0.85, 1.1, 4), mRoof);
          rf.rotation.y = Math.PI / 4;
          rf.position.set(bx, bh + 0.5, bz);
          root.add(rf);
        }
      }
      // Torii gate in foreground
      for (const tx of [-1.2, 1.2]) {
        const p = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.2, 3.3, 8), ruined ? mWall : mRed);
        p.position.set(tx, 1.65, 2.2);
        root.add(p);
      }
      const lintel = new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.3, 0.36), ruined ? mWall : mRed);
      lintel.position.set(0, 3.25, 2.2);
      root.add(lintel);
      break;
    }

    case "titanic_ship": {
      const mHull = toonMat("#1d222b");
      const mWhite = toonMat("#f4f2eb");
      const mFunnel = toonMat("#d8943a");
      const mTip = toonMat("#1a1c22");
      const hull = new THREE.Mesh(new THREE.BoxGeometry(18.5, 2.8, 4.4), mHull);
      hull.position.y = 1.4;
      const superStr = new THREE.Mesh(new THREE.BoxGeometry(13.5, 1.6, 3.4), mWhite);
      superStr.position.set(-0.5, 3.5, 0);
      const bow = new THREE.Mesh(new THREE.ConeGeometry(2.3, 4.8, 4), mHull);
      bow.rotation.z = -Math.PI / 2;
      bow.rotation.x = Math.PI / 4;
      bow.position.set(11.4, 1.45, 0);
      root.add(hull, superStr, bow);
      for (let i = 0; i < 4; i++) {
        const fx = -4.5 + i * 2.8;
        const f = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.62, 2.6, 12), mFunnel);
        f.position.set(fx, 5.4, 0);
        f.rotation.z = -0.14;
        const top = new THREE.Mesh(new THREE.CylinderGeometry(0.56, 0.56, 0.55, 12), mTip);
        top.position.set(fx + 0.16, 6.65, 0);
        top.rotation.z = -0.14;
        root.add(f, top);
      }
      break;
    }

    case "iceberg": {
      const mIce = toonMat("#d8eefc", { shininess: 65 });
      const mDeep = toonMat("#8ac4ea", { shininess: 50 });
      const peak1 = new THREE.Mesh(new THREE.ConeGeometry(4.4, 8.6, 6), mIce);
      peak1.position.set(0, 3.8, 0);
      const peak2 = new THREE.Mesh(new THREE.ConeGeometry(3.4, 6.2, 5), mDeep);
      peak2.position.set(-2.4, 2.5, 1.1);
      const peak3 = new THREE.Mesh(new THREE.ConeGeometry(2.8, 4.8, 5), mIce);
      peak3.position.set(2.2, 2.0, -0.8);
      root.add(peak1, peak2, peak3);
      break;
    }

    case "lifeboat": {
      const mWood = toonMat("#e8dfc8", { map: planksHD() });
      const mTrim = toonMat("#9e4a2b");
      const boat = new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.9, 1.6), mWood);
      boat.position.y = 0.45;
      const rim = new THREE.Mesh(new THREE.BoxGeometry(4.0, 0.2, 1.75), mTrim);
      rim.position.y = 0.9;
      root.add(boat, rim);
      break;
    }

    case "spanish_galleon":
    case "warship_on_rollers": {
      const mWood = toonMat("#6f4526", { map: planksHD() });
      const mSail = toonMat(spec.kind === "warship_on_rollers" ? "#e8dcc4" : "#f4f1ea");
      const mCross = toonMat("#c9342c");
      const hull = new THREE.Mesh(new THREE.BoxGeometry(7.2, 1.8, 2.8), mWood);
      hull.position.y = 1.2;
      const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.18, 6.4, 8), mWood);
      mast.position.set(0, 4.4, 0);
      const sail = new THREE.Mesh(new THREE.BoxGeometry(0.18, 3.6, 3.2), mSail);
      sail.position.set(0.15, 4.5, 0);
      root.add(hull, mast, sail);
      if (spec.kind === "spanish_galleon") {
        const c1 = new THREE.Mesh(new THREE.BoxGeometry(0.22, 1.6, 0.32), mCross);
        c1.position.set(0.18, 4.5, 0);
        const c2 = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.32, 1.2), mCross);
        c2.position.set(0.18, 4.8, 0);
        root.add(c1, c2);
      } else {
        for (const lx of [-2.4, 0, 2.4]) {
          const log = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 3.8, 10), toonMat("#8a5e3b"));
          log.rotation.x = Math.PI / 2;
          log.position.set(lx, 0.32, 0);
          root.add(log);
        }
      }
      break;
    }

    case "siege_cannon": {
      const mBronze = toonMat("#b8883c", { shininess: 75 });
      const mWood = toonMat("#5b3a22", { map: planksHD() });
      const carriage = new THREE.Mesh(new THREE.BoxGeometry(4.4, 0.9, 2.2), mWood);
      carriage.position.y = 0.65;
      const barrelG = new THREE.Group();
      barrelG.name = "cannon_barrel";
      const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.72, 4.8, 14), mBronze);
      barrel.rotation.z = -1.42;
      barrel.position.set(0.2, 1.55, 0);
      barrelG.add(barrel);
      for (const wz of [-1.2, 1.2]) {
        for (const wx of [-1.4, 1.4]) {
          const w = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.55, 0.25, 12), mWood);
          w.rotation.x = Math.PI / 2;
          w.position.set(wx, 0.55, wz);
          root.add(w);
        }
      }
      root.add(carriage, barrelG);
      break;
    }

    case "theodosian_wall": {
      const breached = Boolean(spec.variant && spec.variant >= 2);
      const mWall = toonMat("#c4ae8c", { map: stoneHD("wallHD") });
      const mBand = toonMat("#9c4d3e");
      if (!breached) {
        const wall = new THREE.Mesh(new THREE.BoxGeometry(16, 8.2, 3.2), mWall);
        wall.position.y = 4.1;
        root.add(wall);
      } else {
        const leftW = new THREE.Mesh(new THREE.BoxGeometry(5.8, 8.2, 3.2), mWall);
        leftW.position.set(-5.1, 4.1, 0);
        const rightW = new THREE.Mesh(new THREE.BoxGeometry(5.8, 8.2, 3.2), mWall);
        rightW.position.set(5.1, 4.1, 0);
        const rubble = new THREE.Mesh(new THREE.DodecahedronGeometry(2.2, 0), mWall);
        rubble.scale.set(1.6, 0.7, 1.2);
        rubble.position.set(0, 1.0, 0.5);
        root.add(leftW, rightW, rubble);
      }
      for (const tx of [-6.8, 6.8]) {
        const tower = new THREE.Mesh(new THREE.CylinderGeometry(1.75, 1.9, 10.6, 8), mWall);
        tower.position.set(tx, 5.3, 0.6);
        const cap = new THREE.Mesh(new THREE.ConeGeometry(2.0, 2.2, 8), mBand);
        cap.position.set(tx, 11.7, 0.6);
        root.add(tower, cap);
      }
      break;
    }

    case "guillotine": {
      const mWood = toonMat("#4e3322", { map: planksHD() });
      const mSteel = toonMat("#cfd6df", { shininess: 90 });
      const base = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.65, 3.0), mWood);
      base.position.y = 0.32;
      const pL = new THREE.Mesh(new THREE.BoxGeometry(0.28, 6.2, 0.28), mWood);
      pL.position.set(-0.95, 3.4, 0);
      const pR = new THREE.Mesh(new THREE.BoxGeometry(0.28, 6.2, 0.28), mWood);
      pR.position.set(0.95, 3.4, 0);
      const top = new THREE.Mesh(new THREE.BoxGeometry(2.5, 0.35, 0.35), mWood);
      top.position.set(0, 6.55, 0);
      const blade = new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.15, 0.08), mSteel);
      blade.position.set(0, 5.1, 0);
      blade.rotation.z = -0.22;
      blade.name = "guillotine_blade";
      root.add(base, pL, pR, top, blade);
      break;
    }

    case "bastille_fortress": {
      const mStone = toonMat("#8f867a", { map: stoneHD("wallHD") });
      const body = new THREE.Mesh(new THREE.BoxGeometry(10.5, 7.2, 4.5), mStone);
      body.position.y = 3.6;
      root.add(body);
      for (const tx of [-5.2, -1.7, 1.7, 5.2]) {
        const tw = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.5, 8.6, 10), mStone);
        tw.position.set(tx, 4.3, 1.6);
        root.add(tw);
      }
      const gate = new THREE.Mesh(new THREE.BoxGeometry(2.6, 3.2, 0.6), toonMat("#3d2c20"));
      gate.position.set(0, 1.6, 2.3);
      root.add(gate);
      break;
    }

    default: {
      // Generic stylized timber crate / stone pedestal / barrel / pillar
      const mObj = toonMat(cMain, { map: spec.kind === "barrel" ? planksHD() : stoneHD("wallHD") });
      const geo = spec.kind === "barrel" || spec.kind === "pillar" ? new THREE.CylinderGeometry(0.65, 0.65, 1.4, 12) : new THREE.BoxGeometry(1.2, 1.2, 1.2);
      const mesh = new THREE.Mesh(geo, mObj);
      mesh.position.y = 0.7;
      root.add(mesh);
      break;
    }
  }

  root.position.set(...spec.pos);
  if (spec.rot) root.rotation.set(...spec.rot);
  if (typeof spec.scale === "number") root.scale.setScalar(spec.scale);
  else if (Array.isArray(spec.scale)) root.scale.set(...spec.scale);

  return shadowAll(root);
}

export function animatePropObject(obj: THREE.Object3D, spec: PropSpec, frame: number) {
  const tSec = frame / 30;
  // Reset/apply keyframed pos/rot/scale if defined
  if (spec.keys && spec.keys.length > 0) {
    let idx = 0;
    while (idx < spec.keys.length - 1 && frame >= spec.keys[idx + 1].f) idx++;
    const a = spec.keys[idx];
    const b = spec.keys[idx + 1];
    if (b && b.f > a.f) {
      const u = smoother(clamp01((frame - a.f) / (b.f - a.f)));
      if (a.pos && b.pos) {
        obj.position.set(
          a.pos[0] + (b.pos[0] - a.pos[0]) * u,
          a.pos[1] + (b.pos[1] - a.pos[1]) * u,
          a.pos[2] + (b.pos[2] - a.pos[2]) * u
        );
      }
      if (a.rot && b.rot) {
        obj.rotation.set(
          a.rot[0] + (b.rot[0] - a.rot[0]) * u,
          a.rot[1] + (b.rot[1] - a.rot[1]) * u,
          a.rot[2] + (b.rot[2] - a.rot[2]) * u
        );
      }
    } else {
      if (a.pos) obj.position.set(...a.pos);
      if (a.rot) obj.rotation.set(...a.rot);
    }
  }

  if (spec.spin) {
    obj.rotation.x += spec.spin[0] * (1 / 30);
    obj.rotation.y += spec.spin[1] * (1 / 30);
    obj.rotation.z += spec.spin[2] * (1 / 30);
    // Keep absolute frame-deterministic spin!
    obj.rotation.set(
      (spec.rot?.[0] ?? 0) + spec.spin[0] * tSec,
      (spec.rot?.[1] ?? 0) + spec.spin[1] * tSec,
      (spec.rot?.[2] ?? 0) + spec.spin[2] * tSec
    );
  }
  if (spec.bob) {
    const [amp, hz] = spec.bob;
    obj.position.y = spec.pos[1] + Math.sin(tSec * hz * Math.PI * 2) * amp;
  }
  if (spec.swing) {
    const [axis, amp, hz] = spec.swing;
    const val = Math.sin(tSec * hz * Math.PI * 2) * amp;
    if (axis === 0) obj.rotation.x = (spec.rot?.[0] ?? 0) + val;
    else if (axis === 1) obj.rotation.y = (spec.rot?.[1] ?? 0) + val;
    else obj.rotation.z = (spec.rot?.[2] ?? 0) + val;
  }

  // Animated tanker sloshing liquid & dynamic historical prop animations
  const slosh = obj.getObjectByName("slosh_liquid");
  if (slosh) {
    slosh.rotation.z = Math.sin(tSec * 4.5) * 0.22;
    slosh.position.x = Math.sin(tSec * 4.5) * 0.18;
  }

  const blade = obj.getObjectByName("guillotine_blade");
  if (blade) {
    const cyc = (tSec * 0.6) % 1;
    blade.position.y = cyc < 0.72 ? 5.2 - cyc * 0.3 : 5.2 - 3.6 * Math.sin(((cyc - 0.72) / 0.28) * Math.PI);
  }

  const mCap = obj.getObjectByName("mushroom_cap");
  const sRing = obj.getObjectByName("shockwave_ring");
  if (mCap) {
    const g = 0.65 + 0.55 * clamp01((tSec % 3.5) / 2.6);
    mCap.scale.set(g, g * 1.05, g);
  }
  if (sRing) {
    const u = (tSec % 3.5) / 3.5;
    sRing.scale.setScalar(0.8 + u * 2.4);
  }

  const propSpin = obj.getObjectByName("propeller");
  if (propSpin) propSpin.rotation.z = tSec * 24.0;

  const cannonBarrel = obj.getObjectByName("cannon_barrel");
  if (cannonBarrel) {
    const kick = Math.max(0, Math.sin(tSec * 2.8));
    cannonBarrel.position.x = -0.35 * Math.pow(kick, 6);
  }

  const ghost = obj.getObjectByName("spectral_body");
  if (ghost) {
    ghost.position.y = Math.sin(tSec * 2.6) * 0.32;
    ghost.rotation.y = Math.sin(tSec * 1.4) * 0.28;
  }

  const beam = obj.getObjectByName("balance_beam");
  if (beam) beam.rotation.z = Math.sin(tSec * 2.0) * 0.22;
}
