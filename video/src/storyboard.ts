import {BgName} from './theme';
import {Trans} from './lib';

/** One scene. `i` = caption index where it starts (fraction = part-way through that caption).
 *  Inside a scene, cue x means "caption floor(i)+x" (again fractional = part-way through). */
export type Scene = {i: number; type: string; p?: any; bg?: BgName; noCap?: boolean; enter?: Trans; exit?: Trans};

export const STORY: Scene[] = [
  /* ───────────── HOOK ───────────── */
  {i: 0, type: 'Hero', bg: 'blue', noCap: true, p: {asset: 'gta6', side: 'l', w: 800, h: 450, tw: 640, lines: [['*GTA *6.', 0, 190], ['After ^13_years | of waiting…', 1, 76]]}},
  {i: 2, type: 'Devices'},
  {i: 6, type: 'Statement', noCap: true, enter: 'rise', p: {icon: 'user', lines: [['So who will make a game', 0, 80], ['for *them?', 0.5, 170]]}},
  {i: 7, type: 'Hero', noCap: true, enter: 'push', p: {asset: 'playstore', side: 'r', w: 470, h: 470, white: true, fit: 'contain', tw: 760, lines: [['Put it on the', 0, 76], ['^Play_Store', 0.35, 110], ['and *earn *money.', 1, 96]], badge: {t: 'Earn', icon: 'cash', at: 1.1}}},
  {i: 9, type: 'Statement', noCap: true, p: {chip: 'DECISION', lines: [['I will make a game', 0.05, 84], ['like *GTA *6.', 0.5, 180]]}},
  {i: 10, type: 'CopyMeter', enter: 'rise'},
  {i: 12, type: 'PhoneReveal', noCap: true, p: {asset: 'A02', phoneAt: 1, lines: [['Where do I build it?', 0, 66], ['On my *phone.', 1, 130]]}},
  {i: 14, type: 'Face'},
  {i: 14.34, type: 'Compare', p: {title: 'A game like this… on *that?', ih: 330, cw: 640, l: {asset: 'gta6', k: 'THE DREAM', t: 'GTA 6 level game', at: 0.5}, mid: 'arrow', midAt: 0.72, r: {icon: 'phone', k: 'THE TOOL', t: 'One mobile', at: 0.85}}},
  {i: 15, type: 'BigNumber', noCap: true, p: {to: 13, roll: 44, kicker: 'GTA 6 ITSELF', label: '*years to build', at: 0.3}},
  {i: 16, type: 'Statement', noCap: true, enter: 'rise', p: {chip: 'LET ME BE HONEST', lines: [["I won't match", 0.08, 84], ["*GTA_6's quality.", 0.5, 150]]}},
  {i: 17, type: 'List', enter: 'push', p: {title: 'My *real goal', items: [{icon: 'phone', t: 'Runs on mobile', at: 0.2}, {icon: 'pc', t: 'Runs on PC', at: 0.42}, {icon: 'spark', t: 'Good quality & graphics', at: 0.63}]}},
  {i: 18, type: 'Statement', noCap: true, p: {lines: [['I had the same doubt.', 0, 76], ['Then I threw the *negativity out.', 1, 108]]}},
  {i: 20, type: 'Statement', noCap: true, enter: 'rise', p: {chip: 'REALITY CHECK', lines: [['Even then…', 0, 76], ['*zero idea how.', 0.4, 170]]}},
  {i: 21, type: 'Face'},
  {i: 21.45, type: 'PhoneHot', noCap: true, p: {at: 0.47, heatAt: 0.66, boomAt: 0.95, lines: [["Let's try.", 0.47, 120], ['Even if my phone *blows *up.', 0.68, 80]]}},
  {i: 22, type: 'Flow', p: {title: 'Learn the *full process', h: 340, nodes: [{icon: 'spark', label: 'An idea', at: 0.15}, {icon: 'wand', label: 'Build it with AI', at: 0.7}, {icon: 'pad', label: 'A playable game', at: 1.3}]}},

  /* ───────────── THE STRUCTURE ───────────── */
  {i: 24, type: 'Statement', bg: 'purple', noCap: true, p: {lines: [['I sat down to make the game…', 0, 70], ['and understood *nothing.', 0.5, 140]]}},
  {i: 25, type: 'Chaos', noCap: true, p: {items: ['Start here?', 'Story?', 'Code?', 'Characters?', 'Or here?', 'Design?', 'Which app?', 'How?'], lines: [['Where do I *start?', 0.1, 130], ['No ^structure at all.', 1, 72]]}},
  {i: 27, type: 'Statement', noCap: true, enter: 'rise', p: {icon: 'book', lines: [['It felt exactly like my', 0, 76], ['*exams.', 0.5, 190]]}},
  {i: 28, type: 'Statement', noCap: true, p: {icon: 'layers', iconAt: 0.5, lines: [['No structure?', 0.05, 80], ['First, build the ^structure.', 0.5, 110]]}},
  {i: 29, type: 'BigNumber', noCap: true, p: {text: '1–2', kicker: 'TIME SPENT', label: 'hours, only on the *structure', at: 0.1, size: 300}},
  {i: 30, type: 'Statement', noCap: true, enter: 'rise', p: {lines: [['And *this came out.', 0, 120], ['Let me show you.', 1, 62]]}},
  {i: 32, type: 'Steps', p: {mode: 'build', title: 'Here is my *structure', kicker: 'THE 5-STEP PLAN', at: [1, 2, 3, 5, 7], dAt: [1.2, 2.2, 4, 6, 8], allAt: 9}},
  {i: 42, type: 'Statement', noCap: true, p: {icon: 'msg', iconAt: 0.38, lines: [['My simple structure.', 0.02, 64], ['Something *missing?', 0.38, 110], ['Tell me in the ^comments.', 0.62, 84]]}},

  /* ───────────── STEP 1 · STORY ───────────── */
  {i: 43, type: 'Prompt', bg: 'pink', p: {title: 'Step 1: the *story', app: 'Claude', prompt: 'Write the full story for my open-world game.', at: 0.3, resAt: 0.72, resLines: ['Main character + the city', 'Chapter-by-chapter missions', 'Start, twist and ending'], cps: 1.2}},
  {i: 44, type: 'Statement', noCap: true, p: {icon: 'warn', chip: 'YES, I KNOW', lines: [['Never let AI write', 0.2, 84], ['your *story or *script.', 0.5, 120]]}},
  {i: 45, type: 'Race', enter: 'push'},
  {i: 46, type: 'Statement', noCap: true, p: {icon: 'claude', lines: [['So the whole story', 0, 84], ['was made with *Claude.', 0.45, 130]]}},
  {i: 47, type: 'Flow', p: {h: 340, nodes: [{icon: 'warn', label: 'Problems came', at: 0.07}, {icon: 'wand', label: 'Rebuilt the story', at: 0.55}, {icon: 'check', label: 'Got it fixed', at: 0.86}]}},
  {i: 48, type: 'Steps', noCap: true, p: {done: 1, doneAt: 0.5, focus: 2, focusAt: 2.3, title: 'Step 1 *complete', kicker: 'PROGRESS'}},

  /* ───────────── STEP 2 · CHARACTERS ───────────── */
  {i: 51, type: 'ChapterTitle', bg: 'blue', noCap: true, p: {n: 2, title: '*Characters', sub: "Make the game's characters", subAt: 0.35}},
  {i: 52, type: 'Flow', p: {h: 340, nodes: [{icon: 'book', label: 'My story', at: 0.1}, {icon: 'claude', label: 'Claude', at: 0.55}, {icon: 'code', label: 'Character prompts', at: 1.25}]}},
  {i: 54, type: 'Prompt', p: {app: 'Gemini', prompt: 'Main character, full body, front view, game-ready…', at: 0.1, resAt: 0.8, resAsset: 'A06', rw: 560, rh: 330, cps: 1.3}},
  {i: 56, type: 'Hero', enter: 'push', p: {asset: 'A05', side: 'l', w: 620, h: 470, lines: [["That's what you thought.", 0, 62], ['The first result was *so *bad.', 0.47, 100]], badge: {t: 'First result', icon: 'x', at: 0.66}}},
  {i: 57, type: 'Gallery', p: {title: 'Changed it. Tried *again.', assets: ['A05', 'A05', 'A05'], labels: ['Try 1', 'Try 2', 'Try 3'], at: [0.1, 0.55, 1.1], x: [0.45, 0.9, 1.6], w: 390, h: 470}},
  {i: 59, type: 'Chat', p: {title: 'More *detail = better result', chatName: 'character chat', minH: 230, msgs: [{who: 'me', t: 'Here is exactly what I want…', at: 0.06, typed: true}, {who: 'ai', t: 'Got it. Prompt fixed.', at: 0.5}]}},
  {i: 59.62, type: 'Hero', noCap: true, enter: 'push', p: {asset: 'A06', side: 'r', w: 620, h: 470, lines: [['Then the', 0.64, 76], ['*good results', 0.72, 130], ['started coming.', 0.87, 76]], badge: {t: 'Fixed', icon: 'check', at: 0.7}}},
  {i: 60, type: 'Gallery', p: {assets: ['A07', 'A08', 'A16'], labels: ['Characters', 'Cars', 'Everything else'], at: [0, 0.25, 0.5], w: 400, h: 500}},
  {i: 61, type: 'Compare', p: {title: 'One *extra step inside this step', ih: 360, cw: 620, l: {asset: 'A06', k: 'EVERY IMAGE', t: 'Character image', at: 0.15}, mid: 'arrow', midAt: 0.8, r: {asset: 'A09', k: 'NEW', t: 'Clay version', at: 1}}},
  {i: 63, type: 'Statement', noCap: true, enter: 'rise', p: {lines: [['Why *clay?', 0.02, 200]]}},
  {i: 63.33, type: 'Flow', p: {h: 340, nodes: [{icon: 'claude', label: 'Claude + Blender', at: 0.38}, {icon: 'cube', label: 'Claude makes 3D', at: 0.62}, {icon: 'eye', label: 'I noticed one thing', at: 0.86}]}},
  {i: 64, type: 'Flow', p: {h: 430, nodes: [{asset: 'A09', label: 'Clay version', at: 0.3}, {icon: 'claude', label: 'Give it to Claude', at: 0.75}, {asset: 'A10', label: 'Proper 3D model', sub: 'full detailing', at: 1.3}]}},
  {i: 67, type: 'Gallery', p: {title: 'The *quality we can get', assets: ['A09', 'A10', 'A15'], labels: ['Clay version', '3D by Claude', 'Another example'], at: [0.2, 0.3, 0.4], w: 400, h: 470}},
  {i: 68, type: 'Hero', enter: 'push', p: {asset: 'A10', side: 'r', w: 640, h: 470, kicker: '3D MODELS', lines: [['Character *models,', 0.2, 90], ['made by Claude.', 0.6, 76]]}},
  {i: 69, type: 'Steps', noCap: true, p: {done: 2, doneAt: 0.5, focus: 3, focusAt: 1.2, title: 'Step 2 *complete', kicker: 'PROGRESS'}},

  /* ───────────── STEP 3 · ANIMATE ───────────── */
  {i: 71, type: 'ChapterTitle', bg: 'rose', noCap: true, p: {n: 3, title: '*Animate', sub: 'Put the story in the game. Make it playable.', subAt: 0.42}},
  {i: 72, type: 'Statement', noCap: true, p: {chip: 'BEFORE BUILDING', lines: [['I did *one thing.', 0.1, 130], ['Do it in ^every repository.', 1.1, 76]]}},
  {i: 74, type: 'Repo', enter: 'push'},
  {i: 78, type: 'Flow', p: {title: 'Set it up *first', h: 340, nodes: [{icon: 'git', label: 'New GitHub repo', at: 0.3}, {icon: 'claude', label: 'Open Claude', at: 1.1}, {icon: 'code', label: 'Add Ponytail', sub: 'installed', at: 2.1}]}},
  {i: 81, type: 'Statement', noCap: true, enter: 'push', p: {icon: 'msg', lines: [['Now go to your *other chat:', 0, 96], ['where you discussed the game.', 1.2, 60]]}},
  {i: 83, type: 'Chat', p: {title: 'And tell it:', chatName: 'my game chat', minH: 300, msgs: [{who: 'me', t: 'Make chapter-wise prompts.', at: 1, typed: true}, {who: 'me', t: 'Here are all my models.', at: 2, typed: true}, {who: 'ai', t: 'Chapter 1 prompt · Chapter 2 prompt · Chapter 3…', at: 3.1, mono: true, size: 28}]}},
  {i: 87, type: 'Hero', exit: 'cut', p: {asset: 'A11', side: 'l', w: 700, h: 430, lines: [['Pasted. Got a result…', 0.2, 76], ["but it ^wasn't good.", 1.5, 96]], badge: {t: 'Not good', icon: 'x', at: 1.6}}},
  {i: 89, type: 'Face'},
  {i: 89.5, type: 'Statement', noCap: true, p: {lines: [['Completely', 0.5, 96], ['*terrible.', 0.62, 230]]}},
  {i: 90, type: 'Statement', bg: 'purple', noCap: true, p: {icon: 'eye', lines: [['Then I noticed', 0, 76], ['*one thing.', 0.1, 190]]}},
  {i: 90.34, type: 'Compare', p: {title: 'Before the animation…', ih: 300, cw: 620, l: {icon: 'film', k: 'LATER', t: 'Story animation', at: 0.4, dim: 1.1}, mid: 'arrow', midAt: 0.9, r: {icon: 'user', k: 'FIRST', t: 'Puppet version', at: 1.15, ok: true, markAt: 1.5}}},
  {i: 92, type: 'Blockout'},
  {i: 94, type: 'Flow', p: {h: 400, nodes: [{asset: 'A12', label: 'Stickman build', at: 0.05}, {icon: 'claude', label: 'Fixed by Claude', at: 0.5}, {icon: 'book', label: 'Story added', at: 1.4}, {icon: 'code', label: 'Prompts pasted again', at: 2.1}]}},
  {i: 97, type: 'Chapters'},
  {i: 101, type: 'Days', noCap: true, p: {big: '3–4', label: 'days for all of this', kicker: 'TIME SPENT', total: 4, filled: 4, half: true, at: 0.3, step: 8}},
  {i: 102, type: 'Steps', noCap: true, p: {done: 3, doneAt: 1.15, title: 'Step 3 *complete', kicker: 'PROGRESS'}},

  /* ───────────── THE PAIN ───────────── */
  {i: 104, type: 'Statement', bg: 'pink', noCap: true, p: {lines: [['One thing, honestly.', 0, 70], ['In those 3–4 days,', 1, 84], ['I was going *mad.', 1.5, 150]]}},
  {i: 106, type: 'BugSwarm', p: {title: 'While the game was being built…', asset: 'A11', at: 1}},
  {i: 108, type: 'CubeCurve', enter: 'push', p: {title: 'No more cubes. I wanted *curves.', morphAt: 0.5}},
  {i: 110, type: 'List', p: {title: 'Quality in the *small things', items: [{icon: 'msg', t: 'How the characters talk', at: 0.02}, {icon: 'eye', t: 'Details people notice quickly', at: 0.4}, {icon: 'warn', bad: true, t: 'One miss can ruin the whole game', at: 0.78}]}},
  {i: 111, type: 'Loop', p: {nodes: [['eye', 'Research'], ['wand', 'Fix it'], ['warn', 'New mistake']], period: 75, lines: [['It drove me *crazy.', 0.3, 96], ['Again. And again.', 1.2, 64]]}},
  {i: 114, type: 'Compare', p: {ih: 300, cw: 600, l: {big: '3–4', k: 'WITH ALL THE BUGS', t: 'days it took', at: 0.15}, r: {big: '2–3', k: 'NORMALLY', t: 'days of work', at: 0.6}}},

  /* ───────────── STEP 4 · BUG FIXING ───────────── */
  {i: 115, type: 'Steps', bg: 'sky', noCap: true, p: {done: 3, doneAt: -9, focus: 4, focusAt: 0.25, title: 'Now, step *four', kicker: 'PROGRESS'}},
  {i: 115.72, type: 'ChapterTitle', noCap: true, p: {n: 4, title: 'Bug *fixing'}},
  {i: 116, type: 'Compare', p: {title: 'Same job. Much more *detail.', ih: 280, cw: 600, l: {icon: 'bug', k: 'UNTIL NOW', t: 'Quick fixes', at: 0.1, dim: 0.5}, mid: 'arrow', midAt: 0.36, r: {icon: 'eye', k: 'THIS STEP', t: 'Deep bug fixing', at: 0.45, ok: true, markAt: 0.8}}},
  {i: 117, type: 'Notebook', p: {lines: [['Pen + notebook.', 0.2, 86], ['Then I started *playing.', 0.72, 76]], phone: 0.74, at: 0.9, count: 2, per: 16}},
  {i: 118, type: 'Statement', noCap: true, enter: 'rise', p: {lines: [['It was going to be', 0, 76], ['the *worst day.', 1, 180]]}},
  {i: 120, type: 'Notebook', p: {lines: [['I lost my mind.', 0.17, 70], ['So many *bugs.', 0.5, 110], ['I kept writing them down.', 0.8, 60]], at: 0.3, count: 8, per: 17}},
  {i: 121, type: 'Statement', noCap: true, p: {chip: 'TOP 3', lines: [['The bugs that were', 0.05, 84], ['*eating me.', 0.5, 180]]}},
  {i: 122, type: 'BugDemo', exit: 'cut', p: {n: 1, kind: 'lunge', title: 'Walking *style', demoAt: 0.5, notes: [['The character is doing lunges.', 1.02], ['Yes. The gym exercise.', 1.3]]}},
  {i: 123.66, type: 'Face'},
  {i: 124, type: 'BugDemo', p: {n: 2, kind: 'broken', title: 'Movement & *posture', demoAt: 1.05, notes: [['Talks and moves… all wrong.', 1.17], ['Body posture: terrible.', 1.8]]}},
  {i: 126, type: 'Hero', p: {asset: 'A17', side: 'r', w: 760, h: 425, kicker: 'BUG 03', lines: [['No cubes.', 0.05, 72], ['*Curves + detailing.', 0.3, 96]]}},
  {i: 126.84, type: 'Statement', noCap: true, enter: 'rise', p: {icon: 'warn', iconAt: 1, lines: [['That part was working…', 0.86, 76], ['but *problems kept coming.', 1, 110]]}},
  {i: 128, type: 'PhoneLag', bg: 'peach'},
  {i: 131, type: 'Chat', p: {title: "I couldn't record it. So…", chatName: 'my game chat', minH: 230, msgs: [{who: 'me', t: 'Record the game for me.', at: 0.3, typed: true}, {who: 'ai', t: 'Recording the gameplay…', at: 0.8}]}},
  {i: 132, type: 'Hero', enter: 'push', p: {asset: 'A01', side: 'l', w: 960, h: 540, tw: 560, kicker: 'SCREEN RECORDING', lines: [['The game,', 0.05, 76], ['*recorded by Claude.', 0.25, 84]], badge: {t: 'Gameplay', icon: 'play', at: 0.4}}},
  {i: 133, type: 'Statement', noCap: true, p: {lines: [['But I *tried.', 0.03, 190]]}},
  {i: 133.25, type: 'Days', noCap: true, p: {big: '7–8', label: 'days, at least', kicker: 'STEP 4 TOOK', total: 8, filled: 8, half: true, at: 0.5, step: 5}},

  /* ───────────── OUTRO ───────────── */
  {i: 134, type: 'Compare', bg: 'purple', p: {title: 'What should I *clone next?', ih: 280, cw: 560, l: {icon: 'phone', k: 'OPTION A', t: 'Which app?', at: 0.2}, mid: 'msg', midAt: 0.83, r: {icon: 'pad', k: 'OPTION B', t: 'Which game?', at: 0.42}}},
  {i: 135, type: 'Statement', noCap: true, enter: 'rise', p: {icon: 'bolt', lines: [['More *AI trends', 0, 130], ['coming like this.', 0.5, 70]]}},
  {i: 136, type: 'Security', bg: 'blue', p: {kicker: 'BONUS POINT', shieldAt: 0.74, lines: [['One *bonus point.', 0.03, 100], ['Whatever you make…', 0.22, 56], ['add ^security & privacy.', 0.78, 70]], items: [['phone', 'App', 0.3], ['code', 'Website', 0.42], ['pad', 'Game', 0.54]]}},
  {i: 137, type: 'List', enter: 'push', p: {zoom: 1.08, title: 'Good for *both sides', cols: 2, items: [{icon: 'user', t: 'You', sub: 'for your own benefit', at: 0.2}, {icon: 'heart', t: 'Your users', sub: 'the people who will use it', at: 1.2}]}},
  {i: 139, type: 'Compare', p: {title: 'A hacker will try ^again and again', ih: 280, cw: 560, l: {icon: 'eye', k: 'YOU KNOW THIS ONE', t: 'Privacy', at: 0.08, ok: true, markAt: 0.25}, r: {icon: 'lock', k: 'BUT THIS ONE?', t: 'Security', at: 0.36, ok: false, markAt: 0.84}}},
  {i: 140, type: 'Hero', p: {asset: 'playstore', side: 'l', w: 450, h: 450, white: true, fit: 'contain', tw: 800, lines: [['Your game is on the ^Play_Store…', 0.2, 72], ['someone can *hack it easily.', 1.15, 96]], badge: {t: 'Hacked', icon: 'warn', at: 1.3}}},
  {i: 142, type: 'List', p: {items: [{icon: 'code', bad: true, t: "You didn't write the code yourself", at: 0.03}, {icon: 'lock', bad: true, t: 'No security was added', at: 0.4}, {icon: 'shield', t: 'So: extra attention on security', at: 0.62, hot: 0.62}]}},
  {i: 143, type: 'Security', exit: 'cut', p: {kicker: 'RESULT', shieldAt: 0.1, lines: [['Game not hacked.', 0.08, 70], ['You stay *safe.', 0.5, 120], ['Your users stay safe.', 0.75, 64]], items: []}},
  {i: 144, type: 'Face'},
  {i: 145.34, type: 'Statement', bg: 'pink', noCap: true, p: {lines: [["I'm trying to make", 0.36, 76], ['*one more game.', 0.56, 170]]}},
  {i: 146, type: 'Statement', noCap: true, enter: 'rise', p: {icon: 'bell', iconAt: 0.1, lines: [['Update coming', 0.1, 110], ['as soon as this video goes up.', 0.45, 60]]}},
  {i: 147, type: 'Compare', p: {ih: 300, cw: 600, l: {big: '?', bigSize: 240, k: 'NEXT GAME', t: 'Something new', at: 0.07}, r: {asset: 'gta6', k: 'THIS TIME', t: 'Not GTA 6', at: 0.6, ok: false, markAt: 0.78}}},
  {i: 148, type: 'EndCard', bg: 'purple'},
];

/** Chapter chip shown top-left (by caption index range). */
export const CHAPTERS: {from: number; to: number; n: number; name: string}[] = [
  {from: 24, to: 42.99, n: 0, name: 'THE STRUCTURE'},
  {from: 43, to: 50.99, n: 1, name: 'STORY'},
  {from: 51, to: 70.99, n: 2, name: 'CHARACTERS'},
  {from: 71, to: 114.99, n: 3, name: 'ANIMATE'},
  {from: 115, to: 133.99, n: 4, name: 'BUG FIXING'},
];
