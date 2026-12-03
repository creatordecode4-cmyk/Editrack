"""Edit decision list: every kept phrase of the raw recording (raw seconds) with its English caption.
Everything not listed here is a false take, repeat, stumble or dead air and is cut.
Run: python3 edit/edl.py  ->  public/audio.wav, public/face.mp4, src/data/captions.json
Caption markup: ^word = accent highlight box.  X = exact cut (no padding) on that side.
"""
import json, subprocess, sys, os
RAW = sys.argv[1] if len(sys.argv) > 1 else '/home/user/work/raw/raw.mp4'
OUT = os.path.join(os.path.dirname(__file__), '..')

K = [
 # ---------------- HOOK ----------------
 (0.18, 1.14, "^GTA_6."),
 (3.46, 5.57, "After ^13_years of waiting,"),
 (6.39, 7.85, "it only comes to ^PS5."),
 (9.18, 11.77, "And people who have a PC…?"),
 (13.50, 16.19, "And people who have a ^mobile…?"),
 (17.05, 23.01, "Looking at this, I noticed: GTA 6 is not on PC, and not on mobile."),
 (26.55, 30.59, "So I thought: who will make a game for ^them?"),
 (31.60, 34.25, "And then put that game on the Play Store"),
 (35.14, 36.10, "and ^earn_money?"),
 (39.58, 43.62, "So I decided: I will make a game like ^GTA_6."),
 (44.06, 46.63, "I won't copy GTA 6 completely…"),
 (48.47, 49.62, "okay, I'll copy it a ^little."),
 (52.75, 54.12, "But where do I build it?"),
 (55.34, 57.00, "I'll build it on my ^phone."),
 (63.99, 70.62, "Some of you must think I'm ^crazy, because I'm making a high-quality game like GTA 6 on a mobile."),
 (72.18, 76.09, "And GTA 6 itself took ^13_years to build."),
 (76.77, 81.13, "But let me tell you: I won't make a game as high-quality as GTA 6."),
 (81.29, 88.06, "I'll make a game that runs on ^mobile and on ^PC, with good quality and graphics."),
 (88.55, 89.75, "I had the same doubt."),
 (90.12, 92.90, "Then I threw the ^negativity out."),
 (93.87, 97.81, "Even then, I had no idea how this was possible."),
 (98.62, 106.03, "But what's the harm in trying once? Let's try, even if my phone ^blows_up."),
 (110.93, 114.26, "From this video you can learn the full process:", 'X'),
 (115.15, 119.77, "how to make a game with the help of ^AI. Let's start."),
 # ---------------- STRUCTURE ----------------
 (120.99, 125.04, "The moment I sat down to make the game, I understood ^nothing."),
 (125.50, 130.06, "I didn't know where to start, or where to begin."),
 (130.89, 132.55, "I had no ^structure at all.", '', 'X'),
 (135.63, 137.74, "It felt exactly like my ^exams."),
 (138.86, 143.92, "Later I understood: I have no structure. So first, let's build the structure."),
 (144.33, 147.20, "I spent ^1–2_hours only on the structure."),
 (148.66, 149.88, "And this structure came out."),
 (150.68, 151.92, "Let me show you."),
 (155.74, 157.50, "Here is my structure."),
 (157.78, 159.56, "First: write the ^story."),
 (159.76, 162.82, "Second: make the ^characters and objects."),
 (163.01, 163.79, "Third:"),
 (165.43, 170.45, "put the story in the game, ^animate it, and make it playable."),
 (171.20, 172.04, "Fourth:"),
 (173.24, 174.50, "fix the ^bugs."),
 (175.39, 176.09, "Fifth:"),
 (177.61, 180.06, "make it even more ^advanced."),
 (180.63, 182.18, "These are the ^5_steps."),
 (183.00, 188.46, "That was my simple structure. If you feel something is missing, tell me in the comments."),
 # ---------------- STEP 1 ----------------
 (193.03, 196.96, "So I picked up my phone, opened ^Claude, and got the story written."),
 (201.27, 207.14, "And yes, I know: you should never get your story or script written by AI."),
 (207.41, 215.07, "But I had very little time. If I went slowly, someone else would make the game and I'd miss the ^opportunity."),
 (215.35, 219.25, "That's why the whole story was made with Claude.", '', 'X'),
 (219.60, 227.16, "Problems did come, but I rebuilt the story and got it ^fixed.", 'X'),
 (239.83, 242.41, "And our first step is ^complete."),
 # ---------------- STEP 2 ----------------
 (245.09, 247.77, "Once my first step was clear,"),
 (252.18, 253.89, "I moved on to the second step."),
 (260.44, 262.72, "Step two was: make the game's ^characters."),
 (263.28, 265.26, "I gave Claude the story,"),
 (267.58, 269.93, "and got prompts written for my characters."),
 (283.70, 287.05, "Then I put the prompt into ^Gemini, and I got a nice", '', 'X'),
 (288.85, 290.67, "character image…", 'X'),
 (290.89, 297.60, "that's what you must be thinking. Because the first result was so ^bad, don't even ask.", '', 'X'),
 (297.68, 300.80, "So I got the character changed and edited.", 'X'),
 (301.50, 305.48, "I tried the prompt 2–3 times. Still no luck."),
 (305.63, 312.83, "So I explained to Claude in more detail what I wanted. It fixed it, and then good ^results started coming."),
 (313.55, 315.53, "Then I made the cars and everything else."),
 (316.07, 320.52, "After that I added one more step inside this step."),
 (324.70, 326.84, "I made a ^clay_version of each image."),
 (327.58, 339.44, "Why clay? When Claude's ^Blender system came out and Claude started making 3D, I noticed one thing."),
 (339.84, 343.62, "If I first make a clay version of an image and give that to Claude,"),
 (344.83, 347.41, "Claude can build it properly,"),
 (350.17, 351.97, "with full ^detailing."),
 (353.42, 360.73, "You can see the examples here. This is the kind of quality we can get from Claude."),
 (363.06, 367.33, "After that, I got the character ^models made by Claude."),
 (367.49, 370.98, "And our second step is ^complete."),
 # ---------------- STEP 3 ----------------
 (372.33, 374.14, "Now, our third step."),
 (374.79, 380.01, "Put the story into the game, and make the story ^animation good."),
 (386.25, 390.94, "But before building, I did one thing. You should do it too."),
 (391.25, 393.70, "Do it in every repository."),
 (393.89, 397.90, "Whatever repository you make, first put in the ^Ponytail"),
 (398.45, 404.26, "code. Because your code becomes smaller, and Claude"),
 (404.77, 406.15, "won't write useless extra code."),
 (406.40, 409.58, "It also saves your ^credits. So it's good for you."),
 (410.33, 414.20, "So first, create a repository on ^GitHub."),
 (416.69, 419.23, "Then come to Claude,"),
 (420.45, 424.56, "and add the Ponytail code. When Ponytail is installed,"),
 (425.04, 427.07, "go to your other chat:", '', 'X'),
 (430.24, 434.44, "the Claude chat where you were discussing the game.", 'X'),
 (435.04, 436.93, "And tell it:"),
 (437.62, 440.49, "\"Make ^chapter-wise prompts."),
 (440.88, 442.05, "And here are all my models.\""),
 (444.27, 447.27, "It will write them, and you just paste them in."),
 (447.95, 448.80, "And after pasting them,", '', 'X'),
 (460.20, 463.61, "I got a result… but it wasn't good."),
 (466.49, 473.44, "I can't even describe it in words. It was completely ^terrible. That's all I can say."),
 (474.27, 481.44, "Then I noticed one thing: before making the story animation,"),
 (482.20, 484.98, "first I have to make a ^puppet version."),
 (488.08, 493.37, "Meaning a stick type: a ^stickman version of the characters and the places."),
 (496.84, 503.86, "So I made stickmen, box-type houses, and buildings.", 'X'),
 (504.06, 507.02, "Then I got it fixed"),
 (507.93, 510.32, "by Claude, and put in the story."),
 (510.69, 512.71, "Then I pasted the prompts again,"),
 (513.33, 518.70, "^chapter-wise. Why chapter-wise? If you paste all chapters together,"),
 (520.37, 524.02, "Claude can't read them properly, and many ^bugs will come."),
 (524.62, 529.98, "And let me tell you: the game I'm making has ^10_chapters."),
 (532.79, 537.55, "So I put in one chapter at a time. It builds better, with fewer bugs."),
 (538.51, 543.53, "Doing all this took me ^3_to_4_days."),
 (544.03, 548.14, "And after that, our third step"),
 (550.59, 551.84, "is ^complete."),
 # ---------------- THE PAIN ----------------
 (553.82, 556.76, "But I want to tell you one thing."),
 (557.55, 561.14, "In these 3–4 days, I was going ^mad."),
 (564.68, 565.80, "While the game was being built,"),
 (570.83, 572.69, "so many ^bugs were coming."),
 (575.78, 580.57, "Because now I didn't want cube objects. I wanted ^curved objects."),
 (581.18, 583.04, "And quality in many more things:"),
 (583.84, 591.61, "how the characters talk, every small detail that people notice quickly, and that can ruin the whole game."),
 (593.29, 596.35, "Fixing those is what drove me ^crazy."),
 (596.83, 600.67, "Again and again I researched how to fix each one."),
 (601.56, 604.88, "Then new mistakes came, and I fixed those too."),
 (605.41, 609.61, "That's why it took 3–4 days. Otherwise this is 2–3 days of work."),
 # ---------------- STEP 4 ----------------
 (610.22, 617.21, "Now we come to the fourth step: ^bug_fixing."),
 (617.74, 625.37, "We were already doing it. But in this step, we fix the bugs in much more ^detail."),
 (625.55, 630.85, "So I picked up a pen and a notebook, and started ^playing the game.", '', 'X'),
 (631.90, 632.88, "It was going to be"),
 (634.60, 637.61, "the ^worst day. Because"),
 (638.62, 645.77, "while fixing bugs, I lost my own mind. The game had so many bugs. I kept writing them down."),
 (646.38, 650.50, "Let me tell you the 2–3 bugs that were ^eating_me."),
 (651.35, 654.63, "Number one: the character's ^walking_style."),
 (658.60, 667.72, "The character is doing ^lunges. You know lunges, the exercise? He walks like that. What do I do, bro?"),
 (668.45, 670.34, "Then, number two:"),
 (674.91, 682.34, "when the character talks and moves, the ^movement is not right. The body posture is terrible."),
 (686.57, 696.66, "Number three: curving every object in the game and adding all the ^detailing. That part was working…"),
 (697.84, 700.62, "but problems kept coming."),
 (701.40, 709.55, "And because of all these problems and all this bug fixing, the game became so ^heavy"),
 (710.17, 712.69, "that now it can't even run on mobile."),
 (714.13, 720.21, "I mean it ^lags. It runs, but not smoothly on mobile."),
 (720.98, 727.33, "I couldn't record it, so I told Claude to ^record the game."),
 (727.81, 733.31, "You will see it on the screen in 2–3 seconds."),
 (734.01, 743.40, "But I tried. And doing this took me at least ^7–8_days."),
 # ---------------- OUTRO ----------------
 (744.08, 753.29, "So what should I make next? Which app, which game should I ^clone? Tell me."),
 (753.75, 756.00, "I'll keep bringing AI trends like this."),
 (757.90, 768.53, "And one ^bonus_point: whatever you make, an app, a website, a game, always put ^security and privacy in it."),
 (769.33, 771.32, "I'm telling you for your own benefit,"),
 (772.33, 775.93, "and for the people who will use it."),
 (776.10, 783.46, "You know about privacy. But security? A hacker will ^hack it again and again."),
 (783.74, 786.76, "Suppose you made a game and put it on the Play Store."),
 (788.15, 792.80, "Someone can hack your game easily, because you made it with Claude."),
 (793.27, 799.11, "You didn't write it yourself, and you added no security. So pay extra attention to ^security."),
 (804.13, 809.42, "Then your game won't get hacked. You stay ^safe, and your users stay safe."),
 (809.89, 810.93, "So that's it."),
 (814.51, 818.19, "I won't ^give_up. I'm trying to make one more game."),
 (818.74, 823.64, "As soon as this video goes up, I'll give you the update."),
 (824.13, 830.30, "I'm making another game. But this time, it's not GTA 6."),
 (837.59, 839.82, "Now come, let me show you"),
 (841.03, 844.76, "the game I made, the one like ^GTA_6."),
 (846.44, 848.45, "Like and ^subscribe.", '', 'X'),
]

