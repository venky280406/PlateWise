"""Event RSVP + check-in (SQLite). Students RSVP, then check in at the venue with the event code shown on screen."""
import os, random, re, sqlite3, string
import pandas as pd
DB = os.environ.get("EVENTS_DB", "data/events.db")

def _q(sql, args=(), write=False):
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    c.execute("create table if not exists events(id integer primary key, name text, date text, start_hour int, code text unique)")
    c.execute("create table if not exists regs(event_id int, roll text, name text, diet text, checked_in int default 0, checked_at text, walkin int default 0, primary key(event_id, roll))")
    try:
        cur = c.execute(sql, args); rows = [dict(r) for r in cur.fetchall()]
        if write: c.commit()
        return rows
    finally: c.close()

def create_event(name, date, start_hour):
    code = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    _q("insert into events(name,date,start_hour,code) values(?,?,?,?)", (name, date, int(start_hour), code), True); return code
def list_events(date=None):
    return _q("select * from events where date=? order by start_hour", (date,)) if date else _q("select * from events order by date desc")
def _event(code): r = _q("select * from events where code=?", (code.strip().upper(),)); return r[0] if r else None
def _roll(r): r = re.sub(r"\s+", "", r).upper(); return r if re.fullmatch(r"[A-Z0-9]{6,15}", r) else None

def register(code, roll, name, diet):
    e, roll = _event(code), _roll(roll)
    if not e: return False, "That event code is not valid."
    if not roll or not name.strip(): return False, "Please enter your USN / roll number and your name."
    _q("insert into regs(event_id,roll,name,diet) values(?,?,?,?) on conflict(event_id,roll) do update set name=excluded.name, diet=excluded.diet",
       (e["id"], roll, name.strip(), diet), True)
    return True, f"You're registered for {e['name']} ✅ Please check in when you arrive."

def check_in(code, roll, name="", diet="Veg"):
    e, roll = _event(code), _roll(roll)
    if not e: return False, "That event code is not valid. Ask the organiser for the code shown at the venue."
    if not roll: return False, "Please enter a valid USN / roll number."
    r = _q("select * from regs where event_id=? and roll=?", (e["id"], roll))
    if r and r[0]["checked_in"]: return True, "You're already checked in 👍"
    if not r:
        if not name.strip(): return False, "We couldn't find your RSVP. Enter your name and food choice to join as a walk-in."
        _q("insert into regs(event_id,roll,name,diet,walkin) values(?,?,?,?,1)", (e["id"], roll, name.strip(), diet), True)
    _q("update regs set checked_in=1, checked_at=datetime('now','localtime') where event_id=? and roll=?", (e["id"], roll), True)
    return True, f"Checked in for {e['name']} ✅ Enjoy!"

def counts(eid):
    d = {"Veg": (0, 0), "Non-Veg": (0, 0)}
    for r in _q("select diet, count(*) n, coalesce(sum(checked_in),0) k from regs where event_id=? group by diet", (eid,)): d[r["diet"]] = (r["n"], r["k"])
    w = _q("select count(*) n from regs where event_id=? and walkin=1", (eid,))[0]["n"]
    return dict(veg=d["Veg"][0], nonveg=d["Non-Veg"][0], checked_veg=d["Veg"][1], checked_nonveg=d["Non-Veg"][1],
                registered=d["Veg"][0] + d["Non-Veg"][0], checked=d["Veg"][1] + d["Non-Veg"][1], walkins=w)

def attendance_df(eid):
    return pd.DataFrame(_q("select roll as USN, name as Name, diet as Food, case checked_in when 1 then 'Present' else 'Not yet' end as Status, checked_at as 'Checked in at' from regs where event_id=? order by checked_in desc, name", (eid,)))

def show_up_rate(default=.70):
    r = _q("select count(*) n, coalesce(sum(checked_in),0) k from regs join events on events.id=regs.event_id where walkin=0 and events.date < date('now','localtime')")[0]
    return r["k"] / r["n"] if r["n"] >= 30 else default      # learned from past events once there is enough data

def seed_demo(date):
    if any("demo" in e["name"].lower() for e in list_events(date)): return
    code = create_event("Tech Fest (demo)", date, 13); rnd = random.Random(1)
    for i in range(120):
        register(code, f"1BM24CS{i+1:03d}", f"Student {i+1}", "Veg" if rnd.random() < .7 else "Non-Veg")
    for i in rnd.sample(range(120), 52): check_in(code, f"1BM24CS{i+1:03d}")
