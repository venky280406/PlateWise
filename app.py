import os, requests, numpy as np, pandas as pd, streamlit as st, plotly.graph_objects as go
from urllib.parse import quote
from PIL import Image
import engine as E, events as EV, ui
from items import ITEM_INFO, EVENT_MENU

os.chdir(ui.HERE)                                   # data/ and models/ are found no matter where the app is launched from
st.set_page_config(page_title="PlateWise", page_icon=Image.open(os.path.join(ui.HERE, "assets", "favicon.png")), layout="wide", initial_sidebar_state="expanded")
ui.inject_css()

# ---------------------------------------------------------------- data, models and cached calculations
@st.cache_resource(show_spinner="Warming up the kitchen…")
def boot():
    d = E.load(); long, ctxd, _, model, *_ = d
    return d, E.insights(d[2], long), E.crowd_levels(long), E.week_outlook(model, long, ctxd, long["date"].max() + pd.Timedelta(days=1))
(long, ctxd, hourly, model, rel, metrics, share), ins, (q1, q2), week = boot()
next_date = long["date"].max() + pd.Timedelta(days=1)

@st.cache_data(show_spinner=False)
def plan_for(ts, ctx, level):                       # re-used on every click that does not change the day, weather or cushion
    return E.make_plan(model, rel, long, ts, ctx, level), E.predict_day(model, long, ts, {**ctx, "temp_c": 29, "rain_mm": 0})

@st.cache_data(ttl=600, show_spinner=False)
def polished(text): return E.ai_polish(text)        # optional AI wording, cached so it is not called on every click

WEATHER = {"☀️ Pleasant": (28, 0), "🥵 Hot": (34, 0), "🔥 Very hot": (37, 0), "⛅ Cool": (23, 0), "🥶 Cold": (20, 0), "🌧️ Rainy": (24, 10), "⛈️ Heavy rain": (22, 35)}
CAUTION = {"♻️ Waste less food": .65, "⚖️ Balanced (recommended)": .80, "🛡️ Never run out": .95}
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

def autofill():
    try:
        d = str(st.session_state["plan_date"])
        r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=8, params={"latitude": 12.94, "longitude": 77.57,
            "daily": "temperature_2m_max,precipitation_sum", "timezone": "Asia/Kolkata", "start_date": d, "end_date": d}).json()["daily"]
        t, rn = r["temperature_2m_max"][0], r["precipitation_sum"][0]
        st.session_state["weather"] = ("⛈️ Heavy rain" if rn > 20 else "🌧️ Rainy" if rn > 3 else "🔥 Very hot" if t >= 36 else "🥵 Hot" if t >= 32
                                       else "🥶 Cold" if t <= 21 else "⛅ Cool" if t <= 25 else "☀️ Pleasant")
        st.session_state["wmsg"] = "Weather filled in from the forecast ✅"
    except Exception:
        st.session_state["wmsg"] = "Couldn't get the forecast. Please choose the weather yourself."

def md(html): st.markdown(html, unsafe_allow_html=True)
def donut(labels, values, title, colors):
    return ui.style(go.Figure(go.Pie(labels=labels, values=values, hole=.62, textinfo="percent", sort=False,
                    marker=dict(colors=colors, line=dict(color=ui.PAPER, width=3)))), 280, title=title)

# ---------------------------------------------------------------- sidebar: everything you set for the day lives here
with st.sidebar:
    md(ui.side_brand())
    md(ui.label("Plan the day"))
    date = st.date_input("Which day?", next_date.date(), min_value=next_date.date(), max_value=(next_date + pd.Timedelta(days=13)).date(), key="plan_date")
    md(ui.label("Weather"))
    st.selectbox("What's the weather?", list(WEATHER), key="weather", label_visibility="collapsed")
    st.button("🌦 Fill in from forecast", on_click=autofill, use_container_width=True)
    if "wmsg" in st.session_state: st.caption(st.session_state["wmsg"])
    md(ui.label("Extra food cushion"))
    st.radio("How much extra food should we plan?", list(CAUTION), index=1, key="caution", label_visibility="collapsed")
    md(ui.label("Special day?"))
    exam = st.toggle("📚 Exam day", key="t_exam")
    holiday = st.toggle("🏖️ Holiday / college closed", key="t_holiday")
    event = st.toggle("🎉 College fest / event", key="t_event")
    st.caption(f"Learned from {long['date'].nunique():,} days of sales. Demo runs on sample data.")

