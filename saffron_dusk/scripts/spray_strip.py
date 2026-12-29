import sys,os
from PIL import Image,ImageDraw
v=sys.argv[1]; F=[int(x) for x in sys.argv[2:]]; F=[f for f in F if os.path.exists(f'out/spray/v{v}_640/{f:04d}.png')]; S=Image.new('RGB',(4*480,((len(F)+3)//4)*270))
for i,f in enumerate(F): im=Image.open(f'out/spray/v{v}_640/{f:04d}.png').convert('RGB').resize((480,270)); ImageDraw.Draw(im).text((6,4),str(f),fill='white'); S.paste(im,(i%4*480,i//4*270))
S.save(f'out/spray/strip{v}.jpg',quality=92)
