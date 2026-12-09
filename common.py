import sqlite3, time, os
DB = os.environ.get("PHAROS_DB", "pharos.db")
# Sample coordinates for the demo only (approximate)
LOCATIONS = {
    "Warraq Ring Road Bridge": (30.1015, 31.2108),
    "Rod El Farag Axis Bridge": (30.0897, 31.2358),
    "6th October Bridge": (30.0565, 31.2310),
    "Maadi Ring Road Ramp": (29.9786, 31.2825),
}
SCHEMA = """
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, ts REAL, location TEXT, type TEXT,
  hazmat INT DEFAULT 0, stopped_sec REAL DEFAULT 0, smoke INT DEFAULT 0, density REAL DEFAULT 0,
  image TEXT, processed INT DEFAULT 0);
CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY, event_id INT, ts REAL, severity INT,
  recipients TEXT, message TEXT, reasons TEXT, status TEXT, responded_ts REAL, escalated INT DEFAULT 0);
"""
def conn():
    c = sqlite3.connect(DB, check_same_thread=False, timeout=10)
    c.row_factory = sqlite3.Row
    try: c.execute("PRAGMA journal_mode=WAL")   # lets several visitors read while the agent writes
    except sqlite3.Error: pass
    c.executescript(SCHEMA); c.commit()
    return c
def add_event(c, location, type, hazmat=0, stopped_sec=0, smoke=0, density=0, image=None):
    c.execute("INSERT INTO events(ts,location,type,hazmat,stopped_sec,smoke,density,image) VALUES(?,?,?,?,?,?,?,?)",
              (time.time(), location, type, int(hazmat), stopped_sec, int(smoke), density, image))
    c.commit()
