import subprocess, sys, time, os
import pandas as pd, streamlit as st
from common import conn, LOCATIONS
st.set_page_config(page_title="Pharos", page_icon="🗼", layout="wide")
# Streamlit Cloud: copy secrets into environment variables so agent.py (a subprocess) can read them
try:
    for _k in ("ANTHROPIC_API_KEY", "TELEGRAM_TOKEN", "TELEGRAM_CHAT_ID", "ADMIN_CODE", "ESCALATE_AFTER", "PHAROS_MODEL"):
        if _k in st.secrets and not os.environ.get(_k): os.environ[_k] = str(st.secrets[_k])
except Exception: pass   # no secrets file when running locally
COL = {1: "#1E8E3E", 2: "#F9AB00", 3: "#F29900", 4: "#E8710A", 5: "#D93025"}
@st.cache_resource
def _agent_holder(): return {"p": None}
def ensure_agent():   # (re)start the agent process if it is missing or died
    h = _agent_holder()
    if h["p"] is None or h["p"].poll() is not None:
        h["p"] = subprocess.Popen([sys.executable, "run_agent.py" if os.path.exists("run_agent.py") else "agent.py"])
ensure_agent(); c = conn()
st.title("🗼 Pharos: Live Monitoring"); st.caption("Seeing danger before it arrives")
st.info("Public demo with **simulated** events. Use the sidebar buttons to trigger a scenario. "
        "All visitors share the same dashboard, so you may also see alerts created by others.")
with st.sidebar:
    st.header("Demo controls")
    for label, sc in [("Hazmat truck stops on bridge", "hazmat"), ("Smoke under a bridge", "smoke"), ("Encroachment", "encroach"), ("Normal traffic", "normal")]:
        if st.button(label, use_container_width=True):
            if time.time() - st.session_state.get("last_run", 0) < 8: st.warning("Please wait a few seconds between scenarios.")
            else: st.session_state["last_run"] = time.time(); ensure_agent(); subprocess.Popen([sys.executable, "simulate.py", "--scenario", sc])
    admin = os.environ.get("ADMIN_CODE")   # if set, only the team can wipe the shared data
    if not admin or st.text_input("Admin code", type="password") == admin:
        if st.button("Reset data", use_container_width=True): c.executescript("DELETE FROM events; DELETE FROM alerts;"); c.commit()
@st.fragment(run_every=2)
def live():
    al = pd.read_sql("SELECT a.*, e.location, e.type, e.image FROM alerts a JOIN events e ON e.id=a.event_id ORDER BY a.id DESC", c)
    k = st.columns(4)
    k[0].metric("Alerts", len(al)); k[1].metric("High (4-5)", int((al.severity >= 4).sum()) if len(al) else 0)
    k[2].metric("Awaiting operator", int(al.status.isin(["sent", "escalated"]).sum()) if len(al) else 0)
    done = al.dropna(subset=["responded_ts"]) if len(al) else al
    k[3].metric("Avg response (s)", round((done.responded_ts - done.ts).mean(), 1) if len(done) else "-")
    L, R = st.columns([3, 2])
    pts = pd.DataFrame([{"location": n, "lat": la, "lon": lo, "sev": 0} for n, (la, lo) in LOCATIONS.items()])
    if len(al):
        m = al[al.status != "false_alarm"].groupby("location").severity.max()
        pts["sev"] = pts.location.map(m).fillna(0).astype(int)
    pts["color"] = pts.sev.map(lambda s: COL.get(s, "#5F6368")); pts["size"] = pts.sev.map(lambda s: 150 + 120 * s)
    L.subheader("Map"); L.map(pts, latitude="lat", longitude="lon", color="color", size="size")
    if len(al): R.subheader("Alerts by type"); R.bar_chart(al.type.value_counts())
    st.subheader("Active alerts")
    if not len(al): st.caption("No alerts yet. Press a scenario in the sidebar.")
    for _, a in al.head(8).iterrows():
        with st.container(border=True):
            h, b = st.columns([4, 2])
            h.markdown(f"**#{a.id} | {a.location}** | severity **{a.severity}/5** | status: `{a.status}`")
            h.caption(f"To: {a.recipients} | Why: {a.reasons}"); h.write(a.message)
            if isinstance(a.image, str) and os.path.exists(a.image): h.image(a.image, width=280)
            if a.status in ("sent", "escalated"):
                if b.button("Confirm and dispatch", key=f"c{a.id}"):
                    c.execute("UPDATE alerts SET status='confirmed', responded_ts=? WHERE id=?", (time.time(), int(a.id))); c.commit(); st.rerun(scope="fragment")
                if b.button("False alarm", key=f"f{a.id}"):
                    c.execute("UPDATE alerts SET status='false_alarm', responded_ts=? WHERE id=?", (time.time(), int(a.id))); c.commit(); st.rerun(scope="fragment")
live()
