import React from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame } from "remotion";
import { Background, GlassWipe } from "./components/Background";
import { Captions } from "./components/Captions";
import { CameraRig, FXBehind, FXFront } from "./components/FX";
import { LogoIntro } from "./components/Logo";
import { SceneCombo, SceneOrder, SceneSearch } from "./scenes/Part1";
import { SceneFree, SceneLearner, SceneProcess } from "./scenes/Part2";
import { ScenePipeline, ScenePuzzle, SceneSeries } from "./scenes/Part3";
import { SceneFrameFirst, SceneFrameTruth, SceneTitle, SceneWeak } from "./scenes/Part4";
import "./theme";
import { useCroparFont } from "./lib/fonts";

export const VIDEO_SECONDS = 92.2;

export const MotionVideo: React.FC = () => {
  const frame = useCurrentFrame();
  useCroparFont();
  return (
    <AbsoluteFill style={{ background: "#f3d9cc" }}>
      <Background frame={frame} />
      <FXBehind />
      <CameraRig>
      <SceneCombo />
      <SceneOrder />
      <SceneSearch />
      <SceneFree />
      <SceneLearner />
      <SceneProcess />
      <ScenePuzzle />
      <SceneSeries />
      <ScenePipeline />
      <SceneFrameTruth />
      <SceneWeak />
      <SceneFrameFirst />
      <SceneTitle />
      </CameraRig>
      <FXFront />
      <GlassWipe />
      <LogoIntro dockAt={1.6} />
      <Captions />
      <Audio src={staticFile("audio/voice.mp3")} />
    </AbsoluteFill>
  );
};
