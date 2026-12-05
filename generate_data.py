"""Synthetic COLLEGE canteen data (day scholars, Bengaluru). Replace with real billing exports (same columns)."""
import numpy as np, pandas as pd
from items import ITEM_NAMES, HOURS, COST
rng = np.random.default_rng(7)
# base units/day, hourly profile, sensitivity to HOT, COLD, RAIN, exam multiplier
G = {"Veg Meals":(220,"lunch",0,0,0,1.05),"Chicken Biryani":(130,"lunch",-.1,.1,.1,1.05),
 "Egg Fried Rice":(70,"lunch",0,0,.05,1.05),"Masala Dosa":(110,"bfast",-.1,.15,.1,1.05),
 "Idli Vada":(120,"bfast",-.1,.2,.1,1.05),"Veg Maggi":(90,"snack",-.2,.3,.7,1.1),
 "Egg Maggi":(45,"snack",-.2,.3,.7,1.1),"Veg Momos":(80,"snack",-.2,.3,.6,1.1),
 "Chicken Momos":(60,"snack",-.2,.3,.6,1.1),"Samosa & Pakoda":(160,"snack",-.3,.3,.9,1.1),
 "Veg Sandwich":(70,"snack",.05,0,0,1.1),"Chicken Roll":(55,"snack",0,0,-.1,1.1),
 "Tea":(260,"tea",-.35,.6,.5,1.2),"Coffee":(150,"tea",-.3,.5,.4,1.2),
 "Cold Coffee":(70,"cold",1.2,-.6,-.4,1.15),"Lime Soda":(90,"cold",1.3,-.7,-.5,1.1),
 "Milkshake & Juice":(60,"cold",1.0,-.6,-.4,1.1),"Ice Cream":(70,"cold",1.3,-.8,-.5,1.1)}
PROF = {"bfast":[4,5,3,2,1,.5,.5,.8,1,.7,.2],"tea":[2,3,3,3,2,1.5,1.5,3,4,3,1],"lunch":[.1,.3,1,3,6,6,3,1,.5,.3,.1],
        "snack":[.3,.7,1.5,2.5,3,3,3.5,5,5,3,1],"cold":[.3,.7,1.5,3,4,4,4,5,5,3,1]}
PROF = {k: np.array(v) / sum(v) for k, v in PROF.items()}
DOW = {0:1.0,1:1.03,2:1.02,3:1.0,4:.93,5:.45,6:.10}                      # Sat half-day, Sun mostly closed
TEMP = {1:23,2:26,3:29,4:32,5:31,6:27,7:25.5,8:25.5,9:26,10:25.5,11:24,12:22.5}
RAINP = {1:.03,2:.03,3:.06,4:.15,5:.3,6:.4,7:.5,8:.5,9:.55,10:.55,11:.3,12:.08}
FIXED = {"01-26","08-15","10-02","11-01","12-25","05-01","09-07"}
def holiday(d):
    md = d.strftime("%m-%d")
    return md in FIXED or ("05-25" <= md <= "06-20") or md >= "12-24" or md <= "01-02" or ("10-20" <= md <= "10-24")
def exam(d):
    md = d.strftime("%m-%d"); return "12-01" <= md <= "12-20" or "01-05" <= md <= "01-15" or "05-05" <= md <= "05-24"
ctx, daily, hourly = [], [], []
anom, spell, amt = 0.0, 0, 0.0
dates = pd.date_range("2024-07-01", "2026-12-04")
for k, d in enumerate(dates):
    rain = rng.gamma(2, 6) if rng.random() < RAINP[d.month] else 0.0
    anom = .8 * anom + rng.normal(0, 1.6)                                    # weather drifts day to day
    if spell > 0: spell -= 1
    elif rng.random() < .025: spell, amt = int(rng.integers(4, 8)), float(rng.choice([-5, 6]))   # heat spells / cold snaps in any month
    temp = TEMP[d.month] + anom + (amt if spell > 0 else 0) - (2 if rain >= 3 else 0)
    ex, hol = int(exam(d)), int(holiday(d)); ev = int(rng.random() < .04 and d.dayofweek < 5 and not hol)
    ctx.append((d.date(), ex, hol, ev, round(temp, 1), round(rain, 1)))
    hot, cold, rn = np.clip((temp-29)/5, 0, 1.5), np.clip((24-temp)/4, 0, 1.5), np.clip(rain/15, 0, 1.5)
    for it in ITEM_NAMES:
        base, prof, hs, cs, rs, exm = G[it]
        m = base * DOW[d.dayofweek] * (0.12 if hol else 1) * (exm if ex else 1) * (1.12 if ev else 1)
        m *= max(.2, 1 + hs*hot + cs*cold + rs*rn) * (1 + 0.0002*k)
        if prof == "cold" and d.month in (3, 4, 5): m *= 1.15      # summer-season boost for cold items
        u = int(max(0, round(rng.normal(m, .06*m + 1.5))))
        daily.append((d.date(), it, u, int(np.ceil(u * rng.uniform(1.0, 1.35)))))
        for h, n in zip(HOURS, rng.multinomial(u, PROF[prof])):
            if n: hourly.append((d.date(), h, it, int(n)))
pd.DataFrame(ctx, columns=["date","is_exam","is_holiday","is_event","temp_c","rain_mm"]).to_csv("data/day_context.csv", index=False)
pd.DataFrame(daily, columns=["date","item","units_sold","units_prepared"]).to_csv("data/daily_item_sales.csv", index=False)
pd.DataFrame(hourly, columns=["date","hour","item","units"]).to_csv("data/hourly_sales.csv", index=False)
print("saved", len(daily), "daily rows,", len(hourly), "hourly rows")
