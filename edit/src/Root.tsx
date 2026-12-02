import {Composition} from 'remotion';
import {Lookdev} from './scenes/Lookdev';
import {FPS, H, W} from './theme';

export const Root: React.FC = () => (
  <>
    <Composition id="Lookdev" component={Lookdev} width={W} height={H} fps={FPS} durationInFrames={300} />
  </>
);
