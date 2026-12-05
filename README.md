# PlateWise: demand, raw-material and staff planner for a college canteen

<img src="assets/logo.png" width="120" align="right" alt="PlateWise logo">

PlateWise forecasts next-day sales for every menu item (day of week, weekends, exams, holidays, college events, month, temperature
and rain) and turns the forecast into three plans: **what to cook** (Veg and Non-Veg), **what to buy**, and **how many staff you need each hour**.
It also routes leftovers to their best use and plans event food from real student check-ins.

## Run
    URL - https://platewise1.streamlit.app/
                OR
    pip install -r requirements.txt
    python generate_data.py      # sample data. Skip this if you use your own data
    python train.py
    streamlit run app.py

## How the app is organised
The day you are planning (date, weather, extra-food cushion, exam / holiday / event) is set once in the **sidebar** and applies to every tab.

| Tab | Inside it |
|---|---|
| 🏠 Today | Summary, key numbers, morning brief (WhatsApp share), hot-season alert, "why these numbers" |
| 🍽️ Kitchen | **Cook plan** (Veg / Non-Veg) · **Raw materials** (+ shopping list CSV) · **Leftovers** (value router) |
| 👥 Staff | Peak and relaxed hours, staff needed per hour, staff plan CSV |
| 🎉 Events | Create events, live RSVP and check-in counts, event food quantities, attendance CSV |
| 🎓 Students | **Crowd outlook** for the week · **RSVP & check-in** forms (open the app with `?event=CODE`) |
| 📈 Insights | **What sells** · **When it's busy** · **Weather & diet** |
| 📊 Impact | Waste and money saved vs current practice, forecast accuracy vs a "copy last week" baseline |

## Smooth and responsive by design
- Forecasts are cached, so changing tabs or toggling filters that do not affect the plan does not recompute anything.
- The optional AI wording of the morning brief is cached too (it is not called again on every click).
- Layout uses fluid grids, so cards re-flow on phones; tabs scroll sideways on small screens; motion respects "reduce motion".

## Look and feel
The theme comes from the logo: dull orange `#BE744E` (accent, buttons, active tab), olive green `#5E6E2E` (Veg, positive numbers), deep leaf green `#324C36` (headings) on logo cream `#F7F5E9`.
Colours and components live in `ui.py`; the Streamlit base theme is in `.streamlit/config.toml`.

## Use YOUR canteen's data (put these 3 files in data/)
- daily_item_sales.csv : date, item, units_sold, units_prepared
- hourly_sales.csv     : date, hour (8-18), item, units      (export from your billing software)
- day_context.csv      : date, is_exam, is_holiday, is_event, temp_c, rain_mm
Edit items.py for your menu, prices and raw materials (recipes). Then run train.py again.

## Events, leftovers, daily brief
- Events: create an event, students RSVP and check in (Students tab, or open the app with ?event=CODE). Food is planned from real check-ins.
  Attendance is stored in data/events.db (SQLite). On free hosts the disk can reset on redeploy, so use a persistent volume or export the CSV.
- Leftovers: ranked exits for surplus food (evening sale, repurpose, NGO pickup, keep for tomorrow). Edit the rules in items.py.
- Morning brief: template-based text with a WhatsApp share button. Optional friendlier wording: set ANTHROPIC_API_KEY (and optionally BRIEF_MODEL).

## Where to get data
- Your billing/POS export (best). Even 60+ days works.
- Open-Meteo archive API (free, no key): archive-api.open-meteo.com  -> temp_c, rain_mm for Bengaluru (12.94, 77.57)
- Your college academic calendar -> is_exam, is_holiday

## Files
    app.py        pages and tabs          ui.py      theme, CSS, HTML components, chart style
    engine.py     forecasting + planning  events.py  RSVP / check-in (SQLite)
    items.py      menu, recipes, rules    assets/    logo, favicon

## Deploy
Streamlit Community Cloud (push to GitHub, run the two scripts first and commit data/ and models/), Hugging Face Spaces, or any host using the Dockerfile.
