import cv2,numpy as np
from PIL import Image
a=cv2.imread('ph_mine/kloofendal_38d_partly_cloudy_puresky.hdr',cv2.IMREAD_UNCHANGED)[...,::-1]; h=a.shape[0]; l=a@[.21,.72,.07]; k=np.percentile(l[:h//2],80); x=a/k*.62; x=x/(1+np.clip(x-.45,0,None)*.9); x=np.clip(x,0,1)**(1/2.2)
b=x[h//2-6:h//2-5].copy(); x[h//2-4:]=b; Image.fromarray((x*255).astype(np.uint8)).save('ph_mine/msky.png')
