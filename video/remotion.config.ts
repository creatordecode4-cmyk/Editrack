import {Config} from '@remotion/cli/config';
import fs from 'fs';

// Use a local Chrome headless shell if one is installed (offline / sandboxed machines).
// On a normal machine Remotion downloads its own browser, so nothing is needed.
const local = process.env.REMOTION_CHROME ?? '/opt/pw-browsers/chromium_headless_shell';
if (fs.existsSync(local)) Config.setBrowserExecutable(local);
Config.setChromiumOpenGlRenderer('swangle');