ts = pd.Timestamp(date); wlabel = st.session_state["weather"]; temp, rain = WEATHER[wlabel]; wname = wlabel.split(" ", 1)[1]
evs = EV.list_events(str(ts.date()))
show = st.session_state.get("show_rate", round(EV.show_up_rate() * 100)) / 100; late = st.session_state.get("late_rate", 25) / 100
ctx = dict(is_exam=int(exam), is_holiday=int(holiday), is_event=0 if evs else int(event), temp_c=temp, rain_mm=rain)   # real events are planned from attendance
plan, neutral = plan_for(ts, ctx, CAUTION[st.session_state["caution"]])
foods, extras, evinfo = [], [], []
for e in evs:
    e["c"] = EV.counts(e["id"]); e["proj"] = E.event_projection(e["c"], show, late); e["food"] = E.event_food(e["proj"])
    foods.append(e["food"]); extras.append(E.event_orders(e["food"], e["start_hour"]))
    evinfo.append(dict(name=e["name"], registered=e["c"]["registered"], checked=e["c"]["checked"], proj=e["proj"]["total"]))
ev_food = pd.concat(foods).groupby("item", as_index=False)["qty"].sum() if foods else None
full = E.add_event(plan, ev_food)
sched = E.staffing(plan, share, pd.concat(extras) if extras else None)
routes = E.route_leftovers(plan)
rm = E.raw_materials(full)
veg_cost, nv_cost = rm[rm["diet"] == "Veg"]["cost"].sum(), rm[rm["diet"] == "Non-Veg"]["cost"].sum()
peak, relax = sched[sched["level"] == "Peak"]["hour"], sched[sched["level"] == "Relaxed"]["hour"]
base_n, mx_n = int(sched["Total staff"].min()), int(sched["Total staff"].max())
head, lines = E.daily_brief(ts, plan, sched, ctx, wname, routes, neutral, evinfo)
text = head + "\n" + "\n".join(lines)

# ---------------------------------------------------------------- header
flags = [n for n, on in (("Exam day", exam), ("Holiday", holiday), ("Event", bool(evs) or event)) if on]
md(ui.header(ui.chip("📅 " + ts.strftime("%a, %d %b"), "orange") + ui.chip(wlabel) + ui.chip(st.session_state["caution"].split(" (")[0])
             + "".join(ui.chip(f, "olive") for f in flags)))
T = st.tabs(["🏠 Today", "🍽️ Kitchen", "👥 Staff", "🎉 Events", "🎓 Students", "📈 Insights", "📊 Impact"])

