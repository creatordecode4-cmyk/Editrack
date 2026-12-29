import sys
from PIL import Image
W=sys.argv[1]; F=sys.argv[2:]; S=Image.new('RGB',(1920,540*len(F)))
for i,f in enumerate(F):
    for v in(1,2): S.paste(Image.open(f'out/spray/v{v}_{W}/{int(f):04d}.png').convert('RGB').resize((960,540)),((v-1)*960,i*540))
S.save('out/spray/z.jpg',quality=93)
