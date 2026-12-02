import {Composition} from 'remotion';
import {Main} from './Main';
import {TOTAL} from './storyboard';
import {FPS, H, W} from './theme';

export const Root: React.FC = () => <Composition id="Main" component={Main} width={W} height={H} fps={FPS} durationInFrames={TOTAL} />;