# ================================================================ TODAY
with T[0]:
    tot, exp_ = int(plan["cook"].sum()), plan["expected"].sum()
    vt, nt = plan[plan["diet"] == "Veg"]["cook"].sum(), plan[plan["diet"] == "Non-Veg"]["cook"].sum()
    md(ui.hero(ts.strftime("%A, %d %B %Y"), f"Prepare about {tot:,} items",
               f"We expect about <b>{exp_:,.0f}</b> orders &nbsp;·&nbsp; {ui.mark('Veg')}Veg <b>{vt:,}</b> &nbsp; {ui.mark('Non-Veg')}Non-Veg <b>{nt:,}</b>"))
    n_left = int(routes["surplus"].sum()) if len(routes) else 0
    md(ui.grid(ui.kpi("Expected orders", f"{exp_:,.0f}", f"across {len(plan)} menu items", "orange"),
               ui.kpi("Raw material cost", f"₹{rm['cost'].sum():,.0f}", "for the full plan", "olive"),
               ui.kpi("Peak hours", E.ranges(peak), f"{mx_n} staff at peak, {base_n} otherwise", "ink"),
               ui.kpi("Leftover to recover", f"₹{routes['value'].sum():,.0f}", f"{n_left} plates may be left over", "orange")))
    use_ai = bool(os.environ.get("ANTHROPIC_API_KEY")) and st.toggle("✨ Friendlier wording with AI (optional)", key="use_ai")
    nice = polished(text) if use_ai else None
    inner = f"<p>{ui.esc(nice).replace(chr(10), '<br>')}</p>" if nice else f'<p class="hd">{ui.esc(head)}</p>' + "".join(f"<p>{ui.esc(l)}</p>" for l in lines)
    md(ui._h(f'<div class="pw-brief"><h3>🌅 Morning brief</h3>{inner}</div>'))
    st.link_button("📲 Share on WhatsApp", "https://wa.me/?text=" + quote(nice or text))

    cold = plan[plan["cat"] == "Cold drinks & desserts"]; cold_base = neutral[neutral["item"].isin(cold["item"])]["expected"].sum()
    up = (cold["expected"].sum() / cold_base - 1) * 100 if cold_base else 0
    if temp >= 31 or up >= 10:
        md(ui.hero("🧊 Hot-season stock-up", f"Cold items {up:+.0f}% vs a normal day", " · ".join(f"{ui.esc(r.item)} <b>{r.cook}</b>" for r in cold.itertuples()), "orange"))

    md(ui.section("Why these numbers?", "What moved today's plan away from a normal day."))
    s = pd.Series((plan["expected"] - neutral["expected"]).values, index=plan["item"]); chips = []
    if abs(temp - 28) > 3 or rain > 3:
        chips += [f"⬆️ More {ui.esc(i)}: +{v:.0f}" for i, v in s.nlargest(3).items() if v >= 3]
        chips += [f"⬇️ Less {ui.esc(i)}: {v:.0f}" for i, v in s.nsmallest(3).items() if v <= -3]
    for lbl, key in [("Exam day", "is_exam"), ("Holiday", "is_holiday"), ("College event", "is_event")]:
        if ctx[key]:
            d = plan["expected"].sum() - E.predict_day(model, long, ts, {**ctx, key: 0})["expected"].sum(); chips.append(f"{lbl}: {d:+.0f} orders")
    if ts.dayofweek >= 5: chips.append("Weekend: only a few students on campus")
    for e in evs: chips.append(f"🎉 {ui.esc(e['name'])}: cooking for about {e['proj']['total']:.0f} people, not all {e['c']['registered']} RSVPs")
    chips.append(f"Learned from {long['date'].nunique():,} days of sales")
    md(ui.pills(chips))

