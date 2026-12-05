"""All the logic (no UI) so it can be tested separately."""
import json, joblib, numpy as np, pandas as pd
from features import FEATURES, BASE, forecast_rows
from items import *

def load():
    daily = pd.read_csv("data/daily_item_sales.csv", parse_dates=["date"]); ctx = pd.read_csv("data/day_context.csv", parse_dates=["date"])
    long = daily.merge(ctx, on="date").rename(columns={"units_sold": "units"})
    hourly = pd.read_csv("data/hourly_sales.csv", parse_dates=["date"]); b = joblib.load("models/model.joblib")
    return long, ctx, hourly, b["model"], b["rel_resid"], json.load(open("models/metrics.json")), pd.read_csv("models/hour_share.csv")

def predict_day(model, hist, date, ctx):
    r = forecast_rows(hist, date, ctx)
    return pd.DataFrame({"item": r["item"].values, "expected": model.predict(r[FEATURES]), "last_week": r["lag7"].values})

def make_plan(model, rel, hist, date, ctx, level):
    d = predict_day(model, hist, date, ctx)
    b = d["item"].map(lambda i: max(float(np.quantile(rel[i], level)), 0) if i in rel else .1)
    q = d["expected"] * (1 + b)
    d["cook"] = np.where(q >= 25, np.ceil(q / 5) * 5, np.ceil(q)).astype(int)
    d["diet"], d["cat"] = d["item"].map(DIET), d["item"].map(CAT)
    return d

def raw_materials(plan):
    rows = [(ing, q * r["cook"]) for _, r in plan.iterrows() for ing, q in BOM[r["item"]].items()]
    df = pd.DataFrame(rows, columns=["ingredient", "qty"]).groupby("ingredient", as_index=False)["qty"].sum()
    df["unit"] = df["ingredient"].map(lambda i: INGR[i][0]); df["diet"] = df["ingredient"].map(lambda i: INGR[i][1])
    df["cost"] = df["qty"] * df["ingredient"].map(lambda i: INGR[i][2])
    return df.sort_values("cost", ascending=False)

ROLES = {"Cooks": ("Kitchen", 60), "Tea & drinks counter": ("Drinks", 110), "Counter & billing": (None, 90), "Cleaning & serving": (None, 150)}
def staffing(plan, share, extra=None):
    m = plan.merge(share, on="item"); m["orders"] = m["expected"] * m["share"]; m["station"] = m["item"].map(STATION)
    if extra is not None and len(extra): m = pd.concat([m[["item", "hour", "orders", "station"]], extra], ignore_index=True)
    h = m.groupby("hour")["orders"].sum().to_frame()
    for role, (stn, cap) in ROLES.items():
        n = (m[m["station"] == stn].groupby("hour")["orders"].sum() if stn else h["orders"]).reindex(h.index).fillna(0)
        h[role] = np.where(n >= 5, np.ceil(n / cap), 0).astype(int)
    h["Counter & billing"] = h["Counter & billing"].clip(lower=1)
    h["Total staff"] = h[list(ROLES)].sum(axis=1); mx = h["orders"].max()
    h["level"] = np.where(h["orders"] >= .85 * mx, "Peak", np.where(h["orders"] <= .5 * mx, "Relaxed", "Normal"))
    return h.reset_index()

def hlabel(h): return f"{(h - 1) % 12 + 1} {'AM' if h < 12 else 'PM'}"
def ranges(hours):
    hours, out = sorted(hours), []
    for h in hours:
        if out and out[-1][1] == h: out[-1][1] = h + 1
        else: out.append([h, h + 1])
    return ", ".join(f"{hlabel(a)}–{hlabel(b)}" for a, b in out) or "none"

def week_outlook(model, hist, ctxd, start):
    h = hist[hist["date"] >= hist["date"].max() - pd.Timedelta(days=30)][BASE].copy(); out = []
    for i in range(7):
        d = start + pd.Timedelta(days=i); m = ctxd[ctxd["date"].dt.month == d.month]
        c = dict(is_exam=0, is_holiday=0, is_event=0, temp_c=m["temp_c"].mean(), rain_mm=m["rain_mm"].mean())
        p = predict_day(model, h, d, c); out.append((d, p["expected"].sum()))
        h = pd.concat([h, p[["item"]].assign(date=d, units=p["expected"].values, **c)], ignore_index=True)
    return pd.DataFrame(out, columns=["date", "orders"])

def crowd_levels(long):
    d = long.groupby("date").agg(u=("units", "sum"), hol=("is_holiday", "max")).reset_index()
    wd = d[(d["date"].dt.dayofweek < 5) & (d["hol"] == 0)]["u"]
    return float(wd.quantile(.33)), float(wd.quantile(.67))

