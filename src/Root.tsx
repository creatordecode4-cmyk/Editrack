import { Composition } from "remotion";
import { HelloMotion } from "./HelloMotion";
import { MotionVideo, VIDEO_SECONDS } from "./MotionVideo";
import { FPS, HEIGHT, WIDTH } from "./theme";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="MotionDesignEp01"
        component={MotionVideo}
        durationInFrames={Math.round(VIDEO_SECONDS * FPS)}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
      />
      <Composition
        id="HelloMotion"
        component={HelloMotion}
        durationInFrames={150}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{ title: "Editrack", subtitle: "Motion graphics, made with code" }}
      />
    </>
  );
};
