"""Step A: put each still next to the product photo and measure what can be measured. No render needed."""
import os,sys,subprocess,colorsys,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F=R+'/out/look/final/'
N={'world':'S2  frame 100','saffron':'S3  frame 175','neroli':'S4  frame 230','glass':'S5  frame 276','hero':'S9  frame 570','cedar':'extra: cedar close-up'}
ref=Image.open(f'{R}/ref/08.jpg').convert('RGB').crop((2625,1781,3844,4219)).resize((540,1080),Image.LANCZOS); f=ImageFont.truetype(R+'/tex/fonts/sans.ttf',26)
for k,t in N.items():
    if not os.path.exists(F+k+'.png'): continue
    im=Image.open(F+k+'.png').convert('RGB'); S=Image.new('RGB',(1920+12+540,1080),'white'); S.paste(im,(0,0)); S.paste(ref,(1932,0)); d=ImageDraw.Draw(S); d.text((24,1036),t,fill=(255,255,255),font=f); d.text((1950,1036),'product_ref (official photo)',fill=(60,60,60),font=f); S.save(F+f'side_{k}.jpg',quality=93)
    a=np.asarray(im.resize((480,270)),float); y=a@[.2126,.7152,.0722]; hi=a[y>np.percentile(y,85)].mean(0); lo=a[y<np.percentile(y,25)].mean(0); hx=lambda c:'#%02X%02X%02X'%tuple(int(v) for v in c)
    print(f'{k:8s} {im.size} mean luma {y.mean():5.1f}  >250: {100*(y>250).mean():.2f}%  <8: {100*(y<8).mean():.1f}%  lights {hx(hi)}  shadows {hx(lo)}')
    box={'hero':(860,520,1060,880),'world':(840,520,1080,880),'glass':(480,0,1440,320)}.get(k)
    if box:
        c=im.crop(box).convert('L'); c=c.resize((c.width*4,c.height*4),Image.LANCZOS); c.save('/tmp/ocr.png'); print('   OCR:',' | '.join(x for x in subprocess.run(['tesseract','/tmp/ocr.png','-','--psm','11'],capture_output=True,text=True).stdout.split('\n') if x.strip()))
