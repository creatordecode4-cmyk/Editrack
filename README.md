# Editrack

## Motion graphics setup (Remotion)

This project uses [Remotion](https://www.remotion.dev/) to make videos with React code.

### Setup

```bash
npm install
```

### Commands

| Command | What it does |
| --- | --- |
| `npm start` | Opens Remotion Studio (live preview in browser) |
| `npm run render` | Renders `HelloMotion` to `out/hello-motion.mp4` |
| `npm run typecheck` | Checks TypeScript types |

### Project layout

- `src/index.ts` - entry point
- `src/Root.tsx` - list of compositions (video id, size, fps, length)
- `src/HelloMotion.tsx` - sample motion graphics scene (1920x1080, 30 fps, 5 seconds)
- `remotion.config.ts` - Remotion settings

### Note for cloud/sandbox environments

If Remotion cannot find a browser, pass one explicitly:

```bash
npx remotion render HelloMotion out/hello-motion.mp4 --browser-executable=/path/to/chromium
```
