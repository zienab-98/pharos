import argparse, time
from common import conn, add_event, LOCATIONS
W, R, M, T = "Warraq Ring Road Bridge", "Rod El Farag Axis Bridge", "Maadi Ring Road Ramp", "6th October Bridge"
SC = {
 "hazmat": [(0, dict(location=W, type="hazmat_truck", hazmat=1, density=.6)),
            (4, dict(location=W, type="abnormal_stop", hazmat=1, stopped_sec=25, density=.75)),
            (8, dict(location=W, type="smoke", hazmat=1, stopped_sec=40, smoke=1, density=.9))],
 "smoke": [(0, dict(location=R, type="smoke", smoke=1, density=.5))],
 "encroach": [(0, dict(location=M, type="encroachment", density=.2))],
 "normal": [(0, dict(location=T, type="congestion", density=.4))],
}
ap = argparse.ArgumentParser(); ap.add_argument("--scenario", default="all", choices=[*SC, "all"]); a = ap.parse_args()
c = conn(); t0 = time.time()
plan = sorted([(d + (20 * i if a.scenario == "all" else 0), e) for i, k in enumerate(SC) if a.scenario in ("all", k) for d, e in SC[k]], key=lambda x: x[0])
for d, e in plan:
    time.sleep(max(0, d - (time.time() - t0))); add_event(c, **e); print("event:", e["type"], "@", e["location"], flush=True)
