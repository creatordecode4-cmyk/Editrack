import { useEffect, useState } from "react";
import { continueRender, delayRender, getStaticFiles } from "remotion";

/**
 * Loads the Cropar display font if its file exists in public/fonts
 * (Cropar.otf / .ttf / .woff / .woff2). Without it, FONT.display falls back to Sora.
 */
export const useCroparFont = () => {
  const file = getStaticFiles().find((f) => /^fonts\/cropar[^/]*\.(otf|ttf|woff2?)$/i.test(f.name));
  const [handle] = useState(() => (file ? delayRender("Cropar font") : null));
  useEffect(() => {
    if (!file || handle === null) return;
    const face = new FontFace("Cropar", `url(${file.src})`);
    face
      .load()
      .then((f) => document.fonts.add(f))
      .catch((e) => console.warn("Cropar font failed to load", e))
      .finally(() => continueRender(handle));
  }, [file, handle]);
};
