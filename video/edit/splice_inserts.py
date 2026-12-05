"""Cut the two hook inserts and the re-rendered clay section into the montage video.
  PC insert  (out/ins_pc.mp4)  replaces master frame 255 (silent gap after "people who have a PC…?")
  Mobile     (out/ins_mob.mp4) replaces master frame 348 (silent gap after "people who have a mobile…?")
  Clay section (out/clay_seg.mp4 = Main frames 6540-7680) replaces the same frames, video only.
In the input video, master frame m (m >= 37) sits at m + 386 (the creator montage); its audio runs one frame late
there, so one silent audio frame right after the montage (master 1.2 s) is dropped to bring it back in sync.
Insert audio: PC = crickets bed + slow sad trombone + a snore with the Zzz (Mixkit 2416, 472, 2478);
Mobile = his phone-clip voice + a falling cartoon whistle when the download sticks at 99% (Mixkit 395).
usage: python3 edit/splice_inserts.py IN.mp4 OUT.mp4
  NO_CLAY=1: IN already has the clay fix (skip the clay section)
  SYNCED=1:  IN's audio is already in sync after the montage (splice_intro.py now drops the replaced frame's audio)"""
import os, subprocess, sys

FPS, SHIFT = 30, 386
NO_CLAY, SYNCED = bool(os.environ.get('NO_CLAY')), bool(os.environ.get('SYNCED'))
src, out = sys.argv[1], sys.argv[2]
P, Q = 255 + SHIFT, 348 + SHIFT                  # replaced frames
M_END = 36 + 387                                 # first frame after the montage
C0, C1 = 6540 + SHIFT, 7680 + SHIFT              # clay section (inclusive)
PC_N, MOB_N = 160, 164                            # keep in sync with src/Inserts.tsx
TROMBONE_AT, SNORE_AT, MIN, STUCK_AT = 24, 46, 10, 104  # keep in sync with src/Inserts.tsx
MK = '/tmp/claude-0/-home-user-Editrack/b6b96fe1-b45a-55aa-967e-efdf4954f104/scratchpad/mk'

NORM = 'fps=30,format=yuv420p,setsar=1,setpts=PTS-STARTPTS'
A = 'aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo'
ins = ['-i', src, '-i', 'out/ins_pc.mp4', '-i', 'out/ins_mob.mp4', '-i', 'out/clay_seg.mp4',
       '-i', f'{MK}/2416.wav', '-i', f'{MK}/472.wav', '-i', 'sfx/mobile_voice_raw.wav', '-i', f'{MK}/2478.wav', '-i', f'{MK}/395.wav']
t = lambda fr: f'{fr / FPS:.6f}'
fc = [
    '[0:v]split=4[s0][s1][s2][s3]' if not NO_CLAY else '[0:v]split=3[s0][s1][s2]',
    f'[s0]trim=end_frame={P},{NORM}[v0]', f'[1:v]{NORM}[v1]',
    f'[s1]trim=start_frame={P + 1}:end_frame={Q},{NORM}[v2]', f'[2:v]{NORM}[v3]',
    *([f'[s2]trim=start_frame={Q + 1}:end_frame={C0},{NORM}[v4]', f'[3:v]trim=end_frame={C1 - C0 + 1},{NORM}[v5]',
       f'[s3]trim=start_frame={C1 + 1},{NORM}[v6]', '[v0][v1][v2][v3][v4][v5][v6]concat=n=7:v=1:a=0[v]'] if not NO_CLAY else
      [f'[s2]trim=start_frame={Q + 1},{NORM}[v4]', '[v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[v]']),
    # programme audio, cut around the two inserts
    *(['[0:a]asplit=4[x0][xx][x1][x2]',
        f'[x0]atrim=end={t(M_END)},{A},asetpts=PTS-STARTPTS[a0a]',
        f'[xx]atrim=start={t(M_END + 1)}:end={t(P + 1)},{A},asetpts=PTS-STARTPTS[a0b]',
        '[a0a][a0b]concat=n=2:v=0:a=1[a0]',
        f'[x1]atrim=start={t(P + 2)}:end={t(Q + 1)},{A},asetpts=PTS-STARTPTS[a2]',
        f'[x2]atrim=start={t(Q + 2)},{A},asetpts=PTS-STARTPTS[a4]'] if not SYNCED else
      ['[0:a]asplit=3[x0][x1][x2]',  # audio already lines up with video: cut exactly where the video is cut
       f'[x0]atrim=end={t(P)},{A},asetpts=PTS-STARTPTS[a0]',
       f'[x1]atrim=start={t(P + 1)}:end={t(Q)},{A},asetpts=PTS-STARTPTS[a2]',
       f'[x2]atrim=start={t(Q + 1)},{A},asetpts=PTS-STARTPTS[a4]']),
    # PC insert: crickets under everything, the trombone as the front card lands
    f'[4:a]atrim=start=1:duration={t(PC_N)},{A},asetpts=PTS-STARTPTS,volume=-9dB,afade=t=in:d=0.4,afade=t=out:st={t(PC_N - 15)}:d=0.5[cr]',
    f'[5:a]atrim=duration=4.6,{A},asetpts=PTS-STARTPTS,volume=-8.5dB,afade=t=out:st=4.1:d=0.5,adelay={round(TROMBONE_AT / FPS * 1000)}:all=1[tb]',
    f'anullsrc=r=48000:cl=stereo,atrim=duration={t(PC_N)}[z1]',
    f'[7:a]{A},volume=-1dB,afade=t=out:st=1.1:d=0.35,adelay={round(SNORE_AT / FPS * 1000)}:all=1[sn]',
    '[z1][cr][tb][sn]amix=inputs=4:normalize=0:duration=first[a1]',
    # Mobile insert: his voice from the clip (cleaned, levelled)
    f'[6:a]{A},afftdn=nf=-35,highpass=f=100,loudnorm=I=-16:TP=-2:LRA=7,{A},atrim=duration={t(MOB_N - MIN)},asetpts=PTS-STARTPTS,'
    f'afade=t=in:d=0.04,afade=t=out:st={t(MOB_N - MIN - 6)}:d=0.2,adelay={round(MIN / FPS * 1000)}:all=1[mv]',
    f'anullsrc=r=48000:cl=stereo,atrim=duration={t(MOB_N)}[z2]',
    f'[8:a]atrim=duration=1.9,{A},asetpts=PTS-STARTPTS,volume=-10dB,afade=t=out:st=1.5:d=0.4,adelay={round(STUCK_AT / FPS * 1000)}:all=1[wh]',
    '[z2][mv][wh]amix=inputs=3:normalize=0:duration=first[a3]',
    '[a0][a1][a2][a3][a4]concat=n=5:v=0:a=1[a]',
]
subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', ';'.join(fc), '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-crf', '21', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
                '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', out], check=True)
print('done', out)
