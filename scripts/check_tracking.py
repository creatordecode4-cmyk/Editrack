"""Tool check only: sparse optical flow on the real ad, source frames 105-135."""
import cv2, numpy as np
cap = cv2.VideoCapture("assets/ad.mp4")
cap.set(cv2.CAP_PROP_POS_FRAMES, 105)
prev = cv2.cvtColor(cap.read()[1], cv2.COLOR_BGR2GRAY)
p = cv2.goodFeaturesToTrack(prev, 200, 0.01, 10)
n0 = len(p)
for _ in range(30):
    g = cv2.cvtColor(cap.read()[1], cv2.COLOR_BGR2GRAY)
    q, st, _e = cv2.calcOpticalFlowPyrLK(prev, g, p, None)
    b, st2, _e = cv2.calcOpticalFlowPyrLK(g, prev, q, None)
    ok = (st.ravel() == 1) & (st2.ravel() == 1) & (np.linalg.norm((p - b).reshape(-1, 2), axis=1) < 1)
    p, prev = q[ok].reshape(-1, 1, 2), g
print(f"OPENCV {cv2.__version__}: {len(p)}/{n0} points survive 30 frames (forward-backward < 1px)")
print("trackers:", [x for x in dir(cv2) if x.startswith("Tracker")])
