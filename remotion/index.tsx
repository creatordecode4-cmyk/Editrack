// Entry point for server-side MP4 rendering (@remotion/bundler).
import { Composition, registerRoot } from "remotion";
import { MotionCut, type Props } from "./MotionCut";
import { FPS, planFrames } from "../lib/plan";

const Root = () => (
  <Composition
    id="MotionCut"
    component={MotionCut}
    fps={FPS}
    durationInFrames={FPS}
    width={1920}
    height={1080}
    defaultProps={{ plan: { title: "", style: "A", scenes: [] }, media: [], portrait: false } as Props}
    calculateMetadata={({ props }) => ({
      durationInFrames: planFrames(props.plan),
      width: props.portrait ? 1080 : 1920,
      height: props.portrait ? 1920 : 1080,
    })}
  />
);

registerRoot(Root);