# ================================================================ KITCHEN
with T[1]:
    k_plan, k_raw, k_left = st.tabs(["Cook plan", "Raw materials", "Leftovers"])
    with k_plan:
        cA, cB = st.columns(2)
        for col, diet, title in [(cA, "Veg", "Vegetarian"), (cB, "Non-Veg", "Non-vegetarian")]:
            sub = plan[plan["diet"] == diet].sort_values("cook", ascending=False)
            with col:
                md(ui.section(f"{ui.mark(diet)}{title}", f"{int(sub['cook'].sum()):,} items to prepare")
                   + ui.item_list([ui.item_row(ui.esc(r.item), f"expected {r.expected:.0f}", r.cook, diet) for r in sub.itertuples()]))
        if ev_food is not None:
            md(ui.note("🎉 <b>Event food from real check-ins</b> (already included in Raw materials): " + ", ".join(f"{r.qty} {ui.esc(r.item)}" for r in ev_food.itertuples()), "olive"))
        with st.expander("Compare expected orders with the plan for every item"):
            d = plan.sort_values("cook")
            fig = go.Figure([go.Bar(name="Expected orders", y=d["item"], x=d["expected"].round(0), orientation="h", marker_color=ui.OLIVE_L),
                             go.Bar(name="Plan to cook", y=d["item"], x=d["cook"], orientation="h", marker_color=ui.ORANGE)])
            ui.show(ui.style(fig, max(340, 28 * len(d) + 90), barmode="group"))

    with k_raw:
        view = rm.copy()
        view["Quantity needed"] = view.apply(lambda r: f"{r['qty']:.1f} {r['unit']}" if r["unit"] in ("kg", "L") else f"{r['qty']:.0f} {r['unit']}", axis=1)
        view["Approx. cost (₹)"] = view["cost"].round(0).astype(int)
        md(ui.grid(ui.kpi("Total raw material cost", f"₹{veg_cost + nv_cost:,.0f}", "", "orange"), ui.kpi(f"{ui.mark('Veg')}Vegetarian", f"₹{veg_cost:,.0f}", "", "olive"),
                   ui.kpi(f"{ui.mark('Non-Veg')}Non-vegetarian", f"₹{nv_cost:,.0f}", "", "ink")))
        rl, rr = st.columns(2)
        for col, diet, title in [(rl, "Veg", "Vegetarian"), (rr, "Non-Veg", "Non-vegetarian")]:
            with col:
                md(ui.section(f"{ui.mark(diet)}{title} raw materials"))
                st.dataframe(view[view["diet"] == diet].rename(columns={"ingredient": "Item"})[["Item", "Quantity needed", "Approx. cost (₹)"]], hide_index=True, use_container_width=True)
        g1, g2 = st.columns(2)
        with g1: ui.show(donut(["Veg", "Non-Veg"], [full[full["diet"] == "Veg"]["cook"].sum(), full[full["diet"] == "Non-Veg"]["cook"].sum()], "Items to prepare", [ui.VEG, ui.NONVEG]))
        with g2: ui.show(donut(["Veg", "Non-Veg"], [veg_cost, nv_cost], "Raw material cost", [ui.VEG, ui.NONVEG]))
        md(ui.note("🧊 Keep Non-Veg raw materials (chicken, eggs) in separate storage, with separate knives, utensils and oil from the Veg kitchen. Eggs are counted as Non-Veg here."))
        shop = view.rename(columns={"ingredient": "Item", "diet": "Type"}).assign(Quantity=view["qty"].round(2))[["Item", "Type", "Quantity", "unit", "Approx. cost (₹)"]].rename(columns={"unit": "Unit"})
        st.download_button("⬇️ Download shopping list (CSV)", shop.to_csv(index=False), f"platewise_shopping_{ts.date()}.csv", "text/csv")

    with k_left:
        md(ui.section("Leftover Value Router", "Some extra food is planned as a safety cushion. If it doesn't sell, this is the best thing to do with it, so nothing is thrown away."))
        if routes.empty: md(ui.note("No leftovers expected. 🎉", "olive"))
        else:
            md(ui.grid(ui.kpi("Plates that may be left over", f"{n_left:,}", "", "orange"), ui.kpi("Value we can recover", f"₹{routes['value'].sum():,.0f}", "", "olive"),
                       ui.kpi("Cost of that food", f"₹{routes['cost'].sum():,.0f}", "", "ink")))
            md(ui.item_list([ui.item_row(f"#{i} {ui.esc(r.item)} · {r.surplus} plates", ui.esc(r.steps), f"₹{r.value:,.0f}", r.diet) for i, r in enumerate(routes.itertuples(), 1)]))
        with st.expander("How does the router decide?"):
            st.write("Every exit has a value per plate, a capacity and a food-safety time limit. We fill the highest-value exit first, then the next one.")
            st.dataframe(E.rule_table(), hide_index=True, use_container_width=True)

# ================================================================ STAFF
with T[2]:
    md(ui.section("Staff & timings", "How many people you need in each hour of the day."))
    md(ui.grid(ui.kpi("🔥 Peak hours", E.ranges(peak), "", "orange"), ui.kpi("😌 Relaxed hours", E.ranges(relax), "", "olive"),
               ui.kpi("Staff needed", f"{base_n} regular + {mx_n - base_n} extra", "extra people are needed only at peak", "ink")))
    cm = {"Peak": ui.ORANGE_D, "Normal": ui.ORANGE_L, "Relaxed": ui.OLIVE_L}
    fig = go.Figure(go.Bar(x=[E.hlabel(h) for h in sched["hour"]], y=sched["orders"].round(0), marker_color=[cm[v] for v in sched["level"]]))
    ui.show(ui.style(fig, 310, title="Expected orders in each hour (dark orange = peak, green = relaxed)", yaxis_title="Orders"))
    em = {"Peak": "🔥 Peak", "Normal": "🙂 Normal", "Relaxed": "😌 Relaxed"}
    t = sched.assign(Time=sched["hour"].map(lambda h: f"{E.hlabel(h)} – {E.hlabel(h + 1)}"), Busy=sched["level"].map(em), Orders=sched["orders"].round(0).astype(int))
    rota = t[["Time", "Busy", "Orders"] + list(E.ROLES) + ["Total staff"]]
    st.dataframe(rota, hide_index=True, use_container_width=True)
    st.download_button("⬇️ Download staff plan (CSV)", rota.to_csv(index=False), f"platewise_staff_{ts.date()}.csv", "text/csv")
    st.caption("Rule of thumb used: 1 cook per 60 cooked orders/hour, 1 billing person per 90 orders/hour, 1 drinks person per 110 drinks/hour, 1 cleaner per 150 orders/hour. Change these in engine.py.")

