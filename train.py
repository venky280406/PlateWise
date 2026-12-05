import json, joblib, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from features import build_features, FEATURES
from items import PRICE, COST

daily = pd.read_csv("data/daily_item_sales.csv"); ctx = pd.read_csv("data/day_context.csv")
long = daily.merge(ctx, on="date").rename(columns={"units_sold": "units"})
df = build_features(long).dropna(subset=FEATURES + ["units"])
dates = sorted(df["date"].unique()); v0, t0 = dates[-120], dates[-60]          # time-based split
train, val, test = df[df.date < v0], df[(df.date >= v0) & (df.date < t0)], df[df.date >= t0]

model = HistGradientBoostingRegressor(loss="poisson", categorical_features=[0], max_iter=400,
                                      learning_rate=.06, max_depth=6, random_state=0)
model.fit(train[FEATURES], train["units"])
pv = model.predict(val[FEATURES]); m = pv >= 5
vr = val.assign(r=(val["units"].values - pv) / np.maximum(pv, 1))[m]
rel = {k: g["r"].values for k, g in vr.groupby("item")}                            # per-item errors -> per-item safety buffer

y, pred, base = test["units"].values, model.predict(test[FEATURES]), test["lag7"].values
wape = lambda a, p: float(np.abs(a - p).sum() / a.sum() * 100)
def daily_wape(p):
    t = test.assign(p=p).groupby("date")[["units", "p"]].sum(); return wape(t["units"].values, t["p"].values)
cost, price = test["item"].map(COST).values, test["item"].map(PRICE).values
def sim(prep):
    w, s = np.maximum(prep - y, 0), np.maximum(y - prep, 0)
    return dict(waste_units=float(w.sum()), waste_rupees=float((w * cost).sum()),
                short_units=float(s.sum()), lost_sales_rupees=float((s * price).sum()))
bufs = test["item"].map({k: max(np.quantile(v, .80), 0) for k, v in rel.items()}).fillna(.1).values
q = pred * (1 + bufs); prep = np.where(q >= 25, np.ceil(q / 5) * 5, np.ceil(q))
res = dict(wape_item_ml=wape(y, pred), wape_item_base=wape(y, base), wape_daily_ml=daily_wape(pred), wape_daily_base=daily_wape(base),
           policies=dict(current_practice=sim(test["units_prepared"].values), baseline_plus_10pct=sim(base * 1.1),
                         ml_plus_buffer=sim(prep)))
joblib.dump({"model": model, "rel_resid": rel}, "models/model.joblib")
json.dump(res, open("models/metrics.json", "w"), indent=2)

hr = pd.read_csv("data/hourly_sales.csv").groupby(["item", "hour"])["units"].sum().reset_index()
hr["share"] = hr["units"] / hr.groupby("item")["units"].transform("sum")
hr[["item", "hour", "share"]].to_csv("models/hour_share.csv", index=False)
print(json.dumps(res, indent=1))
