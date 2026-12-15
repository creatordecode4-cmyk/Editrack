# References (step 1)

**Status: partial, and no images saved.**
- Pinterest: I couldn't read the search results. The pin-search request was refused in this session, and pin images (i.pinimg.com) are not reachable.
- Dribbble and Behance return a bot challenge (HTTP 202, empty page), so no shot images could be downloaded.
- The list below comes from web-search results: the page URLs plus the titles and tags each result showed. **I have not seen these designs.** The notes are ideas taken from the titles and tags, not from studying the frames.
- To get real image refs: upload 10-20 screenshots, or a Pinterest board export, into the chat. I'll save them here and break down each one properly.

| # | Ref (source) | Layout idea | Transition / motion idea | Element idea |
|---|---|---|---|---|
| 1 | Sora poster (user-given look ref) | big centred type on a soft diagonal gradient | slow gradient drift | blue→sky→peach→orange field, glass card, rounded corners |
| 2 | [vividmotion – 3D Hero Animation (glass, blue)](https://dribbble.com/vividmotion/collections/3059576-Web-UI-UX) | 3D hero object in the centre box | slow orbit / tilt-orbit | glass 3D object = signature orb |
| 3 | [vividmotion – Abstract Hero UI Animation](https://dribbble.com/vividmotion?page=2) | UI card over an abstract gradient | card rise + blur-in | gradient blobs behind cards |
| 4 | [carboncopy – "Orbs" 3D glass](https://dribbble.com/carboncopy) | floating orbs at the edges of the frame | drifting orbs, depth of field | glossy glass orbs (Blender BG1) |
| 5 | [rixlab – SaaS Video collection](https://dribbble.com/rixlab/collections/7969468-Saas-Video) | product UI in a window | push-window into the UI | glass windows, pills |
| 6 | [Tanim Pathan – Stripe-inspired carousel, fintech SaaS](https://dribbble.com/Tanim_Pathan) | horizontal card carousel | carousel pan / tilt-orbit | card stack (AI-tool pricing beat) |
| 7 | [inagatatechno – Motion Graphic collection](https://dribbble.com/inagatatechno/collections/6559030-Motion-Graphic) | — | — | general motion board |
| 8 | [Remotion prompt "The Kinetic Marketing"](https://www.remotion.dev/prompts/the-kinetic-marketing) | dev-tool promo with kinetic type | word-by-word kinetic reveals | pastel gradient + one electric-azure accent (close to our palette) |
| 9 | [Contra – kinetic typography for SaaS fintech](https://contra.com/p/YNsvkveP-kinetic-typography-and-motion-design-video-for-saa-s-fintech) | type-only beats with no visuals | kinetic type carries the story | big keyword pops |
| 10 | [DIA × Pinterest motion system](https://the-brandidentity.com/project/putting-the-pin-in-pinterest-how-dia-brought-a-bespoke-motion-system-to-the-inspiration-platform) | one signature element shown everywhere | physics-based "push" behaviour | signature-element idea (our orb) |
| 11 | [Contra – Cinematic SaaS design / visual physics](https://contra.com/community/rqJmDLvF-cinematic-saa-s-design-transforming-web-into) | web scroll turned into visuals | scroll animation → frames | "website scroll animation" beat |
| 12 | [VideoHive – Glass Gradient Background](https://videohive.net/item/glass-gradient-background/62029094) | full-bleed flowing glass | seamless loop | loopable Blender BG idea (we build our own, nothing bought) |
| 13 | [VideoBolt – Gradient Typography 1 (vertical)](https://videobolt.net/author/starlight_motion/gradient-typography-1-vertical) | 1080×1920 centred bold type | glowing gradient streaks | light-leak transition |
| 14 | [VideoBolt – Gradient Typography 4 (vertical)](https://videobolt.net/author/starlight_motion/gradient-typography-4-vertical) | dark gradient backdrop | neon light trails | dark warning beat |
| 15 | [VideoHive – Gradient Typography](https://videohive.net/item/gradient-typography/57701504) | minimal type for reels | fluid transitions | type-only bridge beats |
| 16 | [Contra – Cinematic typography short (vertical)](https://contra.com/p/oWcMvW6W-cinematic-vertical-edit-with-typographic-emphasis) | 9:16 type emphasis | high-retention cuts on words | word-level emphasis |
| 17 | [open-design – Bold Type Morph Reel prompt](https://open-design.ai/prompts/bold-type-morph-reel-video-prompt/) | single word fills the frame | type morph | glow-morph transition |
| 18 | saas-motion skill, Style A/E (studied reels) | glass prompt pill, centre-box UI | scale-through, container morph, ring/circle reveal | prompt pill, cursor click, progress bar |

## Cinematic pass (round 2): what was learned and applied
Pinterest search is still not reachable from this session, so these come from a web search for
cinematic UI / SaaS motion technique write-ups:
- Shallow-focus macro shots of UI at a steep angle, where only a line or two stays sharp:
  https://www.ui-skills.com/skills/1weiho/cinematic-shot. Applied as the first "macro" shot of every
  scene (1.3–1.45×, rotateY ±12–16°), with background depth-of-field blur.
- The camera drifts slowly toward the next action (same source). Applied as a 6 % dolly inside each
  shot, with the tilt relaxing toward front-on.
- Subtle blur on zooms and UI moves, because "without blur, the motion felt abrupt":
  https://playplay.com/glossary/motion-blur. Applied as a 180° shutter, 6-sample motion blur on
  every transition and punch-in.
- One job per animation (anchor image / flow line / mock screen / payoff number):
  https://advids.co/blog/30-best-saas-motion-graphic-video-examples-to-inspire-creativity
- SaaS promo portfolios used for the general feel: https://www.behance.net/timeframe_motion and
  https://dribbble.com/services/230343-Saas-Product-Promo-Video
