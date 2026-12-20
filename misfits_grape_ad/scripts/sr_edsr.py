"""Helper: EDSR x4 super-resolution with OpenCV 4.x (run with PYTHONPATH=work/cv4).
usage: sr_edsr.py in.png out.png model.pb"""
import sys, cv2
img = cv2.imread(sys.argv[1])
sr = cv2.dnn_superres.DnnSuperResImpl_create()
sr.readModel(sys.argv[3]); sr.setModel('edsr', 4)
cv2.imwrite(sys.argv[2], sr.upsample(img))
print('EDSR ok', cv2.__version__)