# ================================================================ EVENTS (organiser)
with T[3]:
    md(ui.section("Event food planner", "Cook for the people who actually turn up, not for every RSVP."))
    md(ui.steps(["Create the event below", "Students RSVP in the <b>Students</b> tab", "They check in at the venue with the event code", "Food quantity updates by itself"]))
    md(ui.note("<b>Menu per guest</b> &nbsp; " + ui.mark("Veg") + " + ".join(ui.esc(i) for i in EVENT_MENU["Veg"]) + " &nbsp;|&nbsp; " + ui.mark("Non-Veg")
               + " + ".join(ui.esc(i) for i in EVENT_MENU["Non-Veg"]) + " &nbsp;<small>(edit in items.py)</small>", "olive"))
    with st.expander("➕ Create a new event", expanded=not evs):
        with st.form("new_event"):
            n1, n2, n3 = st.columns([2, 1, 1])
            nm = n1.text_input("Event name"); dt = n2.date_input("Event date", ts.date()); hr = n3.slider("Food served around (hour, 24h)", 8, 18, 13)
            if st.form_submit_button("Create event") and nm.strip():
                EV.create_event(nm.strip(), str(dt), hr); st.rerun()
        if st.button("🧪 Add a demo event with sample RSVPs and check-ins"): EV.seed_demo(str(ts.date())); st.rerun()
    if not evs: md(ui.note(f"No event on {ts.strftime('%d %b')}. Create one above, or pick another date in the sidebar."))
    else:
        s1, s2 = st.columns(2)
        s1.slider("Of the students who RSVP, how many usually come? (%)", 30, 100, round(EV.show_up_rate() * 100), key="show_rate")
        s2.slider("Of those who haven't checked in yet, how many may still arrive? (%)", 0, 100, 25, key="late_rate")
        for e in evs:
            c, pr = e["c"], e["proj"]
            with st.container(border=True):
                md(ui.section(f"{ui.esc(e['name'])} · {E.hlabel(e['start_hour'])}"))
                md(ui.grid(ui.kpi("Event code (show it at the venue)", f'<span style="letter-spacing:4px">{ui.esc(e["code"])}</span>', "", "orange"), ui.kpi("RSVPs", c["registered"], "", "olive"),
                           ui.kpi("Checked in", c["checked"], "", "olive"), ui.kpi("Expected to attend", f'{pr["total"]:.0f}', "", "ink")))
                st.progress(min(c["checked"] / max(pr["total"], 1), 1.0), text=f'{c["checked"]} of about {pr["total"]:.0f} expected people have checked in')
                st.caption(f'Veg {c["veg"]} · Non-Veg {c["nonveg"]} · walk-ins {c["walkins"]} · Student link: add  ?event={e["code"]}  to the app address')
                f1, f2 = st.columns(2)
                food = e["food"].assign(Type=e["food"]["item"].map(lambda i: "Veg" if ITEM_INFO[i]["diet"] == "Veg" else "Non-Veg"))
                with f1:
                    md(ui.section("Prepare this much event food", "Includes a 5% safety margin."))
                    st.dataframe(food.rename(columns={"item": "Item", "qty": "Quantity"})[["Item", "Type", "Quantity"]], hide_index=True, use_container_width=True)
                money = max(c["veg"] - pr["veg"], 0) * E.event_plate_cost("Veg") + max(c["nonveg"] - pr["nonveg"], 0) * E.event_plate_cost("Non-Veg")
                att = EV.attendance_df(e["id"])
                with f2:
                    md(ui.grid(ui.kpi("Guests we did NOT cook for", f'{max(c["registered"] - pr["total"], 0):.0f} people', f"₹{money:,.0f} saved vs cooking for every RSVP", "olive")))
                    with st.expander("See who has checked in"): st.dataframe(att, hide_index=True)
                    st.download_button("⬇️ Download attendance (CSV)", att.to_csv(index=False), f"attendance_{e['code']}.csv", "text/csv", key=f"dl{e['id']}")
        st.button("🔄 Refresh counts")

