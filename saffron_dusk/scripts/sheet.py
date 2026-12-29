import sys,glob
from PIL import Image,ImageDraw
d,o,c,W=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); fs=sorted(glob.glob(d+'/[0-9]*.png')); H=W*9//16
S=Image.new('RGB',(W*c,H*((len(fs)+c-1)//c)))
for i,f in enumerate(fs):
    im=Image.open(f).convert('RGB').resize((W,H)); g=ImageDraw.Draw(im); g.text((4,3),f[-8:-4],fill='yellow'); [g.line((x*W/1920,0,x*W/1920,H),fill=(90,90,40)) for x in(656,1264)]; S.paste(im,(i%c*W,i//c*H))
S.save(o)
