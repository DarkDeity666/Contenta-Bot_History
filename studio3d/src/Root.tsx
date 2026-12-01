import React from "react";
import { Composition } from "remotion";
import { DynamicShort } from "./DynamicShort";
import { DEMO_CLEOPATRA_PLAN } from "./demoPlan";
import type { ShortPlan } from "./engine/story";

export const Root: React.FC = () => {
  return (
    <Composition
      id="DynamicShort"
      component={DynamicShort}
      durationInFrames={DEMO_CLEOPATRA_PLAN.durationFrames}
      fps={DEMO_CLEOPATRA_PLAN.fps || 30}
      width={1080}
      height={1920}
      defaultProps={{ plan: DEMO_CLEOPATRA_PLAN }}
      calculateMetadata={({ props }) => {
        const p = (props as { plan?: ShortPlan }).plan ?? DEMO_CLEOPATRA_PLAN;
        return {
          durationInFrames: Math.max(30, p.durationFrames || 300),
          fps: p.fps || 30,
          width: 1080,
          height: 1920,
        };
      }}
    />
  );
};