# ================================================================ STUDENTS
with T[4]:
    s_crowd, s_rsvp = st.tabs(["Crowd outlook", "RSVP & check-in"])
    with s_crowd:
        md(ui.section("How busy will the canteen be this week?", "A friendly guide for students to pick the quiet times."))
        cards = []
        for r in week.itertuples():
            colr, tcol, txt = (ui.OLIVE, ui.OLIVE, "Quiet") if r.orders < q1 else ("#B5532F", "#B5532F", "Busy") if r.orders > q2 else (ui.SAND, "#8A6D1E", "Normal")
            cards.append(ui.day_card(r.date.strftime("%a"), r.date.strftime("%d %b"), colr, txt, tcol))
        md(ui.week(cards))
        md(ui.section(f"On {ts.strftime('%A, %d %b')}"))
        win = sched[(sched["hour"] >= 11) & (sched["hour"] <= 17)].nsmallest(2, "orders")["hour"]; pop = plan.nlargest(4, "expected")["item"]
        md(ui.grid(ui.kpi("⏰ Shortest queues around", " & ".join(E.hlabel(h) for h in sorted(win)), "", "olive"), ui.kpi("⭐ Likely favourites", ui.esc(", ".join(pop[:3])), "", "orange")))
        md(ui.note("💡 Peak hours are when queues are longest. Arriving a little before or after them saves time."))
    with s_rsvp:
        md(ui.section("College events: RSVP & check-in", "Checking in takes a few seconds and helps the canteen cook the right amount, so less food is wasted."))
        try: qcode = st.query_params.get("event", "")
        except Exception: qcode = ""
        r1, r2 = st.columns(2)
        with r1.form("rsvp"):
            st.markdown("**1. RSVP (before the event)**")
            code = st.text_input("Event code", qcode, key="rsvp_code"); usn = st.text_input("USN / roll number", key="rsvp_usn")
            nm = st.text_input("Your name", key="rsvp_name"); fd = st.radio("Food", ["Veg", "Non-Veg"], horizontal=True, key="rsvp_diet")
            if st.form_submit_button("Register"): ok, msg = EV.register(code, usn, nm, fd); (st.success if ok else st.error)(msg)
        with r2.form("checkin"):
            st.markdown("**2. Check in (when you arrive)**")
            code2 = st.text_input("Event code shown at the venue", qcode, key="ci_code"); usn2 = st.text_input("USN / roll number", key="ci_usn")
            nm2 = st.text_input("Name (only if you didn't RSVP)", key="ci_name"); fd2 = st.radio("Food", ["Veg", "Non-Veg"], horizontal=True, key="ci_diet")
            if st.form_submit_button("I'm here ✅"): ok, msg = EV.check_in(code2, usn2, nm2, fd2); (st.success if ok else st.error)(msg)

