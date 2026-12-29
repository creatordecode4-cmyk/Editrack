"""contact strips around every transition, taken from the finished MP4"""
import subprocess,os
O=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/out/'
R=[(60,66,70,74,80,88,96,104),(156,161,165,167,168,169,171,175),(250,258,264,270,276,284,290,300),(318,322,324,325,326,328,330,334),(388,394,398,402,406,410,416,424),(462,465,467,468,469,470,472,476),(480,482,484,490,496,505,520,545),(570,590,610,630,648,656,668,700)]
sel='+'.join(f'eq(n\\,{f-1})' for r in R for f in r)
subprocess.run(['ffmpeg','-y','-v','error','-i',O+'phase2_animatic.mp4','-vf',f"select='{sel}',scale=240:135,tile=8x8",'-frames:v','1',O+'z_strip2.png'],check=True)
