import React, { useEffect, useMemo, useRef } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";
import {
  BloomEffect,
  EffectComposer as PPComposer,
  EffectPass,
  RenderPass,
  ToneMappingEffect,
  ToneMappingMode,
} from "postprocessing";

import { InkPass, noInkFallback, NOINK } from "./engine/ink";
import { LensBlur, GrainEffect } from "./engine/lensblur";
import { GradeEffect, GRADES, gradeFor } from "./engine/grade";
import { createEnvironmentController } from "./engine/world";
import { DynamicActor, DynamicFxItem, POOL } from "./engine/cast";
import { evalCam, SceneSpec, ShotSpec, ShortPlan, smooth } from "./engine/story";
import { buildBaseEnvironment } from "./kits/Envs3D";
import { animatePropObject, buildPropObject } from "./kits/Props3D";

interface StageLayerProps {
  plan: ShortPlan;
  sceneSpec: SceneSpec;
  shot: ShotSpec;
  frame: number;
}

const StageScene: React.FC<StageLayerProps> = ({ plan, sceneSpec, shot, frame }) => {
  const { gl, scene, camera, size } = useThree();
  const cam = camera as THREE.PerspectiveCamera;

  const built = useMemo(() => {
    const worldGroup = buildBaseEnvironment(sceneSpec.env);
    const propsGroup = new THREE.Group();
    const propEntries = sceneSpec.props.map((spec) => {
      const obj = buildPropObject(spec);
      propsGroup.add(obj);
      return { spec, obj };
    });

    const actorsGroup = new THREE.Group();
    const actors = sceneSpec.actors.map((spec) => {
      const a = new DynamicActor(spec, POOL);
      actorsGroup.add(a.group);
      return a;
    });

    const fxGroup = new THREE.Group();
    const fxItems = sceneSpec.fx.map((spec) => {
      const f = new DynamicFxItem(spec);
      fxGroup.add(f.mesh);
      return f;
    });

    // Optional lens foreground occluder (dark crisp leaf/beam/stone vignette corner!)
    const fgGroup = new THREE.Group();
    if (shot.foreground) {
      const fgSpec = {
        id: "__fg",
        kind: shot.foreground.kind,
        pos: [0, 0, 0] as [number, number, number],
        color: "#22201d",
        accent: "#161412",
        scale: shot.foreground.scale ?? 0.65,
      };
      const fgMesh = buildPropObject(fgSpec);
      fgGroup.add(fgMesh);
    }

    return { worldGroup, propsGroup, propEntries, actorsGroup, actors, fxGroup, fxItems, fgGroup };
  }, [sceneSpec, shot.id]);

  // Attach/detach scene hierarchy cleanly
  useEffect(() => {
    const env = createEnvironmentController(scene, shot.look, {
      water: sceneSpec.water,
      waterY: sceneSpec.waterY,
      clouds: sceneSpec.clouds,
      stars: sceneSpec.stars,
    });

    scene.add(built.worldGroup, built.propsGroup, built.actorsGroup, built.fxGroup, built.fgGroup);

    const composer = new PPComposer(gl, { frameBufferType: THREE.HalfFloatType, multisampling: 0 });
    const renderPass = new RenderPass(scene, cam);
    const inkPass = new InkPass(scene, cam);
    const lens = new LensBlur({ maxCoC: 9.5, nearScale: 0.7 });
    const bloom = new BloomEffect({ intensity: 0.35, luminanceThreshold: 1.05, mipmapBlur: true });
    const tone = new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL });
    const grade = new GradeEffect(GRADES[shot.look], 1);
    const grain = new GrainEffect({ amount: 0.022, cellPx: 1.5 });

    composer.addPass(renderPass);
    composer.addPass(inkPass);
    composer.addPass(new EffectPass(cam, lens.pre));
    composer.addPass(new EffectPass(cam, lens.main));
    composer.addPass(new EffectPass(cam, bloom));
    composer.addPass(new EffectPass(cam, tone, grade, grain));
    composer.setSize(size.width, size.height);
    inkPass.setSize(size.width, size.height);

    // Freeze shadow map updates per shot (updated once on mount/shot transition for 4x faster GPU frames!)
    gl.shadowMap.autoUpdate = false;
    gl.shadowMap.needsUpdate = true;

    composerRef.current = { composer, env, inkPass, lens, grade, grain };

    return () => {
      scene.remove(built.worldGroup, built.propsGroup, built.actorsGroup, built.fxGroup, built.fgGroup);
      for (const a of built.actors) a.dispose();
      for (const f of built.fxItems) f.dispose();
      env.dispose();
      composer.dispose();
      inkPass.dispose();
      lens.dispose();
      composerRef.current = null;
    };
  }, [built, gl, scene, cam, size.width, size.height, sceneSpec, shot.look]);

  const composerRef = useRef<{
    composer: PPComposer;
    env: ReturnType<typeof createEnvironmentController>;
    inkPass: InkPass;
    lens: LensBlur;
    grade: GradeEffect;
    grain: GrainEffect;
  } | null>(null);

  useFrame(() => {
    const ctx = composerRef.current;
    if (!ctx) return;

    const c = evalCam(plan, frame, shot);
    cam.position.copy(c.pos);
    cam.lookAt(c.look);
    cam.fov = c.fov;
    if (c.roll !== 0) cam.rotateZ((c.roll * Math.PI) / 180);
    cam.near = 0.25;
    cam.far = 1000;
    cam.updateProjectionMatrix();
    cam.updateMatrixWorld();

    // Update foreground silhouette pinned cleanly in camera space
    if (shot.foreground) {
      const [ox, oy, oz] = shot.foreground.offset;
      built.fgGroup.position.set(ox, oy, oz).applyQuaternion(cam.quaternion).add(cam.position);
      built.fgGroup.rotation.copy(cam.rotation);
    }

    const tSec = frame / (plan.fps || 30);
    const sunPos = ctx.env.update(shot.look, cam, c.look, tSec);

    // Animate 3D props
    for (const { spec, obj } of built.propEntries) {
      animatePropObject(obj, spec, frame);
    }

    // Update dynamic 2D-in-3D actors + FX
    POOL.frame();
    for (const a of built.actors) a.update(frame, tSec, cam, sunPos, shot.look, POOL);
    for (const f of built.fxItems) f.update(frame, cam, POOL);
    POOL.flush();

    noInkFallback(scene);
    scene.traverse((o) => {
      if ((o as THREE.Mesh).isMesh && o.parent === built.fgGroup) o.layers.set(NOINK);
    });

    // Update LensBlur focal distance + cInf, Grade & Film Grain
    // Snap focus smoothly onto nearest visible hero actor (or lookAt) so characters stay razor sharp
    let heroDist = c.dof[0];
    if (built.actors.length > 0) {
      let best = Infinity;
      for (const a of built.actors) {
        const d = cam.position.distanceTo(a.group.position);
        const toActor = new THREE.Vector3().subVectors(a.group.position, cam.position).normalize();
        const camFwd = new THREE.Vector3().subVectors(c.look, cam.position).normalize();
        if (toActor.dot(camFwd) > 0.65 && d < best) best = d;
      }
      if (Number.isFinite(best) && best > 2 && best < heroDist + 4) heroDist = best;
    }
    ctx.lens.focus = heroDist;
    ctx.lens.cInf = Math.min(8.5, c.dof[1] * 18);
    gradeFor(ctx.grade, shot.look);
    ctx.grain.seed = frame + 1;

    ctx.composer.render();
  }, 1);

  return null;
};