# ================================================================ INSIGHTS
with T[5]:
    i_sell, i_busy, i_wx = st.tabs(["What sells", "When it's busy", "Weather & diet"])
    with i_sell:
        md(ui.section("Sales insights", "Based on the last 60 days of sales."))
        md(ui.grid(ui.kpi("Orders on a normal college day", f"{ins['avg_orders']:,.0f}", "", "orange"), ui.kpi("Busiest day", DAYS[ins["busy_day"]], "", "olive"),
                   ui.kpi("Busiest hour", E.hlabel(ins["busy_hour"]), "", "ink")))
        top = ins["top"].head(10)[::-1]
        fig = go.Figure(go.Bar(x=top.values, y=top.index, orientation="h", marker_color=[ui.VEG if ITEM_INFO[i]["diet"] == "Veg" else ui.NONVEG for i in top.index]))
        ui.show(ui.style(fig, 390, title="Top 10 items sold (olive = Veg, red = Non-Veg)"))
        md(ui.section("What sells at what time"))
        for col, (slot, s_) in zip(st.columns(3), ins["slots"].items()):
            col.markdown(f"**{slot}**")
            with col: md(ui.pills([f"{ui.mark(ITEM_INFO[i]['diet'])}{ui.esc(i)}" for i in s_.index], "olive"))
    with i_busy:
        md(ui.section("When is the canteen busiest?", "Darker means busier. Average orders per hour, by weekday."))
        hm = ins["heat"]
        fig = go.Figure(go.Heatmap(z=hm.values, x=[E.hlabel(h) for h in hm.columns], y=[DAYS[i] for i in hm.index], xgap=3, ygap=3,
                                   colorscale=[[0, ui.CREAM], [.5, "#E3B999"], [1, "#8A4B2B"]], colorbar=dict(thickness=10, outlinewidth=0)))
        ui.show(ui.style(fig.update_yaxes(autorange="reversed"), 340))
    with i_wx:
        md(ui.section("How weather changes what students buy"))
        wx = ins["wx"]; cols_ = [c for c in ["Hot", "Pleasant", "Cool / Cold", "Rainy"] if c in wx.columns]
        wc = {"Hot": ui.ORANGE, "Pleasant": ui.SAND, "Cool / Cold": "#7F9AA0", "Rainy": ui.OLIVE_D}
        fig = go.Figure([go.Bar(name=c, x=wx.index, y=wx[c].round(0), marker_color=wc[c]) for c in cols_])
        ui.show(ui.style(fig, 350, barmode="group", title="Sales index by weather (100 = normal day)"))
        md(ui.note(f"On hot days, cold drinks &amp; desserts sell about <b>{wx.loc['Cold drinks & desserts', 'Hot'] - 100:.0f}% more</b> than normal. On rainy days, snacks like Maggi, momos and pakoda sell about "
                   f"<b>{wx.loc['Rainy-day snacks', 'Rainy'] - 100:.0f}% more</b>, and tea/coffee <b>{wx.loc['Hot drinks', 'Rainy'] - 100:.0f}% more</b>.", "olive"))
        dd = ins["diet"]; g1, g2 = st.columns(2)
        dcol = [ui.NONVEG if i == "Non-Veg" else ui.VEG for i in dd.index]
        with g1: ui.show(donut(list(dd.index), dd["units"], "Items sold: Veg vs Non-Veg", dcol))
        with g2: ui.show(donut(list(dd.index), dd["rev"], "Money earned: Veg vs Non-Veg", dcol))

# ================================================================ IMPACT
with T[6]:
    m, p = metrics, metrics["policies"]; cp, ml = p["current_practice"], p["ml_plus_buffer"]
    md(ui.section("Is it working?", "Tested on the last 60 days, which PlateWise had not seen while learning."))
    md(ui.grid(ui.kpi("Food wasted: now → with PlateWise", f"{cp['waste_units']:,.0f} → {ml['waste_units']:,.0f}", "", "orange"),
               ui.kpi("Money saved on wasted food", f"₹{cp['waste_rupees'] - ml['waste_rupees']:,.0f}", "", "olive"),
               ui.kpi("Our daily guess is off by about", f"{m['wape_daily_ml']:.0f}%", f"vs {m['wape_daily_base']:.0f}% when copying last week's sales", "ink")))
    i1, i2 = st.columns(2)
    names, keys = ["What was actually cooked", "Last week's sales + 10%", "PlateWise plan"], ["current_practice", "baseline_plus_10pct", "ml_plus_buffer"]
    with i1:
        fig = go.Figure([go.Bar(name="Wasted (₹)", x=names, y=[p[k]["waste_rupees"] for k in keys], marker_color=ui.ORANGE),
                         go.Bar(name="Sales lost because food ran out (₹)", x=names, y=[p[k]["lost_sales_rupees"] for k in keys], marker_color=ui.NONVEG)])
        ui.show(ui.style(fig, 360, barmode="group", title="Money lost over 60 days (lower is better)"))
    with i2:
        fig = go.Figure([go.Bar(name="Copy last week", x=["Each item", "Whole day"], y=[m["wape_item_base"], m["wape_daily_base"]], marker_color=ui.ORANGE_L),
                         go.Bar(name="PlateWise", x=["Each item", "Whole day"], y=[m["wape_item_ml"], m["wape_daily_ml"]], marker_color=ui.OLIVE)])
        ui.show(ui.style(fig, 360, barmode="group", title="How far off the forecast is (%, lower is better)"))
    md(ui.section("How PlateWise works"))
    md(ui.steps(["Learns from past sales, weather, exams, holidays and events", "Forecasts every menu item for the day you pick", "Adds a safety cushion you control", "Turns it into a cook plan, shopping list and staff plan"]))
    st.caption("Demo uses sample data. Replace the files in the data/ folder with your canteen's billing data and run train.py to see your real numbers.")

md(ui.footer("PlateWise · cook right, buy right, waste less"))