def wtype(t, r): return "Rainy" if r >= 3 else "Hot" if t >= 31 else "Cool / Cold" if t <= 24 else "Pleasant"
def insights(hourly, long):
    h = hourly.copy(); h["dow"] = h["date"].dt.dayofweek; h["diet"] = h["item"].map(DIET); h["rev"] = h["units"] * h["item"].map(PRICE)
    rec = h[h["date"] >= h["date"].max() - pd.Timedelta(days=60)]
    top = rec.groupby("item")["units"].sum().sort_values(ascending=False)
    wk = rec[rec["dow"] < 5].copy(); wk["slot"] = pd.cut(wk["hour"], [7, 11, 14, 18], labels=["Morning (8 AM–12 PM)", "Lunch (12–3 PM)", "Evening (3–7 PM)"])
    slots = {s: (g.groupby("item")["units"].sum().nlargest(3)) for s, g in wk.groupby("slot", observed=True)}
    heat = h.groupby(["date", "dow", "hour"])["units"].sum().groupby(["dow", "hour"]).mean().unstack().fillna(0)
    lg = long.copy(); lg["cat"] = lg["item"].map(CAT)
    cl = lg[(lg["date"].dt.dayofweek < 5) & (lg["is_holiday"] == 0) & (lg["is_exam"] == 0) & (lg["is_event"] == 0)]
    dc = cl.groupby(["date", "cat"], as_index=False).agg(u=("units", "sum"), t=("temp_c", "first"), r=("rain_mm", "first"))
    dc["w"] = [wtype(t, r) for t, r in zip(dc["t"], dc["r"])]
    wx = (dc.groupby(["cat", "w"])["u"].mean() / dc.groupby("cat")["u"].mean() * 100).unstack()
    tot = long.groupby("date").agg(u=("units", "sum"), hol=("is_holiday", "max")).reset_index(); tot["dow"] = tot["date"].dt.dayofweek
    cd = tot[(tot["dow"] < 5) & (tot["hol"] == 0)]
    return dict(top=top, slots=slots, heat=heat, wx=wx, diet=rec.groupby("diet")[["units", "rev"]].sum(),
                avg_orders=cd["u"].mean(), busy_day=cd.groupby("dow")["u"].mean().idxmax(), busy_hour=int(heat.loc[:4].mean().idxmax()))

# ================= Leftover Value Router =================
def route_options(it):
    s, p, o = SHELF_H[it], PRICE[it], []
    if s >= 2: o.append(("🏷️ Discounted evening sale", p * (1 - SALE_DISCOUNT) * SELL_THROUGH, SALE_CAP))
    if it in REPURPOSE and s >= 2: d, v, c = REPURPOSE[it]; o.append((f"🍋 Repurpose as {d}", v, c))
    if s >= 3 and STATION[it] != "Drinks": o.append(("🤝 NGO pickup", NGO_VALUE, NGO_CAP))
    if s >= 24: o.append(("📦 Keep for tomorrow", COST[it] * .9, 500))
    o.append(("🌱 Compost / biogas (last resort)", COMPOST_VALUE, 9999))
    return sorted(o, key=lambda x: -x[1])

def route_leftovers(plan):
    rows = []
    for _, r in plan.iterrows():
        it, left = r["item"], int(round(r["cook"] - r["expected"]))
        if left <= 0: continue
        rem, steps, val = left, [], 0.0
        for name, v, cap in route_options(it):               # best value first, respecting capacity
            n = min(rem, cap)
            if n > 0: steps.append((name, n)); val += n * v; rem -= n
            if rem <= 0: break
        rows.append(dict(item=it, diet=DIET[it], surplus=left, best=steps[0][0], steps=" · ".join(f"{n} → {nm}" for nm, n in steps),
                         value=val, cost=left * COST[it]))
    return pd.DataFrame(rows, columns=["item", "diet", "surplus", "best", "steps", "value", "cost"]).sort_values("value", ascending=False)

def rule_table():
    return pd.DataFrame([
        ("🏷️ Discounted evening sale", f"{SALE_DISCOUNT:.0%} off × {SELL_THROUGH:.0%} sell-through", f"{SALE_CAP} per item", "2+ hours", "Any cooked item"),
        ("🍋 Repurpose into another dish", "₹18–30 per plate (see dish)", "30–80 per item", "2+ hours", ", ".join(REPURPOSE)),
        ("🤝 NGO pickup", f"₹{NGO_VALUE} (social value + no disposal cost)", f"{NGO_CAP} per item", "3+ hours", "Cooked food (not drinks)"),
        ("📦 Keep for tomorrow", "90% of raw-material cost", "500 per item", "24+ hours", "Ice cream, soda"),
        ("🌱 Compost / biogas", f"₹{COMPOST_VALUE}", "Unlimited", "Any", "Last resort")],
        columns=["Option", "Value per plate", "Capacity", "Food must stay safe for", "Used for"])

# ================= Events =================
def event_projection(c, show, late):
    f = late if c["checked"] > 0 else show           # before check-in starts use the show-up rate; afterwards only late arrivals are left
    veg = c["checked_veg"] + max(c["veg"] - c["checked_veg"], 0) * f
    nv = c["checked_nonveg"] + max(c["nonveg"] - c["checked_nonveg"], 0) * f
    return dict(veg=veg, nonveg=nv, total=veg + nv)