const CaptionsOverlay: React.FC<{ plan: ShortPlan; frame: number; width: number; height: number }> = ({
  plan,
  frame,
  width,
  height,
}) => {
  if (plan.showCaptions === false || !plan.words || plan.words.length === 0) return null;
  const tSec = frame / (plan.fps || 30);

  // Chunk into energetic 1-3 word phrases just like the reference frames
  const chunks: { words: { word: string; start: number; end: number }[]; start: number; end: number }[] = [];
  for (let i = 0; i < plan.words.length; ) {
    const w0 = plan.words[i];
    const take = w0.word.length > 7 || (i + 1 < plan.words.length && plan.words[i + 1].word.length > 8) ? 2 : 3;
    const slice = plan.words.slice(i, i + take);
    chunks.push({
      words: slice,
      start: slice[0].start,
      end: slice[slice.length - 1].end,
    });
    i += slice.length;
  }

  const active = chunks.find((ch) => tSec >= ch.start - 0.04 && tSec <= ch.end + 0.14);
  if (!active) return null;

  const fontSize = Math.round(height * 0.046);
  const strokePx = Math.max(4, Math.round(fontSize * 0.14));

  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        top: `${Math.round(height * 0.68)}px`,
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        pointerEvents: "none",
        padding: `0 ${Math.round(width * 0.06)}px`,
        textAlign: "center",
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: `${Math.round(fontSize * 0.44)}px`,
          fontFamily: "'Impact', 'Arial Black', sans-serif",
          fontWeight: 900,
          fontSize: `${fontSize}px`,
          lineHeight: 1.08,
          letterSpacing: "0.02em",
          textTransform: "uppercase",
        }}
      >
        {active.words.map((w, idx) => {
          const isLit = tSec >= w.start - 0.02 && tSec <= w.end + 0.08;
          return (
            <span
              key={`${idx}_${w.word}`}
              style={{
                color: isLit ? "#FFE14A" : "#FFFFFF",
                WebkitTextStroke: `${strokePx}px #080808`,
                paintOrder: "stroke fill",
                textShadow: "0 4px 10px rgba(0,0,0,0.85)",
                transform: isLit ? "scale(1.09)" : "scale(1.0)",
                padding: `0 ${Math.round(fontSize * 0.08)}px`,
                display: "inline-block",
              }}
            >
              {w.word}
            </span>
          );
        })}
      </div>
    </div>
  );
};

