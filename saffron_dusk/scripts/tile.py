"""contact sheet: tile.py OUT.jpg COLS CELLWIDTH file file ..."""
import sys; from PIL import Image,ImageDraw
o,c,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); F=sys.argv[4:]; h=w*9//16; S=Image.new('RGB',(c*w,h*((len(F)+c-1)//c)))
for i,f in enumerate(F): m=Image.open(f).convert('RGB').resize((w,h)); ImageDraw.Draw(m).text((6,4),f.split('/')[-1][:-4],fill=(255,255,255)); S.paste(m,(i%c*w,i//c*h))
S.save(o,quality=90)