PRE, POST, JOIN, GAP = 0.06, 0.12, 0.42, 0.20
# merge kept phrases that are naturally continuous, pad the rest
ranges = []   # [raw_s, raw_e, [item indexes]]
for i, k in enumerate(K):
    s, e = k[0], k[1]
    xs = len(k) > 3 and k[3] == 'X'
    xe = len(k) > 4 and k[4] == 'X'
    ps = s - (0.0 if xs else PRE)
    pe = e + (0.02 if xe else POST)
    if ranges and ps - ranges[-1][1] <= JOIN and not xs and not ranges[-1][3]:
        ranges[-1][1] = pe; ranges[-1][2].append(i); ranges[-1][3] = xe
    else:
        if ranges: ps = max(ps, ranges[-1][1] + 0.0)
        ranges.append([ps, pe, [i], xe])
t = 0.0
caps = []
segs = []
gaps = []
for n, (rs, re_, idx, _) in enumerate(ranges):
    for i in idx:
        s, e, text = K[i][0], K[i][1], K[i][2]
        caps.append({'i': i, 's': round(t + (s - rs), 3), 'e': round(t + (e - rs), 3), 'text': text, 'raw': [s, e]})
    segs.append((rs, re_, t))
    nxt_x = n + 1 < len(ranges) and len(K[ranges[n+1][2][0]]) > 3 and K[ranges[n+1][2][0]][3] == 'X'
    join = ranges[n][3] and nxt_x
    gaps.append(0.0 if join else GAP)
    t += (re_ - rs) + gaps[-1]