export interface DynamicShortProps {
  plan?: ShortPlan;
}

export const DynamicShort: React.FC<DynamicShortProps & Record<string, unknown>> = ({ plan: propPlan }) => {
  const plan = propPlan!;
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();

  const curIdx = useMemo(() => {
    const idx = plan.shots.findIndex((s) => frame >= s.startFrame && frame < s.endFrame);
    return idx >= 0 ? idx : plan.shots.length - 1;
  }, [plan.shots, frame]);

  const curShot = plan.shots[curIdx];
  const prevShot = curIdx > 0 ? plan.shots[curIdx - 1] : null;
  const xfadeLen = curShot.transition === "xfade" ? (curShot.xfadeFrames ?? 9) : 0;
  const inXfade = prevShot !== null && xfadeLen > 0 && frame < curShot.startFrame + xfadeLen;
  const xfadeOpacity = inXfade ? smooth(curShot.startFrame, curShot.startFrame + xfadeLen, frame) : 1;

  // 4-frame peak white flash cut (reference style!)
  let flashOpacity = 0;
  if (curShot.transition === "flash" && frame >= curShot.startFrame && frame < curShot.startFrame + 5) {
    const dt = frame - curShot.startFrame;
    flashOpacity = dt === 0 ? 0.65 : dt === 1 ? 1.0 : Math.max(0, 1 - (dt - 1) / 3.5);
  } else if (
    curIdx + 1 < plan.shots.length &&
    plan.shots[curIdx + 1].transition === "flash" &&
    frame >= plan.shots[curIdx + 1].startFrame - 2
  ) {
    const dt = plan.shots[curIdx + 1].startFrame - frame;
    flashOpacity = dt === 1 ? 0.7 : 0.35;
  }

  const sceneFor = (shot: ShotSpec) => plan.scenes.find((sc) => sc.id === shot.sceneId) ?? plan.scenes[0];

  return (
    <AbsoluteFill style={{ backgroundColor: "#0e121b", overflow: "hidden" }}>
      {inXfade && prevShot && (
        <AbsoluteFill style={{ opacity: 1 }}>
          <ThreeCanvas
            width={width}
            height={height}
            gl={{ antialias: false, powerPreference: "high-performance", toneMapping: THREE.NoToneMapping }}
          >
            <StageScene plan={plan} sceneSpec={sceneFor(prevShot)} shot={prevShot} frame={frame} />
          </ThreeCanvas>
        </AbsoluteFill>
      )}

      <AbsoluteFill style={{ opacity: xfadeOpacity }}>
        <ThreeCanvas
          width={width}
          height={height}
          gl={{ antialias: false, powerPreference: "high-performance", toneMapping: THREE.NoToneMapping }}
        >
          <StageScene plan={plan} sceneSpec={sceneFor(curShot)} shot={curShot} frame={frame} />
        </ThreeCanvas>
      </AbsoluteFill>

      <CaptionsOverlay plan={plan} frame={frame} width={width} height={height} />

      {flashOpacity > 0.01 && (
        <AbsoluteFill style={{ backgroundColor: "#ffffff", opacity: flashOpacity, pointerEvents: "none" }} />
      )}
    </AbsoluteFill>
  );
};
