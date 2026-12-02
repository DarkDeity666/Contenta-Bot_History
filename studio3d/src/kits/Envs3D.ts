import * as THREE from "three";
import { EnvKind } from "../engine/story";
import { grassHD, stoneHD, cobbleHD, planksHD } from "../engine/paint";
import { toonMat } from "./Props3D";

export function buildBaseEnvironment(env: EnvKind): THREE.Group {
  const g = new THREE.Group();

  const addGround = (color: string, tex?: THREE.Texture, size = 340, y = 0) => {
    const mat = toonMat(color, { map: tex });
    const geo = new THREE.PlaneGeometry(size, size);
    geo.rotateX(-Math.PI / 2);
    const m = new THREE.Mesh(geo, mat);
    m.position.y = y;
    m.receiveShadow = true;
    g.add(m);
  };

  switch (env) {
    case "giza": {
      addGround("#e2c086", stoneHD("sand", ["#e8cb96", "#dfbe83", "#ebd1a2"], "#caa66b"));
      // Rolling desert dunes
      const mDune = toonMat("#dab576");
      for (const [dx, dz, sx, sy] of [
        [-45, -55, 28, 7],
        [48, -62, 34, 9],
        [-60, 20, 26, 6],
        [58, 12, 30, 8],
      ]) {
        const d = new THREE.Mesh(new THREE.SphereGeometry(sx, 14, 10), mDune);
        d.scale.set(1.2, sy / sx, 0.9);
        d.position.set(dx, -0.5, dz);
        d.receiveShadow = true;
        g.add(d);
      }
      break;
    }

    case "moon": {
      addGround("#8c8f96", stoneHD("lunar", ["#8a8d94", "#7b7f86", "#989ba2"], "#60636a"));
      const mRegolith = toonMat("#7a7d84");
      for (const [cx, cz, rad] of [
        [-9, 6, 3.8],
        [10, -8, 4.6],
        [-16, -20, 6.2],
        [18, -22, 5.4],
        [4, 14, 3.0],
      ]) {
        const ring = new THREE.Mesh(new THREE.TorusGeometry(rad, rad * 0.18, 8, 22), mRegolith);
        ring.rotation.x = Math.PI / 2;
        ring.position.set(cx, 0.14, cz);
        ring.receiveShadow = true;
        g.add(ring);
      }
      break;
    }

    case "boston_street":
    case "courtroom":
    case "town_bridge":
    case "oxford_quad": {
      addGround("#b8ab96", cobbleHD());
      if (env === "boston_street" || env === "oxford_quad") {
        const mRoad = toonMat("#8e8274", { map: cobbleHD() });
        const road = new THREE.Mesh(new THREE.BoxGeometry(10.5, 0.14, 120), mRoad);
        road.position.y = 0.07;
        road.receiveShadow = true;
        g.add(road);
      }
      break;
    }

    case "highway_tree":
    case "highway_tanker": {
      addGround("#c7a66a", grassHD());
      const mAsphalt = toonMat("#3c4048");
      const mStripe = toonMat("#f0c84b");
      const road = new THREE.Mesh(new THREE.BoxGeometry(9.2, 0.16, 220), mAsphalt);
      road.position.y = 0.08;
      road.receiveShadow = true;
      g.add(road);
      for (let z = -80; z <= 80; z += 5.5) {
        const d = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.18, 2.4), mStripe);
        d.position.set(0, 0.09, z);
        g.add(d);
      }
      break;
    }

    case "railroad_desert": {
      addGround("#d89c62", stoneHD("redrock", ["#d99e63", "#cc8e53", "#e2ad74"], "#aa6d3a"));
      const mMesa = toonMat("#c47546");
      for (const [mx, mz, rad, h] of [
        [-32, -45, 11, 14],
        [36, -55, 14, 18],
      ]) {
        const mesa = new THREE.Mesh(new THREE.CylinderGeometry(rad * 0.65, rad, h, 8), mMesa);
        mesa.position.set(mx, h / 2 - 1, mz);
        g.add(mesa);
      }
      break;
    }

    case "siberia_forest":
    case "jungle_outpost": {
      addGround(env === "siberia_forest" ? "#63963c" : "#3f7a38", grassHD());
      const mHill = toonMat(env === "siberia_forest" ? "#568534" : "#356a2f");
      for (const [hx, hz, r] of [
        [-40, -55, 22],
        [42, -52, 24],
      ]) {
        const hill = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 10), mHill);
        hill.scale.set(1.4, 0.45, 1.0);
        hill.position.set(hx, -2, hz);
        g.add(hill);
      }
      break;
    }

    case "jurassic_coast":
    case "roman_harbor":
    case "viking_fjord":
    case "aztec_lake": {
      addGround("#86a656", grassHD(), 160, -2.5);
      const mRock = toonMat("#8a837a", { map: stoneHD("wallHD") });
      const mShore = toonMat("#cfb586");
      const shore = new THREE.Mesh(new THREE.BoxGeometry(44, 1.4, 24), mShore);
      shore.position.set(0, 0.2, 6);
      shore.receiveShadow = true;
      g.add(shore);
      if (env === "jurassic_coast" || env === "viking_fjord") {
        const cliff = new THREE.Mesh(new THREE.BoxGeometry(24, 14, 14), mRock);
        cliff.position.set(-14, 6.2, -10);
        cliff.castShadow = true;
        cliff.receiveShadow = true;
        g.add(cliff);
      }
      break;
    }

    case "underwater_wreck": {
      addGround("#b8a67a", stoneHD("sand", ["#bfa97b", "#b29c6f", "#c9b589"], "#8f7d55"));
      const mWood = toonMat("#543a24", { map: planksHD() });
      const plankDeck = new THREE.Mesh(new THREE.BoxGeometry(10, 0.5, 16), mWood);
      plankDeck.position.set(0, 0.35, -3);
      plankDeck.rotation.z = 0.08;
      g.add(plankDeck);
      break;
    }

    case "london_sewer": {
      addGround("#4f4640", cobbleHD(), 120, 0);
      break;
    }

    case "roman_senate": {
      addGround("#ded5c3", stoneHD("copeHD"), 180, 0);
      const mMarble = toonMat("#ede6d8", { map: stoneHD("copeHD") });
      const mRed = toonMat("#9e2c2a");
      // Semicircular tiered marble dais behind center
      for (let tier = 0; tier < 3; tier++) {
        const ring = new THREE.Mesh(
          new THREE.CylinderGeometry(16 + tier * 2.8, 16 + tier * 2.8, 0.55 + tier * 0.45, 24, 1, false, Math.PI * 0.68, Math.PI * 1.64),
          mMarble
        );
        ring.position.set(0, (0.55 + tier * 0.45) / 2, -6);
        ring.receiveShadow = true;
        g.add(ring);
      }
      const carpet = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.06, 18), mRed);
      carpet.position.set(0, 0.04, 1);
      g.add(carpet);
      break;
    }

    case "salem_village": {
      addGround("#5d564e", cobbleHD(), 240, 0);
      const mEarth = toonMat("#4b453d", { map: grassHD() });
      const patch = new THREE.Mesh(new THREE.BoxGeometry(24, 0.14, 14), mEarth);
      patch.position.set(0, 0.07, -12);
      g.add(patch);
      const mWood = toonMat("#543d2c", { map: planksHD() });
      for (const fx of [-8.5, 8.5]) {
        const post = new THREE.Mesh(new THREE.BoxGeometry(0.45, 2.2, 16), mWood);
        post.position.set(fx, 1.1, -6);
        g.add(post);
      }
      break;
    }

    case "congo_jungle":
    case "haiti_plantation": {
      const col = env === "congo_jungle" ? "#2f6b32" : "#4b7f36";
      addGround(col, grassHD(), 280, 0);
      const mPath = toonMat("#997a52");
      const trail = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.08, 48), mPath);
      trail.position.set(0, 0.04, -4);
      trail.receiveShadow = true;
      g.add(trail);
      const mHill = toonMat(env === "congo_jungle" ? "#235428" : "#3a682c");
      for (const [hx, hz, r] of [[-38, -48, 22], [42, -52, 26]]) {
        const hill = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 10), mHill);
        hill.scale.set(1.5, 0.48, 1.0);
        hill.position.set(hx, -2, hz);
        g.add(hill);
      }
      break;
    }

    case "hiroshima_city": {
      addGround("#70747a", cobbleHD(), 260, 0);
      const mRoad = toonMat("#40444b");
      const r1 = new THREE.Mesh(new THREE.BoxGeometry(6.5, 0.1, 140), mRoad);
      r1.position.set(0, 0.05, -10);
      const r2 = new THREE.Mesh(new THREE.BoxGeometry(120, 0.1, 6.5), mRoad);
      r2.position.set(0, 0.05, -8);
      g.add(r1, r2);
      break;
    }

    case "north_atlantic": {
      // Deep dark ocean bed below animated ShaderMaterial water plane + optional wet timber deck
      addGround("#182b44", stoneHD("slate"), 300, -3.5);
      const mDeck = toonMat("#5b412c", { map: planksHD() });
      const pier = new THREE.Mesh(new THREE.BoxGeometry(12, 0.4, 8), mDeck);
      pier.position.set(0, -0.45, 2);
      g.add(pier);
      break;
    }

    case "constantinople_walls": {
      addGround("#b9ab90", cobbleHD(), 260, -0.1);
      const mStone = toonMat("#8f8373", { map: stoneHD("wallHD") });
      const ramp = new THREE.Mesh(new THREE.BoxGeometry(14, 0.6, 22), mStone);
      ramp.position.set(0, 0.25, -4);
      ramp.receiveShadow = true;
      g.add(ramp);
      break;
    }

    case "paris_revolution": {
      addGround("#8c8378", cobbleHD(), 260, 0);
      const mCurb = toonMat("#6d655b", { map: stoneHD("wallHD") });
      const dais = new THREE.Mesh(new THREE.BoxGeometry(10, 0.7, 8), mCurb);
      dais.position.set(0, 0.35, -3.5);
      dais.receiveShadow = true;
      g.add(dais);
      break;
    }

    default: {
      // palace_hall / laboratory
      addGround("#d8cfbe", stoneHD("copeHD"));
      const mWall = toonMat("#e6decb", { map: stoneHD("stoneHD") });
      const backWall = new THREE.Mesh(new THREE.BoxGeometry(36, 12, 1.2), mWall);
      backWall.position.set(0, 6, -12);
      backWall.receiveShadow = true;
      g.add(backWall);
      break;
    }
  }

  return g;
}