total = t - GAP
print('ranges', len(ranges), 'total', round(total, 2), 's =', f'{int(total//60)}:{total%60:05.2f}')

if '--dry' not in sys.argv:
    # audio: every range trimmed with 12 ms fades, placed on the output timeline
    parts = []
    fc = []
    for n, (rs, re_, ot) in enumerate(segs):
        d = re_ - rs
        fc.append(f"[0:a]atrim={rs:.3f}:{re_:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={d-0.014:.3f}:d=0.014,adelay={int(round(ot*1000))}:all=1[a{n}]")
    script = ';'.join(fc) + ';' + ''.join(f'[a{n}]' for n in range(len(segs))) + f'amix=inputs={len(segs)}:normalize=0:dropout_transition=0[o]'
    open('/tmp/fc_a.txt', 'w').write(script)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', RAW, '-filter_complex_script', '/tmp/fc_a.txt', '-map', '[o]', '-ar', '48000', '-ac', '2', '-t', f'{total:.3f}', f'{OUT}/public/audio.wav'], check=True)
json.dump({'total': round(total, 3), 'segs': [[round(a,3), round(b,3), round(c,3)] for a,b,c in segs], 'caps': caps}, open(f'{OUT}/src/data/captions.json', 'w'), ensure_ascii=False, indent=1)
if '--list' in sys.argv:
  for c in caps: print(f"{c['i']:3d} {c['s']:7.2f} {c['e']:7.2f} {c['text'][:60]}")
