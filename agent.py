"""Pharos agent: Risk Agent + Alert Agent + Escalation. Works offline (rules); uses Claude for the alert text if ANTHROPIC_API_KEY is set."""
import os, time, json, urllib.request, datetime
from collections import deque
from common import conn

ESCALATE_AFTER = float(os.environ.get("ESCALATE_AFTER", 60))   # seconds without operator response
MAX_TELEGRAM_PER_HOUR = int(os.environ.get("MAX_TELEGRAM_PER_HOUR", 20))   # protects the team chat on a public link
MAX_LLM_PER_HOUR = int(os.environ.get("MAX_LLM_PER_HOUR", 30))             # protects the API key budget
_sent = {"tg": deque(), "llm": deque()}
def _allow(kind, cap):
    q, now = _sent[kind], time.time()
    while q and now - q[0] > 3600: q.popleft()
    if len(q) >= cap: return False
    q.append(now); return True
RESTRICTED_HOURS = (6, 22)   # DEMO ASSUMPTION: heavy trucks restricted on bridges in these hours; adjust
BASE = {"hazmat_truck": 2, "abnormal_stop": 2, "smoke": 3, "fire": 4, "encroachment": 1, "congestion": 1}
RECIPIENTS = {5: ["Traffic", "Civil Defense", "Ambulance"], 4: ["Traffic", "Civil Defense", "Ambulance"],
              3: ["Traffic", "Civil Defense"], 2: ["Traffic"], 1: []}

# ---------- Risk Agent (tool: assess) ----------
def assess(ev):
    sev, why = BASE.get(ev["type"], 1), [f"event type: {ev['type']}"]
    hour = datetime.datetime.fromtimestamp(ev["ts"]).hour
    if ev["hazmat"]:
        sev += 1; why.append("hazardous cargo detected")
        if RESTRICTED_HOURS[0] <= hour < RESTRICTED_HOURS[1]: sev += 1; why.append("heavy hazmat vehicle in restricted hours")
    if ev["stopped_sec"] >= 15: sev += 1; why.append(f"stopped for {int(ev['stopped_sec'])}s on a bridge")
    if ev["smoke"]: sev += 2; why.append("smoke/fire signs")
    if ev["density"] >= 0.7: sev += 1; why.append("heavy traffic: hard for responders to reach")
    return max(1, min(5, sev)), why

# ---------- Alert Agent (tools: write_message, send_alert) ----------
def write_message(ev, sev, why):
    base = (f"[PHAROS ALERT {sev}/5] {ev['location']}: {ev['type'].replace('_',' ')}. "
            + "; ".join(why) + ".")
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key: return base
    if not _allow("llm", MAX_LLM_PER_HOUR): return base + " (LLM hourly limit reached)"
    try:
        body = json.dumps({"model": os.environ.get("PHAROS_MODEL", "claude-sonnet-4-6"), "max_tokens": 200,
            "messages": [{"role": "user", "content": "Write a 2-sentence urgent emergency alert for traffic/civil-defense, "
            f"in clear Arabic then English. Facts: {base}. No invented facts."}]}).encode()
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", body,
            {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        return json.load(urllib.request.urlopen(req, timeout=15))["content"][0]["text"]
    except Exception as e:
        return base + f" (LLM unavailable: {e.__class__.__name__})"

def send_alert(msg, recipients):
    print(f"\n>>> ALERT to {', '.join(recipients)}\n{msg}\n", flush=True)
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if tok and chat and not _allow("tg", MAX_TELEGRAM_PER_HOUR): print("telegram skipped: hourly limit reached", flush=True)
    elif tok and chat:
        try:
            urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage",
                json.dumps({"chat_id": chat, "text": msg}).encode(), {"content-type": "application/json"}), timeout=10)
        except Exception as e: print("telegram failed:", e)

# ---------- Orchestrator ----------
def step(c):
    for ev in c.execute("SELECT * FROM events WHERE processed=0").fetchall():
        sev, why = assess(ev)
        rec = RECIPIENTS[sev]
        if rec:
            msg = write_message(ev, sev, why); send_alert(msg, rec)
            c.execute("INSERT INTO alerts(event_id,ts,severity,recipients,message,reasons,status) VALUES(?,?,?,?,?,?,?)",
                      (ev["id"], time.time(), sev, ", ".join(rec), msg, "; ".join(why), "sent"))
        c.execute("UPDATE events SET processed=1 WHERE id=?", (ev["id"],))
    # Escalation Agent: no operator response in time -> escalate high-severity alerts
    now = time.time()
    for a in c.execute("SELECT * FROM alerts WHERE status='sent' AND severity>=3 AND ? - ts > ?", (now, ESCALATE_AFTER)).fetchall():
        send_alert(f"[ESCALATION] No response to alert #{a['id']} after {int(ESCALATE_AFTER)}s. Notifying duty supervisor.", ["Duty Supervisor"])
        c.execute("UPDATE alerts SET status='escalated', escalated=1 WHERE id=?", (a["id"],))
    c.commit()

if __name__ == "__main__":
    c = conn(); print("Pharos agent running...", flush=True)
    while True: step(c); time.sleep(1)
