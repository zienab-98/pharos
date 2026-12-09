"""Real detection on a video/webcam with YOLO. Flags trucks/buses that stop too long. Needs: pip install ultralytics opencv-python"""
import argparse, os, time, cv2
from ultralytics import YOLO
from common import conn, add_event, LOCATIONS
ap = argparse.ArgumentParser()
ap.add_argument("--video", default="0", help="video file path or 0 for webcam")
ap.add_argument("--location", default="Warraq Ring Road Bridge", choices=list(LOCATIONS))
ap.add_argument("--hazmat", action="store_true", help="treat detected trucks as hazardous cargo (demo flag; COCO can't tell cargo)")
ap.add_argument("--stop-secs", type=float, default=8)
ap.add_argument("--smoke-model", help="optional YOLO weights trained on smoke/fire")
ap.add_argument("--show", action="store_true")
a = ap.parse_args()
model = YOLO("yolov8n.pt"); smoke = YOLO(a.smoke_model) if a.smoke_model else None
cap = cv2.VideoCapture(0 if a.video == "0" else a.video); fps = cap.get(cv2.CAP_PROP_FPS) or 25
c = conn(); os.makedirs("snapshots", exist_ok=True)
anchor, still, reported, last_smoke = {}, {}, set(), 0
while cap.isOpened():
    ok, frame = cap.read()
    if not ok: break
    h, w = frame.shape[:2]
    r = model.track(frame, persist=True, classes=[2, 5, 7], verbose=False)[0]
    n = 0
    for b in (r.boxes if r.boxes is not None else []):
        if b.id is None: continue
        n += 1; i = int(b.id); x1, y1, x2, y2 = b.xyxy[0].tolist(); cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        if i not in anchor or abs(cx - anchor[i][0]) + abs(cy - anchor[i][1]) > 0.03 * w: anchor[i] = (cx, cy); still[i] = 0
        else: still[i] += 1
        secs = still[i] / fps
        if int(b.cls) in (5, 7) and secs >= a.stop_secs and i not in reported:
            reported.add(i); img = f"snapshots/{int(time.time())}_{i}.jpg"
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 3); cv2.imwrite(img, frame)
            add_event(c, a.location, "abnormal_stop", hazmat=a.hazmat, stopped_sec=secs, density=min(1, n / 12), image=img)
            print(f"abnormal stop: id {i} for {secs:.0f}s")
    if smoke and time.time() - last_smoke > 10:
        for b in smoke(frame, verbose=False)[0].boxes:
            if any(k in smoke.names[int(b.cls)].lower() for k in ("smoke", "fire")):
                last_smoke = time.time(); add_event(c, a.location, "smoke", hazmat=a.hazmat, smoke=1, density=min(1, n / 12)); break
    if a.show:
        cv2.imshow("Pharos", r.plot()); 
        if cv2.waitKey(1) == 27: break
