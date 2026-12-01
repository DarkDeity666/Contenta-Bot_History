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