def event_food(proj, buffer=.05):
    rows = [(it, int(np.ceil(proj[k] * (1 + buffer) * q))) for k, m in (("veg", EVENT_MENU["Veg"]), ("nonveg", EVENT_MENU["Non-Veg"])) for it, q in m.items()]
    return pd.DataFrame(rows, columns=["item", "qty"]).groupby("item", as_index=False)["qty"].sum()

def event_plate_cost(diet): return sum(COST[i] * q for i, q in EVENT_MENU[diet].items())
def add_event(plan, food):
    if food is None or not len(food): return plan
    p = plan.merge(food, on="item", how="left").fillna({"qty": 0}); p["cook"] = p["cook"] + p["qty"].astype(int); return p.drop(columns="qty")
def event_orders(food, start_hour):
    rows = [(r["item"], h, r["qty"] * w, STATION[r["item"]]) for _, r in food.iterrows() for h, w in ((start_hour, .6), (start_hour + 1, .4)) if h in HOURS]
    return pd.DataFrame(rows, columns=["item", "hour", "orders", "station"])

# ================= Plain-English Daily Brief =================
WPH = {"Pleasant": " with pleasant weather", "Hot": " and it will be hot", "Very hot": " and it will be very hot", "Cool": " with cool weather",
       "Cold": " and it will be cold", "Rainy": " with rain", "Heavy rain": " with heavy rain"}
def daily_brief(ts, plan, sched, ctx, wname, routes, neutral, evinfo=()):
    delta, wd = (ts.normalize() - pd.Timestamp.today().normalize()).days, ts.strftime("%A")
    head = (f"{'Today' if delta == 0 else 'Tomorrow'} is {wd}" if delta in (0, 1) else ts.strftime("%A, %d %b")) + WPH.get(wname, "") + "."
    L = []; nmap = dict(zip(neutral["item"], neutral["expected"]))
    def chg(cat):
        a = plan[plan["cat"] == cat]["expected"].sum(); b = sum(nmap[i] for i in plan[plan["cat"] == cat]["item"])
        return (a / b - 1) * 100 if b > 0 else 0
    ml = plan[plan["cat"] == "Meals"]; now, last = ml["expected"].sum(), np.nansum(ml["last_week"])
    pct = (now / last - 1) * 100 if last > 0 else 0
    if ctx["is_holiday"] or ts.dayofweek == 6: L.append(f"🏖️ College is mostly closed. Keep lunch to about {ml['cook'].sum():,} plates.")
    else:
        w = f"{abs(pct):.0f}% {'fewer' if pct < 0 else 'more'} lunches than last {wd}" if abs(pct) >= 3 else f"about the same number of lunches as last {wd}"
        L.append(f"🍛 Expect {w}. Prepare {ml['cook'].sum():,} lunch plates.")
    if ctx["rain_mm"] >= 3: L.append(f"🌧️ Rain alert: Maggi, momos and pakoda sell about {chg('Rainy-day snacks'):+.0f}% and tea/coffee {chg('Hot drinks'):+.0f}%. Keep the fryer and kettles ready.")
    elif ctx["temp_c"] >= 31: L.append(f"🥵 Hot day: cold items {chg('Cold drinks & desserts'):+.0f}%. Stock extra ice cream, lime soda, cold coffee and milkshake supplies.")
    elif ctx["temp_c"] <= 22: L.append(f"🥶 Cold day: tea and coffee {chg('Hot drinks'):+.0f}%, and hot snacks sell more.")
    elif ts.month in (3, 4, 5): L.append("☀️ Summer season: keep extra ice, soda and fruit in stock.")
    if ctx["is_exam"]: L.append("📚 Exam day: students stay longer, so expect more tea, coffee and snacks.")
    for e in evinfo: L.append(f"🎉 {e['name']}: {e['registered']} RSVPs, {e['checked']} checked in. Prepare food for about {e['proj']:.0f} people, not all {e['registered']}.")
    pk = sched[sched["level"] == "Peak"]["hour"]
    L.append(f"👥 Peak hours: {ranges(pk)}. Keep {int(sched['Total staff'].max())} staff then and {int(sched['Total staff'].min())} otherwise.")
    if len(routes): L.append(f"♻️ About {int(routes['surplus'].sum())} plates may be left over. The best plan recovers ₹{routes['value'].sum():,.0f} (see Leftovers tab).")
    return head, L

def ai_polish(text):
    """Optional friendlier tone. Needs ANTHROPIC_API_KEY. Returns None on any problem so the template is used instead."""
    import os, requests
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key: return None
    try:
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=20, headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": os.environ.get("BRIEF_MODEL", "claude-haiku-5-5"), "max_tokens": 300, "messages": [{"role": "user", "content":
            "Rewrite this canteen morning brief in a warm, friendly tone for the kitchen staff, in under 90 words. Keep every number exactly as given. Plain text, emojis allowed.\n\n" + text}]})
        return r.json()["content"][0]["text"]
    except Exception:
        return None
